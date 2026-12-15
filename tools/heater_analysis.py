#!/usr/bin/env python3
"""Backup heater diagnostics from the ebusd raw log archive (read-only, never touches the bus).

Parses ebusd raw log lines (archive .log.gz or live ebus_raw.log), decodes
  - 2000 multi-reads (request ID list + reply mask/values, any master, any slave),
  - 2010 / 200f / 2020 broadcasts ([ID][value][status]),
into a time series of selected IDs, resamples it to 1 minute, finds heater events
and tests integral hypotheses for the energy manager's auxiliary heater logic
(Sensys 1.3.3 delay timer, 1.3.4 release threshold, 1.3.5 reset threshold).

Usage:
  heater_analysis.py --registers registers.csv --out DIR LOG [LOG ...]

Outputs in DIR:
  heater_timeseries.csv  1-minute grid of the selected signals + integral variants
  heater_events.csv      heater-on periods (4bfd bit 0 / 1403) with the context at onset
  charge_periods.csv     buffer charge requests (ccf7 = 4) with peak integral values and heater flag
  heater_analysis.md     summary
"""
import argparse, csv, gzip, os, re, sys
from datetime import datetime, timedelta

# signal name -> (id, preferred source address or None, scale)
SIGNALS = {
    'em_heat_sources': ('4bfd', None, 1),     # 10 normal, 11 heater 1, 15 DHW boost / cleanse (this unit)
    'heater1':         ('1403', None, 1),     # heater 1 status 0/1 (polled by ebusd, may be sparse)
    'em_status':       ('c94b', None, 1),     # 2 heating, 3 temp reached, 4 DHW, 5 cleanse, 22 buffer heating
    'buffer_status':   ('ccf7', None, 1),     # 3 charged, 4 charge request, 9 electric charge request
    'buffer_sp':       ('649f', None, 10),    # buffer setpoint in effect
    'buffer_level':    ('d99c', None, 1),     # 1 reduced, 2 comfort
    'buffer_upper':    ('759e', None, 10),
    'buffer_lower':    ('769e', None, 10),
    'flow_sp':         ('6047', None, 10),    # EM flow setpoint
    'hp_flow':         ('7610', '1e', 10),
    'hp_return':       ('7710', '1e', 10),
    'outdoor':         ('7810', '1e', 10),
    'hp_mode':         ('ca46', '1e', 1),     # 3 heating, 4 heating boost, 9/17 defrost, 11 timeguard
    'comp_hz':         ('cb46', '1e', 1),
    'hp_power':        ('7c4f', '1e', 1),
    'dhw_temp':        ('7017', None, 10),
    'zone_demand':     ('011f', None, 1),
}
HOLD_MIN = 20          # forward-fill a value for at most this many minutes
DEFROST = {9, 17}

rx = re.compile(r'^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\.\d+ (.*)$')

def unesc(b):
    o = bytearray(); i = 0
    while i < len(b):
        if b[i] == 0xa9 and i + 1 < len(b):
            o.append(0xaa if b[i + 1] == 1 else 0xa9); i += 2
        else:
            o.append(b[i]); i += 1
    return bytes(o)

def load_widths(path):
    W = {}; WA = {}; DIV = {}
    for r in csv.DictReader(open(path, encoding='utf-8')):
        try: w = int(r['width'])
        except ValueError: continue
        W.setdefault(r['id'], w); WA[(r['address'], r['id'])] = w
    return W, WA

