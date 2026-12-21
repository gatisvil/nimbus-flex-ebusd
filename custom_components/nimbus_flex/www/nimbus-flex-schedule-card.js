/**
 * Nimbus Flex schedule card, bundled with the nimbus_flex integration.
 *
 * Shows a Nimbus weekly program (2051, as the BridgeNet decoder reads it from Sensys)
 * next to a Home Assistant schedule helper, marks the differences and sends the
 * differing half-days with the nimbus_flex.sync_schedule action.
 *
 *   type: custom:nimbus-flex-schedule-card
 *   programs:
 *     - program: dhw            # dhw | buffer | zone_1
 *       schedule_entity: schedule.my_dhw_schedule
 *     - program: buffer
 *       schedule_entity: schedule.my_buffer_schedule
 *
 * Optional per program: name, nimbus_entity, comfort_entity, eco_entity,
 * comfort_label, eco_label. Optional for the card: title, config_entry_id,
 * show_now_line, show_legend.
 */

const CARD_TYPE = 'nimbus-flex-schedule-card';
const CARD_VERSION = '0.5.0';
const DOMAIN = 'nimbus_flex';

// integration entity keys (translation_key) per program
const PROGRAMS = {
  dhw: { now: 'dhw_schedule_now', comfort: 'dhw_comfort_temp', eco: 'dhw_reduced_temp' },
  buffer: { now: 'buffer_schedule_now', comfort: 'buffer_comfort_setpoint', eco: 'buffer_eco_setpoint' },
  zone_1: { now: 'z1_schedule_now', comfort: 'z1_comfort_temp', eco: 'z1_reduced_temp' },
};

const DAYS_MON_TO_SUN = [1, 2, 3, 4, 5, 6, 0];
const HA_DAY_KEYS = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];

const STRINGS = {
  en: {
    title: 'Heat pump schedules',
    prog_dhw: 'Hot water', prog_buffer: 'Buffer', prog_zone_1: 'Zone 1',
    day_short: ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'],
    day_full: ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
    comfort: 'Comfort', eco: 'Eco',
    leg_ha: 'HA only (will be added)', leg_nimbus: 'Nimbus only (will be removed)',
    differs: 'differs', not_read: 'not read', none: 'none',
    st_not_read: 'Not read from the heat pump yet',
    st_no_schedule: 'No Home Assistant schedule chosen',
    st_same: 'Same as the Home Assistant schedule',
    st_differs: 'Differs from the Home Assistant schedule: {days}',
    edit: 'Edit schedule', send: 'Send to heat pump',
    checking: 'Checking…', sending: 'Sending…',
    confirm_title: 'Send to the heat pump?',
    confirm_body: '{name}: {count} half-day(s) will be written ({days}).',
    confirm_rounded: 'Rounded to 30 minutes: {days}.',
    cancel: 'Cancel', confirm: 'Send',
    nothing: 'Nothing to send: the heat pump already has this schedule.',
    sent: 'Sent {count} half-day(s). Sensys shows the change within a few minutes.',
    error: 'Error: {msg}',
    no_program: 'Unknown program "{p}". Use dhw, buffer or zone_1.',
    nimbus: 'Nimbus', ha: 'HA',
  },
  lv: {
    title: 'Siltumsūkņa laika programmas',
    prog_dhw: 'Karstais ūdens', prog_buffer: 'Buferis', prog_zone_1: '1. zona',
    day_short: ['Sv', 'Pr', 'Ot', 'Tr', 'Ce', 'Pk', 'Se'],
    day_full: ['Svētdiena', 'Pirmdiena', 'Otrdiena', 'Trešdiena', 'Ceturtdiena', 'Piektdiena', 'Sestdiena'],
    comfort: 'Komforts', eco: 'Eko',
    leg_ha: 'Tikai HA (tiks pievienots)', leg_nimbus: 'Tikai Nimbus (tiks noņemts)',
    differs: 'atšķiras', not_read: 'nav nolasīts', none: 'nav',
    st_not_read: 'Vēl nav nolasīts no siltumsūkņa',
    st_no_schedule: 'Nav izvēlēts Home Assistant grafiks',
    st_same: 'Sakrīt ar Home Assistant grafiku',
    st_differs: 'Atšķiras no Home Assistant grafika: {days}',
    edit: 'Labot grafiku', send: 'Sūtīt uz siltumsūkni',
    checking: 'Pārbauda…', sending: 'Sūta…',
    confirm_title: 'Sūtīt uz siltumsūkni?',
    confirm_body: '{name}: ierakstāmās pusdienas – {count} ({days}).',
    confirm_rounded: 'Noapaļots līdz 30 minūtēm: {days}.',
    cancel: 'Atcelt', confirm: 'Sūtīt',
    nothing: 'Nav ko sūtīt: siltumsūknim jau ir šis grafiks.',
    sent: 'Nosūtīts (pusdienas: {count}). Sensys izmaiņas parāda dažu minūšu laikā.',
    error: 'Kļūda: {msg}',
    no_program: 'Nezināma programma "{p}". Lieto dhw, buffer vai zone_1.',
    nimbus: 'Nimbus', ha: 'HA',
  },
};

