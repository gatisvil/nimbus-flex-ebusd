#!/usr/bin/env python3
"""Publish registers/registers.csv to MQTT so Home Assistant can search it.

Fetches the register reference (from GitHub or a local file), builds one compact
line per register and publishes it as the `rows` attribute of a retained MQTT
discovery sensor. Read-only towards the eBUS: it never touches the bus or ebusd.

Row format (fields separated by "~"):
  device ~ id ~ status symbol ~ label ~ Sensys menu ~ writable ~ unit ~ typical decoded value
Status symbols: ✅ confirmed, 🔸 hypothesis, ❔ unknown, ⛔ unsupported. Rows marked `artefact`
(decoder artefacts, not registers on this bus) are left out.

Usage:
  registers_to_mqtt.py [--labels local.json] [URL-or-path]

--labels: optional local-language overlay, e.g.
  {"name": "...", "object_id": "...", "labels": {"energymgr:6271": "..."},
   "writable": {"user": "...", "installer": "...", ...}, "device_codes": {"heatpump": "HP", ...}}

MQTT settings: BN_MQTT_HOST, BN_MQTT_PORT, BN_MQTT_USER, BN_MQTT_PASS or
BN_MQTT_ENV (file with EBUSD_MQTTPASS=...), same as decoder/bn.py.
"""
import argparse, csv, io, json, os, time, urllib.request
import paho.mqtt.client as mqtt

ap = argparse.ArgumentParser()
ap.add_argument('src', nargs='?',
                default='https://raw.githubusercontent.com/gatisvil/nimbus-flex-ebusd/main/registers/registers.csv')
ap.add_argument('--labels', help='local-language overlay JSON')
a = ap.parse_args()
LOC = json.load(open(a.labels, encoding='utf-8')) if a.labels else {}

DEV = {'heatpump': 'HP', 'energymgr': 'EM', 'gateway': 'GW', 'sensys': 'SY', 'kit': 'fc', 'broadcast': 'fe'}
DEV.update(LOC.get('device_codes', {}))
ST = {'confirmed': '✅', 'hypothesis': '🔸', 'unknown': '❔', 'unsupported': '⛔'}
WR = {'user': 'user', 'installer': 'installer', 'installer - do not change': 'do not change', 'read-only': 'no',
      'unknown effect - do not write': 'no?'}
WR.update(LOC.get('writable', {}))
LAB = LOC.get('labels', {})

if a.src.startswith('http'):
    text = urllib.request.urlopen(a.src, timeout=30).read().decode('utf-8')
else:
    text = open(a.src, encoding='utf-8').read()
lines = []
for r in csv.DictReader(io.StringIO(text)):
    if r['status'] == 'artefact':
        continue
    lab = (LAB.get(r['device'] + ':' + r['id']) or r.get('label') or '').replace('~', ' ')[:60]
    dec = (r.get('top_decoded') or '').split(', ')[0]
    lines.append('~'.join([DEV.get(r['device'], r['device']), r['id'], ST.get(r['status'], '?'), lab,
                           (r.get('sensys_menu') or '')[:18], WR.get(r.get('writable', ''), ''), r.get('unit', ''), dec]))
payload = {'rows': '\n'.join(lines), 'source': a.src, 'updated': time.strftime('%Y-%m-%d %H:%M')}

host = os.environ.get('BN_MQTT_HOST', 'localhost')
user = os.environ.get('BN_MQTT_USER', 'ebusd')
pw = os.environ.get('BN_MQTT_PASS') or [l.split('=', 1)[1].strip() for l in open(os.environ.get('BN_MQTT_ENV', '/opt/ebusd/mqtt.env'))
                                         if l.startswith('EBUSD_MQTTPASS=')][0]
cl = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2) if hasattr(mqtt, 'CallbackAPIVersion') else mqtt.Client()
cl.username_pw_set(user, pw)
cl.connect(host, int(os.environ.get('BN_MQTT_PORT', '1883')), 60)
cl.loop_start()
oid = LOC.get('object_id', 'nimbus_register_list')
cfg = {'name': LOC.get('name', 'Nimbus register list'), 'unique_id': oid, 'object_id': oid,
       'default_entity_id': 'sensor.' + oid,  # newer HA versions use this instead of object_id
       'state_topic': 'nimbus_bn/registers/state', 'json_attributes_topic': 'nimbus_bn/registers/attr',
       'icon': 'mdi:table-search', 'unit_of_measurement': 'ID',
       'device': {'identifiers': ['nimbus_bridgenet_decoder']}}
infos = [cl.publish('homeassistant/sensor/%s/config' % oid, json.dumps(cfg, ensure_ascii=False), retain=True),
         cl.publish('nimbus_bn/registers/attr', json.dumps(payload, ensure_ascii=False), retain=True)]
time.sleep(1)
infos.append(cl.publish('nimbus_bn/registers/state', str(len(lines)), retain=True))
for i in infos:
    i.wait_for_publish(10)
cl.loop_stop(); cl.disconnect()
print('published', len(lines), 'registers,', len(payload['rows']), 'bytes')
