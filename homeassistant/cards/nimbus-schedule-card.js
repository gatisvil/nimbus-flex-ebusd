/**
 * Nimbus Schedule Card (Home Assistant Lovelace custom element)
 * Visualizes Nimbus eBUS weekly schedule vs. HA schedule helper, highlights differences,
 * and provides safe actions (edit via helpers page, compare script, send script with confirmation).
 *
 * Superseded by the card bundled with the nimbus_flex integration
 * (custom:nimbus-flex-schedule-card, see docs/home-assistant-integration.md).
 */

const DAYS_MON_TO_SUN = [1, 2, 3, 4, 5, 6, 0];
const DAY_SHORT = { 1: 'Mo', 2: 'Tu', 3: 'We', 4: 'Th', 5: 'Fr', 6: 'Sa', 0: 'Su' };
const DAY_FULL = {
  1: 'Monday',
  2: 'Tuesday',
  3: 'Wednesday',
  4: 'Thursday',
  5: 'Friday',
  6: 'Saturday',
  0: 'Sunday',
};
const HA_DAY_KEYS = {
  0: 'sunday',
  1: 'monday',
  2: 'tuesday',
  3: 'wednesday',
  4: 'thursday',
  5: 'friday',
  6: 'saturday',
};

function parseTimeSlot(str, isEnd = false) {
  if (typeof str !== 'string') return null;
  const [hStr, mStr] = str.trim().split(':');
  const h = Number(hStr);
  const m = Number(mStr);
  if (!Number.isInteger(h) || !Number.isInteger(m)) return null;
  if (h === 24 && m === 0) return 48;
  if (isEnd && h === 0 && m === 0) return 48;
  return Math.max(0, Math.min(48, Math.round((h * 60 + m) / 30)));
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
      out.push(`${formatSlot(start)}-${formatSlot(i)}`);
      start = null;
    }
  }
  if (start !== null) out.push(`${formatSlot(start)}-24:00`);
  return out.join(', ');
}

function decodeHex12(hexStr) {
  const clean = (hexStr || '').trim().replace(/^0x/i, '');
  if (!/^[0-9a-fA-F]{12}$/.test(clean)) return null;
  const slots = [];
  for (let i = 0; i < 12; i++) {
    const nibble = parseInt(clean[i], 16);
    for (let b = 3; b >= 0; b--) slots.push((nibble >> b) & 1 ? 1 : 0);
  }
  return slots;
}

function parseHaCode(codeStr) {
  if (typeof codeStr !== 'string') return null;
  const parts = codeStr.split(',').map((p) => p.trim()).filter(Boolean);
  if (parts.length !== 7) return null;
  const map = {};
  for (let d = 0; d < 7; d++) {
    const slots = decodeHex12(parts[d]);
    if (!slots) return null;
    map[String(d)] = slots;
  }
  return map;
}

function blocksToSlots(blocks) {
  const slots = new Array(48).fill(0);
  if (!Array.isArray(blocks)) return slots;
  for (const blk of blocks) {
    if (!blk || !blk.from || !blk.to) continue;
    const s = parseTimeSlot(blk.from, false);
    const e = parseTimeSlot(blk.to, true);
    if (s === null || e === null) continue;
    for (let i = s; i < e && i < 48; i++) {
      if (i >= 0) slots[i] = 1;
    }
  }
  return slots;
}

function parseNimbusWeek(nedela) {
  if (!nedela || typeof nedela !== 'object') return null;
  const map = {};
  for (let d = 0; d < 7; d++) {
    const k = String(d);
    const v = nedela[k];
    if (typeof v !== 'string' || v.length !== 48 || !/^[01]{48}$/.test(v)) return null;
    map[k] = v.split('').map((ch) => (ch === '1' ? 1 : 0));
  }
  return map;
}