function fmt(str, vars) {
  return String(str).replace(/\{(\w+)\}/g, (m, k) => (vars && k in vars ? String(vars[k]) : m));
}

function parseTimeSlot(str, isEnd = false) {
  if (typeof str !== 'string') return null;
  const [hStr, mStr] = str.trim().split(':');
  const h = Number(hStr);
  const m = Number(mStr);
  if (!Number.isInteger(h) || !Number.isInteger(m)) return null;
  if (h === 24 && m === 0) return 48;
  if (isEnd && h === 0 && m === 0) return 48;
  if (isEnd && h === 23 && m === 59) return 48;
  return Math.max(0, Math.min(48, Math.floor((h * 60 + m + 15) / 30)));
}

function formatSlot(slot) {
  const s = Math.max(0, Math.min(48, slot));
  if (s === 48) return '24:00';
  const mins = s * 30;
  return `${String(Math.floor(mins / 60)).padStart(2, '0')}:${String(mins % 60).padStart(2, '0')}`;
}

function slotsToRanges(slots) {
  if (!Array.isArray(slots) || slots.length !== 48) return '';
  const out = [];
  let start = null;
  for (let i = 0; i < 48; i++) {
    if (slots[i] === 1 && start === null) start = i;
    else if (slots[i] !== 1 && start !== null) {
      out.push(`${formatSlot(start)}–${formatSlot(i)}`);
      start = null;
    }
  }
  if (start !== null) out.push(`${formatSlot(start)}–24:00`);
  return out.join(', ');
}

function blocksToSlots(blocks) {
  const slots = new Array(48).fill(0);
  if (!Array.isArray(blocks)) return slots;
  for (const blk of blocks) {
    if (!blk || !blk.from || !blk.to) continue;
    const s = parseTimeSlot(blk.from, false);
    const e = parseTimeSlot(blk.to, true);
    if (s === null || e === null) continue;
    for (let i = s; i < e && i < 48; i++) if (i >= 0) slots[i] = 1;
  }
  return slots;
}

