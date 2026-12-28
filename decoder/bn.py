#!/usr/bin/env python3
# Nimbus BridgeNet passive decoder: reads ebusd raw log, splits rolling broadcast frames
# (2010/200f/2020/200e from any master to fe) into [ID][value] pairs, publishes to MQTT/HA.
# Read-only: never sends anything on the eBUS.
import os, re, json, time, signal
import paho.mqtt.client as mqtt
LOG=os.environ.get('BN_RAWLOG','/opt/ebusd/log/ebus_raw.log'); BASE=os.environ.get('BN_BASE',os.path.dirname(os.path.abspath(__file__)))
MQTT_HOST=os.environ.get('BN_MQTT_HOST','localhost'); MQTT_USER=os.environ.get('BN_MQTT_USER','ebusd')
MQTT_ENV=os.environ.get('BN_MQTT_ENV','/opt/ebusd/mqtt.env')   # file with EBUSD_MQTTPASS=... (same as the ebusd container)
CAT=json.load(open(BASE+'/catalog.json',encoding='utf-8'))
# Optional local-language overlay (not part of the repo): labels_local.json next to bn.py or BN_LABELS.
# {"catalog": {"6271": {"name": "...", "desc": "...", "writable": "...", "enum": {...}}}, "text": {key: text}, "ems": [25 names]}
try: LOC=json.load(open(os.environ.get('BN_LABELS',BASE+'/labels_local.json'),encoding='utf-8'))
except Exception: LOC={}
for _k,_o in LOC.get('catalog',{}).items():
    if _k in CAT: CAT[_k].update(_o)