function getStatusTone(text) {
  if (typeof text !== 'string') return 'neutral';
  const t = text.trim().toLowerCase();
  if (t.startsWith('✅') || t.startsWith('✓') || t.toLowerCase().startsWith('same')) return 'success';
  if (t.startsWith('⚠') || t.startsWith('!') || t.toLowerCase().startsWith('differs')) return 'warning';
  if (t.startsWith('📤') || t.toLowerCase().includes('sent')) return 'info';
  if (t.startsWith('⛔') || t.toLowerCase().includes('error')) return 'error';
  return 'neutral';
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

class NimbusScheduleCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._config = null;
    this._hass = null;
    this._schedulesByEntity = null;
    this._fetchingSchedules = false;
    this._trackedScheduleEntity = null;
    this._activeProgramIdx = 0;
    this._selectedDay = null;
    this._confirmSend = false;
    this._busyAction = null;
    this._feedback = null;
  }

  setConfig(config) {
    if (!config || typeof config !== 'object') {
      throw new Error('Invalid card configuration.');
    }
    const rawPrograms = Array.isArray(config.programs) && config.programs.length > 0
      ? config.programs
      : [config];

    this._config = {
      title: config.title || 'Heat pump schedule',
      comfort_label: config.comfort_label || 'Comfort',
      eco_label: config.eco_label || 'Eco',
      show_now_line: config.show_now_line !== false,
      show_legend: config.show_legend !== false,
      programs: rawPrograms.map((p, idx) => ({
        name: p.name || p.title || (rawPrograms.length === 1 ? (config.title || 'Schedule') : `Program ${idx + 1}`),
        nimbus_entity: p.nimbus_entity || '',
        schedule_entity: p.schedule_entity || '',
        ha_code_entity: p.ha_code_entity || '',
        status_entity: p.status_entity || '',
        compare_script: p.compare_script || '',
        send_script: p.send_script || '',
        comfort_label: p.comfort_label || config.comfort_label || 'Comfort',
        eco_label: p.eco_label || config.eco_label || 'Eco',
      })),
    };

    if (this._activeProgramIdx >= this._config.programs.length) this._activeProgramIdx = 0;
    this._render();
    this._loadSchedules(true);
  }

  set hass(hass) {
    const prev = this._hass;
    this._hass = hass;
    if (!this._config) return;

    const prog = this._currentProgram();
    const schedId = prog ? prog.schedule_entity : '';
    if (schedId && schedId !== this._trackedScheduleEntity) {
      this._trackedScheduleEntity = schedId;
      this._schedulesByEntity = null;
      this._loadSchedules(true);
    } else if (!prev && schedId) {
      this._loadSchedules(false);
    }

    if (this._didEntitiesChange(prev, hass)) {
      this._render();
    }
  }

  connectedCallback() {
    if (!this._tick) this._tick = setInterval(() => this._render(), 60000);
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

  _currentProgram() {
    if (!this._config || !this._config.programs.length) return null;
    return this._config.programs[this._activeProgramIdx] || this._config.programs[0];
  }

  _didEntitiesChange(prevHass, nextHass) {
    if (!prevHass || !nextHass || !prevHass.states || !nextHass.states) return true;
    const prog = this._currentProgram();
    if (!prog) return true;
    const ids = [prog.nimbus_entity, prog.schedule_entity, prog.ha_code_entity, prog.status_entity].filter(Boolean);
    return ids.some((id) => prevHass.states[id] !== nextHass.states[id]);
  }

  async _loadSchedules(force = false) {
    const prog = this._currentProgram();
    if (!prog || !prog.schedule_entity || !this._hass || typeof this._hass.callWS !== 'function') return;
    if (this._fetchingSchedules) return;
    if (!force && this._schedulesByEntity && this._schedulesByEntity[prog.schedule_entity]) return;

    this._fetchingSchedules = true;
    try {
      const res = await this._hass.callWS({ type: 'schedule/list' });
      if (res && Array.isArray(res.schedules)) {
        const map = {};
        for (const item of res.schedules) {
          if (item && item.entity_id) map[item.entity_id] = item;
        }
        this._schedulesByEntity = map;
        this._render();
      }
    } catch (_err) {
      // Fallback to state attributes if WS call is unavailable
    } finally {
      this._fetchingSchedules = false;
    }
  }

  _getHaWeekSlots(prog) {
    if (prog.ha_code_entity && this._hass && this._hass.states && this._hass.states[prog.ha_code_entity]) {
      const parsed = parseHaCode(this._hass.states[prog.ha_code_entity].state);
      if (parsed) return parsed;
    }
    if (prog.schedule_entity && this._schedulesByEntity && this._schedulesByEntity[prog.schedule_entity]) {
      const item = this._schedulesByEntity[prog.schedule_entity];
      const week = item.schedule || item;
      const out = {};
      for (let d = 0; d < 7; d++) out[String(d)] = blocksToSlots(week[HA_DAY_KEYS[d]]);
      return out;
    }
    if (prog.schedule_entity && this._hass && this._hass.states && this._hass.states[prog.schedule_entity]) {
      const attrs = this._hass.states[prog.schedule_entity].attributes || {};
      if (Object.values(HA_DAY_KEYS).some((k) => Array.isArray(attrs[k]))) {
        const out = {};
        for (let d = 0; d < 7; d++) out[String(d)] = blocksToSlots(attrs[HA_DAY_KEYS[d]]);
        return out;
      }
    }
    return null;
  }

  _buildSegments(nSlots, hSlots, exactMatch) {
    const kinds = new Array(48).fill('eco');
    for (let i = 0; i < 48; i++) {
      const n = nSlots[i] === 1;
      const h = hSlots ? hSlots[i] === 1 : null;
      if (h === null) kinds[i] = n ? 'nimbus-only' : 'eco';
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
      segs.push({ start: i, end: j, kind: exactMatch ? 'both-comfort' : k });
      i = j;
    }
    return segs;
  }

  async _runScript(entityId, actionName) {
    if (!entityId || !this._hass || typeof this._hass.callService !== 'function') return;
    this._busyAction = actionName;
    this._feedback = null;
    this._render();
    try {
      await this._hass.callService('script', 'turn_on', { entity_id: entityId });
      this._feedback = {
        type: 'info',
        text: actionName === 'compare' ? 'Compare script started.' : 'Send script started.',
      };
    } catch (_err) {
      this._feedback = { type: 'error', text: 'Error while calling the script.' };
    } finally {
      this._busyAction = null;
      this._confirmSend = false;
      this._render();
      clearTimeout(this._fbTimer);
      this._fbTimer = setTimeout(() => { this._feedback = null; this._render(); }, 5000);
    }
  }

  _render() {
    if (!this.shadowRoot || !this._config) return;
    const prog = this._currentProgram();
    const states = this._hass && this._hass.states ? this._hass.states : {};
    const nimbusObj = prog.nimbus_entity ? states[prog.nimbus_entity] : null;
    const statusObj = prog.status_entity ? states[prog.status_entity] : null;

    const nimbusAttrs = nimbusObj && nimbusObj.attributes ? nimbusObj.attributes : {};
    const nimbusWeek = parseNimbusWeek(nimbusAttrs.nedela);
    const nimbusValid = nimbusWeek !== null;
    const nimbusText = nimbusAttrs.nedela_teksts && typeof nimbusAttrs.nedela_teksts === 'object'
      ? nimbusAttrs.nedela_teksts : {};
    const tsText = nimbusAttrs.ts ? String(nimbusAttrs.ts) : '';

    const haWeek = this._getHaWeekSlots(prog);
    const statusText = statusObj && typeof statusObj.state === 'string' && statusObj.state.trim()
      ? statusObj.state.trim()
      : (nimbusValid ? 'Status not available' : '(not read) Not read from the heat pump yet');
    const tone = getStatusTone(statusText);

    const canEdit = Boolean(prog.schedule_entity);
    const canCompare = Boolean(prog.compare_script) && this._busyAction === null;
    const canSend = nimbusValid && Boolean(prog.send_script) && this._busyAction === null;

    const now = new Date();
    const today = now.getDay();
    const nowPct = Math.max(0, Math.min(100, (((now.getHours() * 2) + now.getMinutes() / 30) / 48) * 100));

    const tabsHtml = this._config.programs.length > 1
      ? `<div class="tabs" role="tablist">${this._config.programs.map((p, idx) => `
          <button type="button" role="tab" aria-selected="${idx === this._activeProgramIdx}"
            class="tab ${idx === this._activeProgramIdx ? 'active' : ''}" data-prog="${idx}">${escapeHtml(p.name)}</button>
        `).join('')}</div>` : '';

    const legendHtml = this._config.show_legend
      ? `<div class="legend">
          <span class="leg"><i class="sw comfort"></i>${escapeHtml(prog.comfort_label)}</span>
          <span class="leg"><i class="sw eco"></i>${escapeHtml(prog.eco_label)}</span>
          <span class="leg"><i class="sw ha"></i>HA only (will be added)</span>
          <span class="leg"><i class="sw diff"></i>Nimbus only (will be removed)</span>
        </div>` : '';

    const rowsHtml = DAYS_MON_TO_SUN.map((dNum) => {
      const key = String(dNum);
      const nSlots = nimbusValid ? nimbusWeek[key] : null;
      const hSlots = haWeek ? haWeek[key] : null;

      let hasDiff = false;
      let exactMatch = false;
      if (nSlots && hSlots) {
        exactMatch = true;
        for (let i = 0; i < 48; i++) {
          if (nSlots[i] !== hSlots[i]) { hasDiff = true; exactMatch = false; }
        }
      }

      const nRanges = typeof nimbusText[key] === 'string' && nimbusText[key].trim()
        ? nimbusText[key].trim()
        : (nSlots ? (slotsToRanges(nSlots) || 'none') : 'not read');
      const hRanges = hSlots ? (slotsToRanges(hSlots) || 'none') : 'none';
      const tip = `${DAY_FULL[dNum]} — Nimbus: ${nRanges} | HA: ${hRanges}`;

      const trackContent = !nimbusValid
        ? `<div class="unread">not read</div>`
        : this._buildSegments(nSlots, hSlots, exactMatch).map((s) => {
            const left = ((s.start / 48) * 100).toFixed(4);
            const width = (((s.end - s.start) / 48) * 100).toFixed(4);
            return `<div class="seg ${s.kind}" style="left:${left}%;width:${width}%;"></div>`;
          }).join('');

      const nowLine = this._config.show_now_line && dNum === today
        ? `<div class="now" style="left:${nowPct.toFixed(3)}%;"></div>` : '';

      const detail = this._selectedDay === dNum
        ? `<div class="detail"><strong>${escapeHtml(DAY_FULL[dNum])}:</strong> Nimbus: ${escapeHtml(nRanges)} · HA: ${escapeHtml(hRanges)}</div>` : '';

      return `
        <div class="row-wrap">
          <div class="row" data-day="${dNum}" title="${escapeAttr(tip)}">
            <div class="day-col">
              <span class="day-lbl">${escapeHtml(DAY_SHORT[dNum])}</span>
              ${hasDiff ? `<span class="diff-lbl">differs</span>` : ''}
            </div>
            <div class="bar-col">
              <div class="grid-bg" aria-hidden="true">
                <i style="left:25%;"></i><i style="left:50%;"></i><i style="left:75%;"></i>
              </div>
              <div class="track">${trackContent}</div>
              ${nowLine}
            </div>
          </div>
          ${detail}
        </div>`;
    }).join('');

    const confirmHtml = this._confirmSend
      ? `<div class="confirm" role="dialog">
          <div class="confirm-title">Confirm sending to the heat pump</div>
          <div class="confirm-body">This writes to the heat pump (${escapeHtml(prog.name)}). Continue?</div>
          <div class="confirm-btns">
            <button type="button" class="btn" data-act="cancel-send">Cancel</button>
            <button type="button" class="btn primary" data-act="confirm-send">Send</button>
          </div>
        </div>` : '';

    const fbHtml = this._feedback
      ? `<div class="fb ${this._feedback.type}">${escapeHtml(this._feedback.text)}</div>` : '';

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
          <h2 class="title">${escapeHtml(this._config.title)}</h2>
          ${tsText ? `<span class="ts">${escapeHtml(tsText)}</span>` : ''}
        </div>
        ${tabsHtml}
        <div class="status ${tone}" role="status">
          <span class="dot" aria-hidden="true"></span>
          <span>${escapeHtml(statusText)}</span>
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
            <ha-icon icon="mdi:calendar-edit"></ha-icon><span>Edit schedule</span>
          </button>
          <button type="button" class="btn" data-act="compare" ${canCompare ? '' : 'disabled'}>
            <ha-icon icon="mdi:compare-horizontal"></ha-icon><span>Compare</span>
          </button>
          <button type="button" class="btn primary" data-act="send" ${canSend ? '' : 'disabled'}>
            <ha-icon icon="mdi:send"></ha-icon><span>Send to heat pump</span>
          </button>
        </div>
      </ha-card>
    `;
    this._bind();
  }

  _bind() {
    const r = this.shadowRoot;
    if (!r) return;
    r.querySelectorAll('.tab').forEach((b) => b.addEventListener('click', () => {
      const idx = Number(b.getAttribute('data-prog'));
      if (Number.isInteger(idx) && idx !== this._activeProgramIdx) {
        this._activeProgramIdx = idx;
        this._selectedDay = null;
        this._confirmSend = false;
        this._feedback = null;
        this._render();
        this._loadSchedules(true);
      }
    }));
    r.querySelectorAll('.row').forEach((row) => row.addEventListener('click', () => {
      const d = Number(row.getAttribute('data-day'));
      if (d >= 0 && d <= 6) {
        this._selectedDay = this._selectedDay === d ? null : d;
        this._render();
      }
    }));
    const prog = this._currentProgram();
    r.querySelector('[data-act="edit"]')?.addEventListener('click', () => {
      if (!prog || !prog.schedule_entity) return;
      // Open the entity's settings dialog: for a schedule helper it holds the weekly editor
      this.dispatchEvent(new CustomEvent('hass-more-info', {
        bubbles: true,
        composed: true,
        detail: { entityId: prog.schedule_entity, view: 'settings' },
      }));
    });
    r.querySelector('[data-act="compare"]')?.addEventListener('click', () => prog && this._runScript(prog.compare_script, 'compare'));
    r.querySelector('[data-act="send"]')?.addEventListener('click', (ev) => {
      if (ev.currentTarget.disabled) return;
      this._confirmSend = true;
      this._feedback = null;
      this._render();
    });
    r.querySelector('[data-act="cancel-send"]')?.addEventListener('click', () => {
      this._confirmSend = false;
      this._render();
    });
    r.querySelector('[data-act="confirm-send"]')?.addEventListener('click', () => {
      if (prog && prog.send_script) this._runScript(prog.send_script, 'send');
    });
  }
}

if (!customElements.get('nimbus-schedule-card')) {
  customElements.define('nimbus-schedule-card', NimbusScheduleCard);
}
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === 'nimbus-schedule-card')) {
  window.customCards.push({
    type: 'nimbus-schedule-card',
    name: 'Nimbus Schedule Card',
    description: 'Compares the heat pump weekly schedule with a Home Assistant schedule helper',
  });
}