function parseNimbusWeek(week) {
  if (!week || typeof week !== 'object') return null;
  const map = {};
  for (let d = 0; d < 7; d++) {
    const v = week[String(d)];
    if (typeof v !== 'string' || !/^[01]{48}$/.test(v)) return null;
    map[String(d)] = v.split('').map((ch) => (ch === '1' ? 1 : 0));
  }
  return map;
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function escapeAttr(value) {
  return escapeHtml(value).replace(/'/g, '&#39;');
}

class NimbusFlexScheduleCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._config = null;
    this._hass = null;
    this._schedules = null;
    this._fetching = false;
    this._active = 0;
    this._selectedDay = null;
    this._confirm = null; // dry-run result waiting for confirmation
    this._busy = null; // 'check' | 'send'
    this._feedback = null;
  }

  static getStubConfig() {
    return { programs: [{ program: 'dhw', schedule_entity: '' }] };
  }

  setConfig(config) {
    if (!config || typeof config !== 'object') throw new Error('Invalid card configuration.');
    const raw = Array.isArray(config.programs) && config.programs.length ? config.programs : [config];
    for (const p of raw) {
      if (!PROGRAMS[p.program]) throw new Error(fmt(STRINGS.en.no_program, { p: p.program }));
    }
    this._config = {
      title: config.title,
      config_entry_id: config.config_entry_id,
      show_now_line: config.show_now_line !== false,
      show_legend: config.show_legend !== false,
      programs: raw.map((p) => ({ ...p })),
    };
    if (this._active >= this._config.programs.length) this._active = 0;
    this._render();
    this._loadSchedules();
  }

  set hass(hass) {
    const prev = this._hass;
    this._hass = hass;
    if (!this._config) return;
    if (!prev) this._loadSchedules();
    if (this._changed(prev, hass)) {
      // a changed schedule helper must be fetched again for its blocks
      const sid = this._prog().schedule_entity;
      if (prev && sid && prev.states[sid] !== hass.states[sid]) this._loadSchedules();
      this._render();
    }
  }

  connectedCallback() {
    if (!this._tick) this._tick = setInterval(() => { this._render(); this._loadSchedules(); }, 60000);
  }

  disconnectedCallback() {
    if (this._tick) { clearInterval(this._tick); this._tick = null; }
  }

  getCardSize() {
    return this._config && this._config.programs.length > 1 ? 8 : 7;
  }

  getGridOptions() {
    return { columns: 'full', min_columns: 6, rows: 'auto' };
  }

  _t(key, vars) {
    const lang = ((this._hass && (this._hass.locale?.language || this._hass.language)) || 'en').split('-')[0];
    const table = STRINGS[lang] || STRINGS.en;
    const s = key in table ? table[key] : STRINGS.en[key];
    return vars ? fmt(s, vars) : s;
  }

  _prog() {
    return this._config.programs[this._active] || this._config.programs[0];
  }

  // entity of this integration by its translation key, unless the card config names one
  _entity(key, override) {
    if (override) return override;
    const ents = (this._hass && this._hass.entities) || {};
    for (const [id, e] of Object.entries(ents)) {
      if (e && e.platform === DOMAIN && e.translation_key === key) return id;
    }
    return '';
  }

  _ids(prog) {
    const keys = PROGRAMS[prog.program];
    return {
      now: this._entity(keys.now, prog.nimbus_entity),
      comfort: this._entity(keys.comfort, prog.comfort_entity),
      eco: this._entity(keys.eco, prog.eco_entity),
    };
  }

  _changed(prev, next) {
    if (!prev || !next || !prev.states || !next.states) return true;
    if (prev.locale !== next.locale || prev.entities !== next.entities) return true;
    const prog = this._prog();
    const ids = Object.values(this._ids(prog)).concat([prog.schedule_entity]).filter(Boolean);
    return ids.some((id) => prev.states[id] !== next.states[id]);
  }

  // blocks of the schedule helper, from the schedule.get_schedule action
  async _loadSchedules() {
    const sid = this._config && this._prog().schedule_entity;
    if (!sid || !this._hass || typeof this._hass.callService !== 'function' || this._fetching) return;
    this._fetching = true;
    try {
      const res = await this._hass.callService('schedule', 'get_schedule', {}, { entity_id: sid }, false, true);
      const resp = (res && res.response) || {};
      if (resp[sid]) {
        this._schedules = { ...(this._schedules || {}), [sid]: resp[sid] };
        this._render();
      }
    } catch (_err) {
      // shown as "no schedule"
    } finally {
      this._fetching = false;
    }
  }

  _haWeek(prog) {
    const sid = prog.schedule_entity;
    const src = sid && this._schedules && this._schedules[sid];
    if (!src) return null;
    const out = {};
    for (let d = 0; d < 7; d++) out[String(d)] = blocksToSlots(src[HA_DAY_KEYS[d]]);
    return out;
  }

  _label(prog, kind, entityId) {
    const own = prog[`${kind}_label`];
    if (own) return own;
    const base = this._t(kind);
    const st = entityId && this._hass && this._hass.states[entityId];
    if (st && st.state !== 'unknown' && st.state !== 'unavailable' && st.state !== '') {
      const unit = st.attributes && st.attributes.unit_of_measurement ? ` ${st.attributes.unit_of_measurement}` : '';
      return `${base} ${st.state}${unit}`;
    }
    return base;
  }

  _name(prog) {
    return prog.name || this._t(`prog_${prog.program}`);
  }

  // "Mon am" / "Tue" from the action result, shown as localized day and half
  _dayList(keys) {
    const en = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    const short = this._t('day_short');
    return keys.map((k) => {
      const [day, half] = String(k).split(' ');
      const idx = en.indexOf(day);
      const name = idx >= 0 ? short[idx] : day;
      if (half === 'am') return `${name} 00–12`;
      if (half === 'pm') return `${name} 12–24`;
      return name;
    }).join(', ');
  }

  async _callSync(dryRun) {
    const prog = this._prog();
    const data = { program: prog.program, schedule_entity: prog.schedule_entity, dry_run: dryRun };
    if (this._config.config_entry_id) data.config_entry_id = this._config.config_entry_id;
    const res = await this._hass.callService(DOMAIN, 'sync_schedule', data, undefined, false, true);
    return (res && res.response) || res || {};
  }

  async _check() {
    this._busy = 'check';
    this._feedback = null;
    this._render();
    try {
      await this._loadSchedules();
      const r = await this._callSync(true);
      const payloads = Array.isArray(r.payloads) ? r.payloads : [];
      if (!payloads.length) {
        this._flash('info', this._t('nothing'));
      } else {
        this._confirm = r;
      }
    } catch (err) {
      this._flash('error', this._t('error', { msg: (err && err.message) || err }));
    } finally {
      this._busy = null;
      this._render();
    }
  }

  async _send() {
    this._busy = 'send';
    this._render();
    try {
      const r = await this._callSync(false);
      const n = Array.isArray(r.payloads) ? r.payloads.length : 0;
      this._flash('info', r.sent ? this._t('sent', { count: n }) : this._t('nothing'));
    } catch (err) {
      this._flash('error', this._t('error', { msg: (err && err.message) || err }));
    } finally {
      this._busy = null;
      this._confirm = null;
      this._render();
    }
  }

  _flash(type, text) {
    this._feedback = { type, text };
    clearTimeout(this._fbTimer);
    this._fbTimer = setTimeout(() => { this._feedback = null; this._render(); }, type === 'error' ? 15000 : 8000);
  }

  _segments(nSlots, hSlots) {
    const kinds = new Array(48).fill('eco');
    for (let i = 0; i < 48; i++) {
      const n = nSlots[i] === 1;
      const h = hSlots ? hSlots[i] === 1 : null;
      if (h === null) kinds[i] = n ? 'both-comfort' : 'eco';
      else if (n && h) kinds[i] = 'both-comfort';
      else if (!n && !h) kinds[i] = 'eco';
      else if (!n && h) kinds[i] = 'ha-only';
      else kinds[i] = 'diff-slot';
    }
    const segs = [];
    let i = 0;
    while (i < 48) {
      const k = kinds[i];
      if (k === 'eco') { i++; continue; }
      let j = i + 1;
      while (j < 48 && kinds[j] === k) j++;
      segs.push({ start: i, end: j, kind: k });
      i = j;
    }
    return segs;
  }

  _render() {
    if (!this.shadowRoot || !this._config) return;
    const prog = this._prog();
    const states = (this._hass && this._hass.states) || {};
    const ids = this._hass ? this._ids(prog) : { now: '', comfort: '', eco: '' };
    const nowObj = ids.now ? states[ids.now] : null;
    const attrs = (nowObj && nowObj.attributes) || {};
    const nimbusWeek = parseNimbusWeek(attrs.week || attrs.nedela);
    const haWeek = this._haWeek(prog);
    const dayShort = this._t('day_short');
    const dayFull = this._t('day_full');
    const comfortLabel = this._label(prog, 'comfort', ids.comfort);
    const ecoLabel = this._label(prog, 'eco', ids.eco);

    const diffDays = [];
    if (nimbusWeek && haWeek) {
      for (const d of DAYS_MON_TO_SUN) {
        const n = nimbusWeek[String(d)];
        const h = haWeek[String(d)];
        if (n.some((v, i) => v !== h[i])) diffDays.push(dayShort[d]);
      }
    }

    let status;
    let tone;
    if (!nimbusWeek) { status = this._t('st_not_read'); tone = 'neutral'; }
    else if (!prog.schedule_entity || !haWeek) { status = this._t('st_no_schedule'); tone = 'neutral'; }
    else if (!diffDays.length) { status = this._t('st_same'); tone = 'success'; }
    else { status = this._t('st_differs', { days: diffDays.join(', ') }); tone = 'warning'; }

    const canEdit = Boolean(prog.schedule_entity);
    const canSend = Boolean(nimbusWeek && haWeek && diffDays.length && this._busy === null && !this._confirm);

    const now = new Date();
    const today = now.getDay();
    const nowPct = Math.max(0, Math.min(100, (((now.getHours() * 2) + now.getMinutes() / 30) / 48) * 100));

    const tabsHtml = this._config.programs.length > 1
      ? `<div class="tabs" role="tablist">${this._config.programs.map((p, idx) => `
          <button type="button" role="tab" aria-selected="${idx === this._active}"
            class="tab ${idx === this._active ? 'active' : ''}" data-prog="${idx}">${escapeHtml(this._name(p))}</button>
        `).join('')}</div>` : '';

    const legendHtml = this._config.show_legend
      ? `<div class="legend">
          <span class="leg"><i class="sw comfort"></i>${escapeHtml(comfortLabel)}</span>
          <span class="leg"><i class="sw eco"></i>${escapeHtml(ecoLabel)}</span>
          ${haWeek ? `<span class="leg"><i class="sw ha"></i>${escapeHtml(this._t('leg_ha'))}</span>
          <span class="leg"><i class="sw diff"></i>${escapeHtml(this._t('leg_nimbus'))}</span>` : ''}
        </div>` : '';

    const rowsHtml = DAYS_MON_TO_SUN.map((d) => {
      const key = String(d);
      const nSlots = nimbusWeek ? nimbusWeek[key] : null;
      const hSlots = haWeek ? haWeek[key] : null;
      const hasDiff = Boolean(nSlots && hSlots && nSlots.some((v, i) => v !== hSlots[i]));
      const nRanges = nSlots ? (slotsToRanges(nSlots) || this._t('none')) : this._t('not_read');
      const hRanges = hSlots ? (slotsToRanges(hSlots) || this._t('none')) : '–';
      const tip = `${dayFull[d]} — ${this._t('nimbus')}: ${nRanges} | ${this._t('ha')}: ${hRanges}`;
      const track = !nSlots
        ? `<div class="unread">${escapeHtml(this._t('not_read'))}</div>`
        : this._segments(nSlots, hSlots).map((s) => {
            const left = ((s.start / 48) * 100).toFixed(4);
            const width = (((s.end - s.start) / 48) * 100).toFixed(4);
            return `<div class="seg ${s.kind}" style="left:${left}%;width:${width}%;"></div>`;
          }).join('');
      const nowLine = this._config.show_now_line && d === today
        ? `<div class="now" style="left:${nowPct.toFixed(3)}%;"></div>` : '';
      const detail = this._selectedDay === d
        ? `<div class="detail"><strong>${escapeHtml(dayFull[d])}:</strong> ${escapeHtml(this._t('nimbus'))}: ${escapeHtml(nRanges)} · ${escapeHtml(this._t('ha'))}: ${escapeHtml(hRanges)}</div>` : '';
      return `
        <div class="row-wrap">
          <div class="row" data-day="${d}" title="${escapeAttr(tip)}">
            <div class="day-col">
              <span class="day-lbl">${escapeHtml(dayShort[d])}</span>
              ${hasDiff ? `<span class="diff-lbl">${escapeHtml(this._t('differs'))}</span>` : ''}
            </div>
            <div class="bar-col">
              <div class="grid-bg" aria-hidden="true">
                <i style="left:25%;"></i><i style="left:50%;"></i><i style="left:75%;"></i>
              </div>
              <div class="track">${track}</div>
              ${nowLine}
            </div>
          </div>
          ${detail}
        </div>`;
    }).join('');

    let confirmHtml = '';
    if (this._confirm) {
      const r = this._confirm;
      const count = (r.payloads || []).length;
      const rounded = Array.isArray(r.rounded) && r.rounded.length
        ? `<div class="confirm-body">${escapeHtml(this._t('confirm_rounded', { days: this._dayList(r.rounded) }))}</div>` : '';
      confirmHtml = `<div class="confirm" role="dialog">
          <div class="confirm-title">${escapeHtml(this._t('confirm_title'))}</div>
          <div class="confirm-body">${escapeHtml(this._t('confirm_body', { name: this._name(prog), count, days: this._dayList(r.differs || []) }))}</div>
          ${rounded}
          <div class="confirm-btns">
            <button type="button" class="btn" data-act="cancel">${escapeHtml(this._t('cancel'))}</button>
            <button type="button" class="btn primary" data-act="confirm" ${this._busy ? 'disabled' : ''}>${escapeHtml(this._busy === 'send' ? this._t('sending') : this._t('confirm'))}</button>
          </div>
        </div>`;
    }

    const fbHtml = this._feedback
      ? `<div class="fb ${this._feedback.type}">${escapeHtml(this._feedback.text)}</div>` : '';
    const sendText = this._busy === 'check' ? this._t('checking') : this._t('send');

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          --c-comfort: var(--warning-color, #e67e22);
          --c-diff: var(--error-color, #d32f2f);
          --c-ha: color-mix(in srgb, var(--primary-color, #03a9f4) 55%, transparent);
          --c-eco: color-mix(in srgb, var(--primary-text-color, #000) 4%, transparent);
          --c-line: var(--divider-color, rgba(127, 127, 127, 0.25));
        }
        ha-card {
          display: block;
          background: var(--card-background-color, #fff);
          color: var(--primary-text-color, #212121);
          border-radius: var(--ha-card-border-radius, 12px);
          padding: 16px;
          box-sizing: border-box;
          overflow: hidden;
        }
        .hdr { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
        .title { margin: 0; font-size: 1.15rem; font-weight: 500; }
        .ts { font-size: 0.76rem; color: var(--secondary-text-color); }
        .tabs { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 10px; }
        .tab {
          background: transparent; color: var(--secondary-text-color); border: 1px solid var(--c-line);
          border-radius: 8px; padding: 4px 10px; font-size: 0.82rem; cursor: pointer;
        }
        .tab.active {
          color: var(--primary-text-color); font-weight: 500;
          border-color: var(--primary-color, #03a9f4);
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 14%, transparent);
        }
        .status {
          display: flex; align-items: center; gap: 8px; padding: 7px 10px; border-radius: 8px;
          font-size: 0.86rem; border: 1px solid var(--c-line); background: var(--c-eco); margin-bottom: 10px;
        }
        .status.success { border-color: var(--success-color, #2e7d32); background: color-mix(in srgb, var(--success-color, #2e7d32) 14%, transparent); }
        .status.warning { border-color: var(--warning-color, #ed6c02); background: color-mix(in srgb, var(--warning-color, #ed6c02) 15%, transparent); }
        .status.info { border-color: var(--info-color, #0288d1); background: color-mix(in srgb, var(--info-color, #0288d1) 14%, transparent); }
        .status.error { border-color: var(--error-color, #d32f2f); background: color-mix(in srgb, var(--error-color, #d32f2f) 14%, transparent); }
        .dot { width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; background: var(--secondary-text-color); }
        .status.success .dot { background: var(--success-color, #2e7d32); }
        .status.warning .dot { background: var(--warning-color, #ed6c02); }
        .status.info .dot { background: var(--info-color, #0288d1); }
        .status.error .dot { background: var(--error-color, #d32f2f); }
        .legend { display: flex; gap: 12px; flex-wrap: wrap; font-size: 0.78rem; color: var(--secondary-text-color); margin-bottom: 10px; }
        .leg { display: inline-flex; align-items: center; gap: 5px; }
        .sw { width: 14px; height: 10px; border-radius: 3px; display: inline-block; }
        .sw.comfort { background: var(--c-comfort); }
        .sw.eco { background: var(--c-eco); border: 1px solid var(--c-line); }
        .sw.diff { background: color-mix(in srgb, var(--c-diff) 35%, transparent); border: 1.5px solid var(--c-diff); box-sizing: border-box; }
        .sw.ha { background: var(--c-ha); border: 1.5px solid var(--c-diff); box-sizing: border-box; }
        .axis { display: flex; align-items: center; margin-bottom: 4px; }
        .axis-pad { width: 56px; flex-shrink: 0; }
        .ticks { position: relative; flex: 1; height: 16px; font-size: 0.72rem; color: var(--secondary-text-color); }
        .ticks span { position: absolute; transform: translateX(-50%); white-space: nowrap; }
        .ticks span.t0 { transform: none; }
        .ticks span.t24 { transform: translateX(-100%); }
        .rows { display: flex; flex-direction: column; gap: 5px; }
        .row { display: flex; align-items: center; gap: 6px; min-height: 28px; cursor: pointer; }
        .day-col { width: 50px; flex-shrink: 0; display: flex; flex-direction: column; line-height: 1.1; }
        .day-lbl { font-size: 0.82rem; font-weight: 500; }
        .diff-lbl { font-size: 0.65rem; font-weight: 600; color: var(--c-diff); }
        .bar-col {
          position: relative; flex: 1; height: 26px; border-radius: 6px;
          background: var(--c-eco); border: 1px solid var(--c-line); overflow: hidden;
        }
        .grid-bg { position: absolute; inset: 0; pointer-events: none; }
        .grid-bg i { position: absolute; top: 0; bottom: 0; width: 1px; background: var(--c-line); opacity: 0.65; }
        .track { position: relative; width: 100%; height: 100%; }
        .seg { position: absolute; top: 3px; bottom: 3px; border-radius: 4px; box-sizing: border-box; }
        .seg.both-comfort { background: var(--c-comfort); }
        .seg.nimbus-only { background: var(--c-comfort); opacity: 0.55; border: 1px dashed var(--c-diff); }
        .seg.ha-only { background: var(--c-ha); border: 1.5px solid var(--c-diff); }
        .seg.diff-slot { background: color-mix(in srgb, var(--c-diff) 35%, transparent); border: 1.5px solid var(--c-diff); }
        .unread {
          position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
          font-size: 0.74rem; color: var(--secondary-text-color);
          background: repeating-linear-gradient(-45deg, transparent, transparent 6px, color-mix(in srgb, var(--secondary-text-color) 8%, transparent) 6px, color-mix(in srgb, var(--secondary-text-color) 8%, transparent) 12px);
        }
        .now { position: absolute; top: 0; bottom: 0; width: 2px; background: var(--primary-color, #03a9f4); pointer-events: none; z-index: 3; }
        .detail {
          margin: 3px 0 4px 56px; padding: 6px 8px; border-radius: 6px;
          background: var(--c-eco); border: 1px solid var(--c-line); font-size: 0.76rem; color: var(--secondary-text-color);
        }
        .detail strong { color: var(--primary-text-color); }
        .confirm {
          margin-top: 12px; padding: 10px 12px; border-radius: 8px;
          border: 1px solid var(--warning-color, #ed6c02);
          background: color-mix(in srgb, var(--warning-color, #ed6c02) 12%, transparent);
        }
        .confirm-title { font-size: 0.88rem; font-weight: 600; margin-bottom: 4px; }
        .confirm-body { font-size: 0.8rem; color: var(--secondary-text-color); margin-bottom: 8px; }
        .confirm-btns { display: flex; justify-content: flex-end; gap: 8px; }
        .fb { margin-top: 10px; padding: 6px 10px; border-radius: 6px; font-size: 0.78rem; border: 1px solid var(--c-line); color: var(--secondary-text-color); }
        .fb.error { border-color: var(--c-diff); color: var(--c-diff); }
        .actions {
          display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; padding-top: 10px; border-top: 1px solid var(--c-line);
        }
        .btn {
          display: inline-flex; align-items: center; gap: 6px; padding: 7px 12px; border-radius: 8px;
          border: 1px solid var(--c-line); background: transparent; color: var(--primary-text-color);
          font-size: 0.82rem; font-weight: 500; cursor: pointer;
        }
        .btn.primary { background: var(--primary-color, #03a9f4); border-color: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); }
        .btn:disabled { opacity: 0.45; cursor: not-allowed; }
        @media (max-width: 420px) {
          ha-card { padding: 12px; }
          .axis-pad { width: 42px; }
          .day-col { width: 36px; }
          .detail { margin-left: 42px; }
          .btn { padding: 6px 9px; font-size: 0.78rem; }
        }
      </style>
      <ha-card>
        <div class="hdr">
          <h2 class="title">${escapeHtml(this._config.title || this._t('title'))}</h2>
        </div>
        ${tabsHtml}
        <div class="status ${tone}" role="status">
          <span class="dot" aria-hidden="true"></span>
          <span>${escapeHtml(status)}</span>
        </div>
        ${legendHtml}
        <div class="axis" aria-hidden="true">
          <div class="axis-pad"></div>
          <div class="ticks">
            <span class="t0" style="left:0%;">00:00</span>
            <span style="left:25%;">06:00</span>
            <span style="left:50%;">12:00</span>
            <span style="left:75%;">18:00</span>
            <span class="t24" style="left:100%;">24:00</span>
          </div>
        </div>
        <div class="rows">${rowsHtml}</div>
        ${confirmHtml}
        ${fbHtml}
        <div class="actions">
          <button type="button" class="btn" data-act="edit" ${canEdit ? '' : 'disabled'}>
            <ha-icon icon="mdi:calendar-edit"></ha-icon><span>${escapeHtml(this._t('edit'))}</span>
          </button>
          <button type="button" class="btn primary" data-act="send" ${canSend ? '' : 'disabled'}>
            <ha-icon icon="mdi:send"></ha-icon><span>${escapeHtml(sendText)}</span>
          </button>
        </div>
      </ha-card>
    `;
    this._bind();
  }

  _bind() {
    const r = this.shadowRoot;
    r.querySelectorAll('.tab').forEach((b) => b.addEventListener('click', () => {
      const idx = Number(b.getAttribute('data-prog'));
      if (Number.isInteger(idx) && idx !== this._active) {
        this._active = idx;
        this._selectedDay = null;
        this._confirm = null;
        this._feedback = null;
        this._render();
        this._loadSchedules();
      }
    }));
    r.querySelectorAll('.row').forEach((row) => row.addEventListener('click', () => {
      const d = Number(row.getAttribute('data-day'));
      this._selectedDay = this._selectedDay === d ? null : d;
      this._render();
    }));
    const prog = this._prog();
    r.querySelector('[data-act="edit"]')?.addEventListener('click', () => {
      if (!prog.schedule_entity) return;
      // the settings view of a schedule helper holds its weekly editor
      this.dispatchEvent(new CustomEvent('hass-more-info', {
        bubbles: true, composed: true, detail: { entityId: prog.schedule_entity, view: 'settings' },
      }));
    });
    r.querySelector('[data-act="send"]')?.addEventListener('click', () => this._check());
    r.querySelector('[data-act="cancel"]')?.addEventListener('click', () => { this._confirm = null; this._render(); });
    r.querySelector('[data-act="confirm"]')?.addEventListener('click', () => this._send());
  }
}

if (!customElements.get(CARD_TYPE)) {
  customElements.define(CARD_TYPE, NimbusFlexScheduleCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: CARD_TYPE,
    name: 'Nimbus Flex schedule',
    description: 'Nimbus weekly programs next to Home Assistant schedules, with sending of the differences',
  });
  console.info(`%c NIMBUS-FLEX-SCHEDULE-CARD %c ${CARD_VERSION} `, 'background:#e67e22;color:#fff', '');
}