def T(k,default): return LOC.get('text',{}).get(k,default)
try: LENS=json.load(open(BASE+'/lens.json'))
except Exception: LENS={}
STATEF=BASE+'/state.json'
STAT={0x10,0x0f}
rx=re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\.\d+ <([0-9a-f]+)')
def unesc(h):
    b=bytes.fromhex(h[:len(h)//2*2]); o=bytearray(); i=0
    while i<len(b):
        if b[i]==0xa9 and i+1<len(b): o.append(0xaa if b[i+1]==1 else 0xa9); i+=2
        else: o.append(b[i]); i+=1
    return bytes(o)
def type_len(b0):
    # Value width from the type bits of the ID's first byte (top 3 bits, 'T' in the DGTO split):
    # 00-1f and c0-df = 1 byte, 40-7f = 2 bytes. Holds for every ID we have seen; also documented
    # independently by github.com/lvitya586/NetBridge (2010/2020 record classes). Other ranges: unknown.
    if b0<0x20 or 0xc0<=b0<0xe0: return 1
    if 0x40<=b0<0x80: return 2
    return None
def split(d,st):
    def rec(i,acc):
        if i==len(d): return acc
        if i+2>len(d): return None
        idh=d[i:i+2].hex()
        # learned width (200e) or catalog 'len' first, then the type rule, else try 2 then 1
        kl=LENS.get(idh) or CAT.get(idh,{}).get('len') or type_len(d[i])
        for L in ([kl] if kl else [2,1]):
            j=i+2+L+st
            if j<=len(d):
                r=rec(j,acc+[(idh,d[i+2:i+2+L])])
                if r is not None: return r
        return None
    return rec(0,[])
pw=os.environ.get('BN_MQTT_PASS') or [l.split('=',1)[1].strip() for l in open(MQTT_ENV) if l.startswith('EBUSD_MQTTPASS=')][0]
cl=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='nimbus-bridgenet-decoder')
cl.username_pw_set(MQTT_USER,pw); cl.will_set('nimbus_bn/status','offline',retain=True)
DEV={'identifiers':['nimbus_bridgenet_decoder'],'name':T('device','Nimbus BridgeNet decoder'),'manufacturer':'local','model':'ebusd raw log decoder'}
def discovery():
    for idh,c in CAT.items():
        if not c.get('ha'): continue
        cfg={'name':c['name'],'unique_id':'nimbus_bn_'+idh,'object_id':'nimbus_bn_'+c['key'],
             'state_topic':'nimbus_bn/'+idh,'value_template':'{{ value_json.v }}','json_attributes_topic':'nimbus_bn/'+idh,
             'availability_topic':'nimbus_bn/status','device':DEV,'icon':c.get('icon','mdi:information-outline')}
        if c.get('unit'): cfg['unit_of_measurement']=c['unit']
        if c.get('unit')=='°C': cfg['device_class']='temperature'; cfg['state_class']='measurement'
        if c.get('enum'): cfg['value_template']='{{ value_json.v }}'
        cl.publish('homeassistant/sensor/nimbus_bn_%s/config'%idh,json.dumps(cfg,ensure_ascii=False),retain=True)
EXTRA=[('2071','holiday',T('holiday','Holiday'),'mdi:airplane'),('sched_0f','buffer_schedule',T('buffer_schedule','Buffer schedule now'),'mdi:calendar-clock'),('sched_01','z1_schedule',T('z1_schedule','Z1 schedule now'),'mdi:calendar-clock'),('sched_07','dhw_schedule',T('dhw_schedule','DHW schedule now'),'mdi:calendar-clock')]
def discovery_extra():
    for t,k,nm,ic in EXTRA:
        cfg={'name':nm,'unique_id':'nimbus_bn_'+k,'object_id':'nimbus_bn_'+k,'state_topic':'nimbus_bn/'+t,'value_template':'{{ value_json.v }}',
             'json_attributes_topic':'nimbus_bn/'+t,'availability_topic':'nimbus_bn/status','device':DEV,'icon':ic}
        cl.publish('homeassistant/sensor/nimbus_bn_%s/config'%k,json.dumps(cfg,ensure_ascii=False),retain=True)
def discovery_clock():
    cfg={'name':T('clock_offset','Sensys clock offset'),'unique_id':'nimbus_bn_sensys_clock_offset','object_id':'nimbus_bn_sensys_clock_offset',
         'state_topic':'nimbus_bn/clock','value_template':'{{ value_json.v }}','json_attributes_topic':'nimbus_bn/clock',
         'availability_topic':'nimbus_bn/status','device':DEV,'icon':'mdi:clock-alert-outline',
         'unit_of_measurement':'s','device_class':'duration','state_class':'measurement'}
    cl.publish('homeassistant/sensor/nimbus_bn_sensys_clock_offset/config',json.dumps(cfg,ensure_ascii=False),retain=True)
# Sensys 1.16.0 "Energy Manager status" (official list, Nimbus Plus S NET R32 manual); value is decimal
EMS_EN=['Standby','Antifreeze','Heating cycle','Heating temperature reached','DHW cycle','Thermal cleanse',
 'Air purge','Chimney','Floor drying','No heat generation','Manual','Error','Initialization','OFF',
 'Cooling','DHW antifreeze','PV','Dehumidification','Pump down','Defrost',
 'Buffer heating + DHW','Buffer cooling + DHW','Buffer heating','Buffer cooling','Automatic calibration']
HPS={'%02x'%i:v for i,v in enumerate(LOC.get('ems',EMS_EN))}
HP={'k':None,'pub':0}
def discovery_hpstate():
    cfg={'name':T('hp_state','Heat pump state'),'unique_id':'nimbus_bn_hp_state','object_id':'nimbus_bn_hp_state',
         'state_topic':'nimbus_bn/hp_state','value_template':'{{ value_json.v }}','json_attributes_topic':'nimbus_bn/hp_state',
         'availability_topic':'nimbus_bn/status','device':DEV,'icon':'mdi:heat-pump-outline'}
    cl.publish('homeassistant/sensor/nimbus_bn_hp_state/config',json.dumps(cfg,ensure_ascii=False),retain=True)
    cfg={'name':T('4bfd','4bfd (heat sources, not fully decoded)'),'unique_id':'nimbus_bn_4bfd','object_id':'nimbus_bn_4bfd',
         'state_topic':'nimbus_bn/hp_state','value_template':'{{ value_json.v_4bfd }}',
         'availability_topic':'nimbus_bn/status','device':DEV,'icon':'mdi:help-circle-outline','state_class':'measurement'}
    cl.publish('homeassistant/sensor/nimbus_bn_4bfd/config',json.dumps(cfg,ensure_ascii=False),retain=True)
def hpstate(ts,b):
    # Sensys(10) -> 18: 2000 c94b d140 4bfd 4cfd ; reply [mask][c94b][d140][4bfd LE][4cfd LE]
    if len(b)<23 or b[14]!=0 or b[15]!=7 or b[16]!=0x0f: return
    raw='%02x'%b[17]; v4=b[19]|(b[20]<<8); k=(raw,v4); now=time.time()
    if k==HP['k'] and now-HP['pub']<1800: return
    pubx('hp_state',{'v':HPS.get(raw,T('unknown','unknown')+' (0x%s)'%raw),'c94b_hex':raw,'c94b_dec':b[17],'en':(EMS_EN[b[17]] if b[17]<len(EMS_EN) else 'unknown'),'v_4bfd':v4,'d140':b[18],'ts':ts,
         'avots':'Sensys (10) -> 18, 2000 c94b',
         'nozime':T('hp_state_desc','Sensys 1.16.0 Energy Manager status (c94b, decimal, official list 0-24). 4bfd: 10 normally, 11 = backup heater 1 on, 15 = boost/thermal cleanse; exact bits not known.')})
    HP['k']=k; HP['pub']=now
# --- 2004: error appear / clear broadcast. Nimbus format: ff 00 [02 active / 00 cleared] [code LE] [device] ---
ERR16={0x0808:'931',0x0807:'910',0x07eb:'9E4',0x0801:'926',0x081c:'2P3'}
ERR8={0xa5:'924',0x9e:'923',0x74:'970',0x8e:'2P7',0x8f:'938'}
ERRN={'931':'Inverter error','910':'Inverter - TDM communication error','9E4':'Modbus communication error','924':'TDM - EM communication error',
      '923':'Heating circuit pressure error','926':'Low pressure warning','2P3':'DHW boost setpoint not reached','970':'Aux pump configuration mismatch',
      '2P7':'Pre-circulation error','938':'Anode fault'}
ERRN.update(LOC.get('errors',{}))
CE={'active':{},'last':None,'sig':None}
def discovery_casterr():
    cfg={'name':T('casted_error','Active error (live)'),'unique_id':'nimbus_bn_casted_error','object_id':'nimbus_bn_casted_error',
         'state_topic':'nimbus_bn/casted_error','value_template':'{{ value_json.v }}','json_attributes_topic':'nimbus_bn/casted_error',
         'availability_topic':'nimbus_bn/status','device':DEV,'icon':'mdi:alert-octagon-outline'}
    cl.publish('homeassistant/sensor/nimbus_bn_casted_error/config',json.dumps(cfg,ensure_ascii=False),retain=True)
def casterr(ts,src,d):
    # attribute keys: aktivas = active errors, pedeja = last cleared error {kods, nosaukums, sakums, beigas, ilgums_s, avots}
    if len(d)<1: return
    raw=d.hex()
    if d[0]==0xff and len(d)>=5:
        code=ERR16.get(d[3]|(d[4]<<8),'code 0x%04x'%(d[3]|(d[4]<<8))); act=(d[2]!=0)
    else:
        code=ERR8.get(d[0],'code 0x%02x'%d[0]); act=(len(d)>=2 and (d[1]&0xfe)!=0)
    key=src+':'+code
    if act and key not in CE['active']:
        CE['active'][key]={'kods':code,'nosaukums':ERRN.get(code,''),'sakums':ts,'avots':src,'raw':raw}
    elif (not act) and key in CE['active']:
        e=CE['active'].pop(key)
        try:
            import datetime as _d
            dur=int((_d.datetime.strptime(ts,'%Y-%m-%d %H:%M:%S')-_d.datetime.strptime(e['sakums'],'%Y-%m-%d %H:%M:%S')).total_seconds())
        except Exception: dur=None
        CE['last']={'kods':code,'nosaukums':e['nosaukums'],'sakums':e['sakums'],'beigas':ts,'ilgums_s':dur,'avots':src}
    elif (not act) and CE['last'] is None:
        CE['last']={'kods':code,'nosaukums':ERRN.get(code,''),'sakums':None,'beigas':ts,'ilgums_s':None,'avots':src}
    sig=(tuple(sorted(CE['active'])),json.dumps(CE['last'],sort_keys=True))
    if sig==CE['sig']: return
    CE['sig']=sig
    acts=list(CE['active'].values())
    v=(', '.join(a['kods']+' '+a['nosaukums'] for a in acts)) if acts else T('none','none')
    pubx('casted_error',{'v':v[:250],'aktivas':acts,'pedeja':CE['last'],'ts':ts,'raw':raw,
        'avots':T('casted_error_src','bus broadcast fe 2004 (03 = heat pump, 13 = energy manager)'),
        'nozime':T('casted_error_desc','Error appearing (active) and clearing in real time; an active error repeats about every 10 s, the clear frame for about 7 min.')})
# --- 4dfd: quiet (silent) mode active, read by Sensys (10 -> 18 2000 ... 4dfd ...) every ~10 s ---
# Reply byte lo is a bit field: 0x01 = normal, 0x02 = quiet mode on (follows the 692b/6a2b window),
# 0x04 = seen for 1-5 min before a DHW boost, 0x08 = DHW boost running (lo 05 -> 09 -> 01). hi: 00 here
# (01 heating/standby, 02 DHW on a Compact M 70M, issue #57). Width rule: ID high byte 40-7f = 2 bytes, else 1.
QM={'k':None,'pub':0}
def discovery_quiet():
    cfg={'name':T('quiet_active','Quiet mode active'),'unique_id':'nimbus_bn_quiet_active','object_id':'nimbus_bn_quiet_active',
         'state_topic':'nimbus_bn/quiet','value_template':'{{ value_json.v }}','payload_on':'on','payload_off':'off',
         'json_attributes_topic':'nimbus_bn/quiet','availability_topic':'nimbus_bn/status','device':DEV,'icon':'mdi:volume-off'}
    cl.publish('homeassistant/binary_sensor/nimbus_bn_quiet_active/config',json.dumps(cfg,ensure_ascii=False),retain=True)
def em_read(ts,b):
    # 10 18 2000 [n] [ids...] [crc] [ack] [len] [mask] [values...]
    n=b[4]; p=5+n
    if len(b)<p+4 or b[p+1]!=0: return
    ids=[b[5+2*i:7+2*i] for i in range(n//2)]; mask=b[p+3]; q=p+4
    for i,idb in enumerate(ids):
        if not (mask>>i)&1: continue
        w=2 if 0x40<=idb[0]<=0x7f else 1
        if q+w>len(b): return
        if idb.hex()=='4dfd':
            lo=b[q]; hi=b[q+1]
            if not lo&0x03: return
            v='on' if lo&0x02 else 'off'
            k=(lo,hi); now=time.time()
            if k!=QM['k'] or now-QM['pub']>1800:
                pubx('quiet',{'v':v,'lo':lo,'hi':hi,'boost':bool(lo&0x08),'ts':ts,'avots':'Sensys (10) -> 18, 2000 4dfd',
                              'nozime':T('quiet_desc','Quiet mode active now (4dfd low byte bit 0x02; 0x08 = DHW boost). Window: Sensys 1.12.3 / 1.12.4 (692b / 6a2b).')})
                QM['k']=k; QM['pub']=now
            return
        q+=w
def discovery_reinit():
    cfg={'name':T('bus_reinit','Bus re-initialisations'),'unique_id':'nimbus_bn_bus_reinit','object_id':'nimbus_bn_bus_reinit',
         'state_topic':'nimbus_bn/bus_reinit','value_template':'{{ value_json.v }}','json_attributes_topic':'nimbus_bn/bus_reinit',
         'availability_topic':'nimbus_bn/status','device':DEV,'icon':'mdi:lan-disconnect','state_class':'total_increasing'}
    cl.publish('homeassistant/sensor/nimbus_bn_bus_reinit/config',json.dumps(cfg,ensure_ascii=False),retain=True)
# BN_HA_DISCOVERY=0 skips the MQTT discovery configs (use it with the nimbus_flex Home Assistant integration,
# which reads the nimbus_bn/... topics itself). Values are published either way.
HA_DISCOVERY=os.environ.get('BN_HA_DISCOVERY','1')!='0'
def on_connect(c,u,f,rc,p=None):
    c.publish('nimbus_bn/status','online',retain=True)
    if HA_DISCOVERY: discovery(); discovery_extra(); discovery_clock(); discovery_hpstate(); discovery_casterr(); discovery_quiet(); discovery_reinit()
cl.on_connect=on_connect
cl.connect(MQTT_HOST,int(os.environ.get('BN_MQTT_PORT','1883')),60); cl.loop_start()
state={}; last_pub={}
try: state=json.load(open(STATEF))
except Exception: pass
def conv(idh,raw,L):
    c=CAT.get(idh,{})
    v=int.from_bytes(raw,'little',signed=(L==2 and c.get('signed',True)))
    if c.get('fmt')=='hhmm': return '%02d:%02d'%(raw[1] if L==2 else 0,raw[0]), v
    if c.get('enum'): return c['enum'].get(str(v),str(v)), v
    s=c.get('scale',1)
    return (round(v/s,2) if s!=1 else v), v
def handle(ts,idh,raw,L,src,pb,mnmx=None):
    val,rawv=conv(idh,raw,L)
    e=state.setdefault(idh,{'n':0}); e['n']+=1; e.update({'raw':rawv,'len':L,'ts':ts,'src':src,'pb':pb})
    if mnmx: e['min'],e['max']=mnmx
    c=CAT.get(idh)
    if c and c.get('ha'):
        now=time.time(); key=(val,)
        if last_pub.get(idh,(None,0))[0]!=key or now-last_pub[idh][1]>1800:
            msg={'v':val,'raw':rawv,'ts':ts,'src':src,'pb':pb,'sensys':c.get('sensys',''),'nozime':c.get('desc',''),'rakstams':c.get('writable','')}
            if mnmx:
                s=c.get('scale',1); msg['min']=mnmx[0]/s if s!=1 else mnmx[0]; msg['max']=mnmx[1]/s if s!=1 else mnmx[1]
            cl.publish('nimbus_bn/'+idh,json.dumps(msg,ensure_ascii=False),retain=True); last_pub[idh]=(key,now)
SCHED={}
try: SCHED=json.load(open(BASE+'/schedules.json'))
except Exception: pass
PROGS={'0f':'buffer','07':'DHW','01':'Z1'}
def pubx(topic,msg): cl.publish('nimbus_bn/'+topic,json.dumps(msg,ensure_ascii=False),retain=True)
def holiday(ts,src,d):
    st=d[0]; v={0:T('home','home'),3:T('away','away')}.get(st,str(st))
    end=None if st==0 else '%02d.%02d.20%02d %02d:%02d'%(d[3],d[4],d[5],d[2],d[1])
    key=(v,end)
    if last_pub.get('2071',(None,0))[0]!=key or time.time()-last_pub['2071'][1]>1800:
        pubx('2071',{'v':v,'beigas':end,'raw':d.hex(),'ts':ts,'src':src,'sensys':T('main_screen','main screen'),'nozime':T('holiday_desc','Holiday mode (0 = home, 3 = away) and end time'),'rakstams':T('w_user_app','yes, user (app)')})
        last_pub['2071']=(key,time.time())
def bits(hx):
    # 2051: 1 byte = 1 hour; low nibble = first half-hour. Returns 48 chars '1' comfort / '0' eco
    b=bytes.fromhex(hx); return ''.join(('1' if x&0x0f else '0')+('1' if x>>4 else '0') for x in b)
def periods(nib):
    out=[];i=0
    while i<48:
        if nib[i]!='0':
            j=i
            while j<48 and nib[j]!='0': j+=1
            out.append('%02d:%02d–%02d:%02d'%(i//2,30*(i%2),j//2,30*(j%2))); i=j
        else: i+=1
    return ', '.join(out) if out else T('none','none')
def sched(ts,src,d):
    prog='%02x'%d[1]; day=d[0]&0x0f; half=d[0]>>4
    SCHED.setdefault(prog,{}).setdefault(str(day),['','']); SCHED[prog][str(day)][half]=d[2:14].hex()
    if prog in PROGS: publish_sched(prog)
def publish_sched(prog):
    lt=time.localtime(); day=str((lt.tm_wday+1)%7)   # 0 = Sunday (assumption)
    h=SCHED.get(prog,{}).get(day)
    if not h or not h[0] or not h[1]: return
    nib=bits(h[0]+h[1]); idx=lt.tm_hour*2+(1 if lt.tm_min>=30 else 0)
    week={}
    for dd in range(7):
        hh=SCHED.get(prog,{}).get(str(dd))
        week[str(dd)]=bits(hh[0]+hh[1]) if hh and len(hh[0])==24 and len(hh[1])==24 else ''
    now=T('comfort','comfort') if nib[idx]!='0' else T('eco','eco')
    key=(now,nib,json.dumps(week,sort_keys=True))
    if last_pub.get('s'+prog,(None,0))[0]!=key or time.time()-last_pub['s'+prog][1]>600:
        pubx('sched_'+prog,{'v':now,'sodien_komforts':periods(nib),'diena':int(day),'nedela':week,'nedela_teksts':{k:periods(v) if v else '?' for k,v in week.items()},'ts':time.strftime('%Y-%m-%d %H:%M:%S'),'sensys':T('time_programs','time programs'),'nozime':T('sched_desc','From the schedule (2051, program %s): comfort or eco now; day index 0 = Sunday (assumption)')%prog,'rakstams':T('w_user_app','yes, user (app)')})
        last_pub['s'+prog]=(key,time.time())
CLK={'prev':None,'prevts':None,'off':None,'pub':0}
def clock(ts_full,src,d):
    # 2070 from Sensys (10): [min][hour][day][month][weekday][yy][?]; minute resolution.
    # Offset is measured at each Sensys minute change: Sensys hh:mm:00 minus local time of the change.
    import datetime as _dt
    try:
        st=_dt.datetime(2000+d[5],d[3],d[2],d[1],d[0])
        lt=_dt.datetime.strptime(ts_full,'%Y-%m-%d %H:%M:%S.%f')
    except Exception: return
    if CLK['prev'] is not None and st!=CLK['prev'] and CLK['prevts'] is not None and (lt-CLK['prevts']).total_seconds()<60:
        mid=CLK['prevts']+(lt-CLK['prevts'])/2
        off=round((st-mid).total_seconds())
        now=time.time()
        if CLK['off'] is None or abs(off-CLK['off'])>=5 or now-CLK['pub']>1800:
            pubx('clock',{'v':off,'sensys_laiks':st.strftime('%d.%m.%Y %H:%M'),'precizitate_s':round((lt-CLK['prevts']).total_seconds()/2),
                          'ts':ts_full[:19],'src':src,'sensys':T('clock_menu','19.0.3 / 19.0.x date and time'),
                          'nozime':T('clock_desc','Seconds the Sensys clock is ahead (+) or behind (-) the NTP time of the host')})
            CLK['pub']=now
        CLK['off']=off
    CLK['prev']=st; CLK['prevts']=lt
# --- Bus re-initialisation: a fast 203a sequence (up to 51 steps ~125 ms apart: 02 09 0a ... 50 fe) with
# 2031/2034/2036 around it. Seen when a participant appears or changes role (Sensys restart, service, or an
# unexpected read from ebusd's own address 31 = Sensys role Z5). Our EM also sends a single 00 fe 203a 1e
# every ~10 s; that heartbeat is not counted. A run = 203a frames less than 2 s apart; it counts once it reaches
# 10 frames, and runs less than 30 s apart belong to the same re-initialisation.
RI={'run_start':None,'run_last':None,'run_steps':0,'start':None,'end':None,'last':None,'lastwall':0,'steps':0,
    'src':None,'final':False,'count':state.get('_bus_reinit',{}).get('n',0),'pub':0}
def _secs(a,b):
    import datetime as _d
    f='%Y-%m-%d %H:%M:%S'
    return (_d.datetime.strptime(b,f)-_d.datetime.strptime(a,f)).total_seconds()
def pub_reinit():
    pubx('bus_reinit',{'v':RI['count'],'active':RI['start'] is not None and RI['end'] is None,'start':RI['start'],'end':RI['end'],
        'steps':RI['steps'],'complete':RI['final'],'src':RI['src'],'ts':RI['last'],
        'nozime':T('bus_reinit_desc','Count of bus re-initialisations seen by the decoder (fast 203a sequence, up to 51 steps ending in fe). '
                   'Each one makes the energy manager re-read all participants; the heat pump may pause for ~2 min.')})
    RI['pub']=time.time()
def reinit_close():
    if RI['start'] is not None and RI['end'] is None:
        RI['end']=RI['last']; pub_reinit()
def reinit(ts,src,d):
    if RI['run_last'] is None or _secs(RI['run_last'],ts)>2:
        RI.update({'run_start':ts,'run_steps':0})
    RI['run_steps']+=1; RI['run_last']=ts
    if RI['run_steps']==10:                             # a real sequence, not the 10 s heartbeat
        if RI['last'] is not None and _secs(RI['last'],RI['run_start'])<=30:
            RI['end']=None; RI['steps']+=9              # second run of the same re-initialisation (often 2 runs ~3 s apart)
        else:
            reinit_close()
            RI.update({'start':RI['run_start'],'end':None,'src':src,'final':False,'steps':9}); RI['count']+=1
            state['_bus_reinit']={'n':RI['count']}; pub_reinit()
    if RI['start'] is not None and RI['end'] is None and RI['run_steps']>=10:
        RI['steps']+=1; RI['last']=ts; RI['lastwall']=time.time()
        if len(d)>=1 and d[0]==0xfe: RI['final']=True
def reinit_idle():
    # called from the main loop: publish the current count once after start (so HA entities exist before the
    # first event), and close an event 15 s after its last 203a frame
    if RI['pub']==0 and cl.is_connected(): pub_reinit()
    if RI['start'] is not None and RI['end'] is None and time.time()-RI['lastwall']>15: reinit_close()
rx_own=re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\.\d+ >(31fe2051[0-9a-f]+)')
def process(line):
    m=rx.search(line)
    if not m:
        # Our own schedule writes (ebusd, QQ=31, broadcast 2051): Sensys accepts them, so take them as current
        mo=rx_own.search(line)
        if mo:
            b=unesc(mo.group(2))
            if len(b)>=5+14 and b[4]==14: sched(mo.group(1),'31',b[5:19])
        return
    b=unesc(m.group(2))
    if m.group(2).startswith('1018200008c94bd1404bfd4cfd'): hpstate(m.group(1),b); return
    if m.group(2).startswith('10182000') and '4dfd' in m.group(2)[10:10+2*b[4]]: em_read(m.group(1),b); return
    if len(b)<6 or b[1]!=0xfe or b[2]!=0x20: return
    sb=b[3]; n=b[4]; d=b[5:5+n]
    if len(d)<n: return
    src='%02x'%b[0]; ts=m.group(1)
    if sb==0x04: casterr(ts,src,d); return
    if sb==0x3a: reinit(ts,src,d); return
    if sb==0x0e and n in (5,8):
        L=(n-2)//3; LENS.setdefault(d[:2].hex(),L)
        mn=int.from_bytes(d[2+L:2+2*L],'little',signed=(L==2)); mx=int.from_bytes(d[2+2*L:2+3*L],'little',signed=(L==2))
        handle(ts,d[:2].hex(),d[2:2+L],L,src,'200e',(mn,mx)); return
    if sb==0x70 and n==7 and b[0]==0x10: clock(line.split(' <')[0][-23:],src,d); return
    if sb==0x71 and n>=6: holiday(ts,src,d); return
    if sb==0x51 and n==14: sched(ts,src,d); return
    if sb not in (0x10,0x0f,0x20): return
    r=split(d,1 if sb in STAT else 0)
    if r is None: return
    for idh,v in r: handle(ts,idh,v,len(v),src,'20%02x'%sb)
def follow():
    f=None; ino=None; pos=0; lastsave=time.time()
    while True:
        try:
            st=os.stat(LOG)
            if f is None or st.st_ino!=ino or st.st_size<pos:
                if f: f.close()
                f=open(LOG,errors='ignore'); ino=st.st_ino
                if pos==0 or st.st_size<pos: f.seek(0,2)   # start at end first time / after truncation
                pos=f.tell()
            line=f.readline()
            if line:
                pos=f.tell(); process(line); continue
        except FileNotFoundError: pass
        except Exception as ex: print('err',ex,flush=True)
        reinit_idle()
        if time.time()-lastsave>300:
            json.dump(state,open(STATEF+'.tmp','w')); os.replace(STATEF+'.tmp',STATEF)
            json.dump(LENS,open(BASE+'/lens.json.tmp','w')); os.replace(BASE+'/lens.json.tmp',BASE+'/lens.json')
            json.dump(SCHED,open(BASE+'/schedules.json.tmp','w')); os.replace(BASE+'/schedules.json.tmp',BASE+'/schedules.json')
            for p in PROGS: publish_sched(p)
            lastsave=time.time()
        time.sleep(0.5)
signal.signal(signal.SIGTERM,lambda *a:(cl.publish('nimbus_bn/status','offline',retain=True),time.sleep(0.5),os._exit(0)))
follow()