def frames(path):
    op = gzip.open if path.endswith('.gz') else open
    with op(path, 'rt', errors='ignore') as f:
        for line in f:
            m = rx.match(line)
            if not m: continue
            hx = re.sub(r'[^0-9a-fA-F]', '', m.group(2))
            if len(hx) < 10: continue
            try: yield m.group(1), unesc(bytes.fromhex(hx[:len(hx) // 2 * 2]))
            except ValueError: continue

def split_bc(d, st, W):
    def rec(i, acc):
        if i == len(d): return acc
        if i + 2 > len(d): return None
        idh = d[i:i + 2].hex()
        for L in ([W[idh]] if idh in W else [2, 1]):
            j = i + 2 + L + st
            if j <= len(d):
                r = rec(j, acc + [(idh, d[i + 2:i + 2 + L])])
                if r is not None: return r
        return None
    return rec(0, [])

def decode(path, W, WA, wanted):
    """yield (ts, src, id, int value)"""
    for ts, b in frames(path):
        if len(b) < 6 or b[2] != 0x20: continue
        qq, zz, sb, n = b[0], b[1], b[3], b[4]
        d = b[5:5 + n]
        if len(d) < n: continue
        if zz == 0xfe:
            if sb not in (0x10, 0x0f, 0x20): continue
            r = split_bc(d, 1 if sb in (0x10, 0x0f) else 0, W)
            if not r: continue
            src = '%02x' % qq
            for idh, v in r:
                if idh in wanted:
                    yield ts, src, idh, int.from_bytes(v, 'little', signed=(len(v) == 2))
            continue
        if sb != 0x00 or n < 2 or n % 2: continue
        ids = [d[k:k + 2].hex() for k in range(0, n, 2)]
        rest = b[5 + n + 1:]                       # after CRC
        if len(rest) < 3: continue
        if rest[0] in (0x00, 0xff): rest = rest[1:]  # ACK
        n2 = rest[0]; rd = rest[1:1 + n2]
        if len(rd) < n2 or n2 < 1: continue
        mask = rd[0]; vals = rd[1:]; pos = 0; src = '%02x' % zz
        ok = True; out = []
        for k, idh in enumerate(ids):
            if not (mask >> k) & 1: continue
            L = WA.get((src, idh)) or W.get(idh)
            if L is None:
                L = len(vals) - pos if k == len(ids) - 1 else None
            if L is None or pos + L > len(vals): ok = False; break
            out.append((idh, vals[pos:pos + L])); pos += L
        if not ok or pos != len(vals): continue
        for idh, v in out:
            if idh in wanted:
                yield ts, src, idh, int.from_bytes(v, 'little', signed=(len(v) == 2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--registers', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--release', type=float, default=200, help='1.3.4 release integral threshold (degC*min)')
    ap.add_argument('--reset', type=float, default=30, help='1.3.5 reset integral threshold (degC*min)')
    ap.add_argument('--delay', type=float, default=120, help='1.3.3 delay timer (min)')
    ap.add_argument('logs', nargs='+')
    a = ap.parse_args()
    W, WA = load_widths(a.registers)
    byid = {}
    for name, (idh, pref, sc) in SIGNALS.items(): byid.setdefault(idh, []).append((name, pref, sc))
    raw = {name: {} for name in SIGNALS}          # name -> {minute: value}
    for p in sorted(a.logs):
        for ts, src, idh, v in decode(p, W, WA, byid):
            for name, pref, sc in byid[idh]:
                if pref and src != pref: continue
                raw[name][ts[:16]] = v / sc if sc != 1 else v
    mins = sorted(set(k for d in raw.values() for k in d))
    if not mins: sys.exit('no data')
    t0 = datetime.strptime(mins[0], '%Y-%m-%d %H:%M'); t1 = datetime.strptime(mins[-1], '%Y-%m-%d %H:%M')
    rows = []; last = {n: (None, None) for n in SIGNALS}
    t = t0
    while t <= t1:
        k = t.strftime('%Y-%m-%d %H:%M'); row = {'time': k}
        for n in SIGNALS:
            if k in raw[n]: last[n] = (raw[n][k], t)
            v, tv = last[n]
            row[n] = v if tv is not None and (t - tv) <= timedelta(minutes=HOLD_MIN) else None
        rows.append(row); t += timedelta(minutes=1)

    # heater flag: 4bfd bit0 while not DHW boost (15), or 1403 = 1
    for r in rows:
        hs = r['em_heat_sources']
        r['heater'] = 1 if (hs is not None and int(hs) & 1 and int(hs) != 15) or r['heater1'] == 1 else 0
        r['dhw_or_cleanse'] = 1 if r['em_status'] in (4, 5) or r['em_heat_sources'] == 15 else 0
        r['defrost'] = 1 if r['hp_mode'] in DEFROST else 0

    # integral variants, accumulated while the buffer asks for heat (ccf7 = 4 or 9)
    VARS = {
        'I_A_buf': lambda r: (r['buffer_sp'] - r['buffer_upper']) if None not in (r['buffer_sp'], r['buffer_upper']) else None,
        'I_B_flow': lambda r: (r['flow_sp'] - r['hp_flow']) if None not in (r['flow_sp'], r['hp_flow']) else None,
        'I_C_spflow': lambda r: (r['buffer_sp'] - r['hp_flow']) if None not in (r['buffer_sp'], r['hp_flow']) else None,
    }
    # plain: positive error only; freeze: hold during DHW/cleanse/defrost; signed: negative error counts down;
    # dfreset: like freeze, but a defrost or DHW run resets the integral to 0
    MODES = {'plain': dict(freeze=False, neg=False, reset=False), 'freeze': dict(freeze=True, neg=False, reset=False),
             'signed': dict(freeze=True, neg=True, reset=False), 'dfreset': dict(freeze=True, neg=False, reset=True)}
    acc = {(v, m): 0.0 for v in VARS for m in MODES}
    req_min = 0
    for r in rows:
        req = r['buffer_status'] in (4, 9)
        req_min = req_min + 1 if req else 0
        r['req_minutes'] = req_min
        for v, f in VARS.items():
            e = f(r)
            for m, o in MODES.items():
                key = (v, m)
                if not req or (o['reset'] and (r['dhw_or_cleanse'] or r['defrost'])): acc[key] = 0.0
                elif e is not None and not (o['freeze'] and (r['dhw_or_cleanse'] or r['defrost'])):
                    acc[key] = max(0.0, acc[key] + (e if o['neg'] else max(0.0, e)))
                r['%s_%s' % (v, m)] = round(acc[key], 1)

    os.makedirs(a.out, exist_ok=True)
    cols = list(rows[0].keys())
    with open(os.path.join(a.out, 'heater_timeseries.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)

    ikeys = [c for c in cols if c.startswith('I_')]
    # heater events
    ev = []; on = None
    for i, r in enumerate(rows):
        if r['heater'] and on is None: on = i
        if (not r['heater'] or i == len(rows) - 1) and on is not None:
            s = rows[on]; pre = rows[on - 1] if on else s
            e = {'start': s['time'], 'end': r['time'], 'minutes': i - on,
                 'outdoor': s['outdoor'], 'buffer_sp': s['buffer_sp'], 'buffer_upper': s['buffer_upper'],
                 'hp_flow': s['hp_flow'], 'flow_sp': s['flow_sp'], 'comp_hz': s['comp_hz'], 'hp_mode': s['hp_mode'],
                 'buffer_status': s['buffer_status'], 'em_status': s['em_status'], 'req_minutes': pre['req_minutes']}
            for k in ikeys: e[k] = pre[k]
            ev.append(e); on = None
    # merge gaps < 5 min
    merged = []
    for e in ev:
        if merged and (datetime.strptime(e['start'], '%Y-%m-%d %H:%M') - datetime.strptime(merged[-1]['end'], '%Y-%m-%d %H:%M')).total_seconds() < 300:
            merged[-1]['end'] = e['end']; merged[-1]['minutes'] += e['minutes']
        else: merged.append(e)
    ev = merged
    if ev:
        with open(os.path.join(a.out, 'heater_events.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, list(ev[0].keys())); w.writeheader(); w.writerows(ev)

    # charge periods
    cp = []; st = None
    for i, r in enumerate(rows):
        req = r['buffer_status'] in (4, 9)
        if req and st is None: st = i
        if (not req or i == len(rows) - 1) and st is not None:
            seg = rows[st:i + 1]
            hidx = next((j for j, x in enumerate(seg) if x['heater']), None)
            c = {'start': seg[0]['time'], 'end': r['time'], 'minutes': len(seg), 'heater': 1 if hidx is not None else 0,
                 'heater_after_min': hidx, 'outdoor_min': min((x['outdoor'] for x in seg if x['outdoor'] is not None), default=None)}
            for k in ikeys:
                vals = [x[k] for x in (seg[:hidx] if hidx else seg)]
                c[k + '_peak'] = max(vals) if vals else None
            cp.append(c); st = None
    if cp:
        with open(os.path.join(a.out, 'charge_periods.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, list(cp[0].keys())); w.writeheader(); w.writerows(cp)

    # summary: for each variant, how well does "peak >= release" separate charge periods with/without heater
    long_cp = [c for c in cp if c['minutes'] >= 30]
    lines = ['# Backup heater analysis', '', 'Data: %s to %s, %d heater events, %d charge periods (>= 30 min: %d).' % (rows[0]['time'], rows[-1]['time'], len(ev), len(cp), len(long_cp)), '',
             'Thresholds tested: release %g, reset %g, delay %g min.' % (a.release, a.reset, a.delay), '',
             '| variant | heater periods: integral at onset (min / median / max) | no-heater periods: peak (max) | periods correctly split at release |', '|---|---|---|---|']
    for k in ikeys:
        h = sorted(c[k + '_peak'] for c in long_cp if c['heater'] and c[k + '_peak'] is not None)
        nh = sorted(c[k + '_peak'] for c in long_cp if not c['heater'] and c[k + '_peak'] is not None)
        good = sum(1 for c in long_cp if c[k + '_peak'] is not None and (c[k + '_peak'] >= a.release) == bool(c['heater']))
        med = h[len(h) // 2] if h else None
        lines.append('| %s | %s / %s / %s | %s | %d of %d |' % (k, h[0] if h else '-', med if med is not None else '-', h[-1] if h else '-', nh[-1] if nh else '-', good, len(long_cp)))
    lines += ['', 'Delay check: minutes of charge request before each heater onset: ' + ', '.join(str(e['req_minutes']) for e in ev)]
    # model fit: delay timer (1.3.3) from the start of the charge request, then integral of
    # (buffer setpoint in effect - buffer upper probe); a DHW run restarts the timer; heater at threshold
    def simulate(D, TH):
        pred = []; t = 0; I = 0.0; on = False
        for i, x in enumerate(rows):
            if x['buffer_status'] not in (4, 9) or x['dhw_or_cleanse']:
                t = 0; I = 0.0; on = False; continue
            t += 1
            if t <= D or x['buffer_sp'] is None or x['buffer_upper'] is None: continue
            I += max(0.0, x['buffer_sp'] - x['buffer_upper'])
            if not on and I >= TH: on = True; pred.append(i)
        return pred
    act = [i for i, x in enumerate(rows) if x['heater'] and (i == 0 or not rows[i - 1]['heater'])]
    lines += ['', '## Model: delay %g min, then integral of (649f - 759e), DHW restarts the timer' % a.delay, '',
              '| threshold | onsets predicted within 30 min | false alarms | onset error, min (median) |', '|---|---|---|---|']
    for TH in sorted(set([a.release, 200, 250, 300, 350])):
        pred = simulate(a.delay, TH); used = set(); err = []
        for x in act:
            c = [q for q in pred if abs(q - x) <= 30 and q not in used]
            if c:
                q = min(c, key=lambda q: abs(q - x)); used.add(q); err.append(q - x)
        err.sort()
        lines.append('| %g | %d of %d | %d | %s |' % (TH, len(used), len(act), len(pred) - len(used), err[len(err) // 2] if err else '-'))
    open(os.path.join(a.out, 'heater_analysis.md'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))

if __name__ == '__main__':
    main()
