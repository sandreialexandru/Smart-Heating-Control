// The schedule of a room and its editor: bars, handles, profiles, copying.

import { modelMinute, roomModel } from "../chart/data.js";
import { PRESET_COLORS } from "../core/constants.js";
import { esc, hhmm, num, toMinutes } from "../core/format.js";
import { WEEKDAY_KEYS, guessDays, uncoveredDays } from "./profiles.js";

/**
 * The part of a piece of the bar [start, end) (minutes) that the bands in ``cuts`` leave
 * free, as the CSS variables --cl / --cr (percent of the piece): its colour is drawn only
 * between them. Nothing when no band falls on it.
 */
export const cutStyle = (start, end, cuts) => {
  let [l, r] = [start, end];
  for (const [s, e] of cuts) {
    if (e <= start || s >= end) continue;
    if (s <= l) l = Math.max(l, e);
    if (e >= r) r = Math.min(r, s);
  }
  if (l === start && r === end) return "";
  const pc = (m) => Math.round(((m - start) / (end - start)) * 10000) / 100;
  return r <= l ? ";--cl:0%;--cr:0%" : `;--cl:${pc(l)}%;--cr:${pc(r)}%`;
};

export const ScheduleMixin = (Base) =>
  class extends Base {
    /** Help text of the schedule and whether it decides the room right now. */
    _scheduleIntro(a, stateObj) {
      const scheduleRules = ["schedule", "optimal_start", "optimal_stop"];
      const now = scheduleRules.includes(stateObj.state)
        ? `<p class="hint ok">${this._t("schedule_active")}</p>`
        : `<p class="hint warn">${this._t("schedule_not_active").replace("{rule}", esc(this._label(stateObj)))}</p>`;
      return `<p class="hint">${this._t("schedule_help")}</p>${now}`;
    }

    /** Schedule of the room: day bars, and the editor while editing. */
    _scheduleHtml(a, stateObj) {
      if (!a.schedule_editable) {
        return this._fold(`sched-${a.room_id}`, this._t("schedule"), `<p class="hint">${this._t("not_editable")}</p>`);
      }
      const intro = this._scheduleIntro(a, stateObj);
      const meta = a.profile_days || {};
      if (this._editing !== a.room_id) {
        const gap = this._gapText(uncoveredDays(meta));
        const pending = this._pendingProfile && this._pendingProfile.room === a.room_id ? this._pendingProfile : null;
        const notice = pending
          ? `<div class="confirmbox"><span>${esc(this._t("gap_confirm").replace("{days}", this._gapText(uncoveredDays(pending.days))))}</span>
              ${this._btn(this._t("confirm"), `data-action="profile-confirm" data-room="${esc(a.room_id)}"`, { kind: "soft-warn" })}
              ${this._btn(this._t("cancel"), `data-action="profile-cancel"`, {})}</div>`
          : gap
            ? `<p class="hint warn">${esc(this._t("gap_warning").replace("{days}", gap))}</p>`
            : "";
        const profiles = Object.entries(a.schedule || {})
          .map(([name, slots]) => {
            const rows = this._intervals(slots)
              .map(
                (it) => `<li><span class="dot" style="--c:${PRESET_COLORS[it.preset]}"></span>
                  <span class="range">${esc(it.from)} – ${esc(it.to)}${
                  it.nextDay ? ` <small>${this._t("next_day")}</small>` : ""
                }</span><span class="pname">${esc(this._presetName(a, it.preset))}</span></li>`
              )
              .join("");
            const on = !!(meta[name] && meta[name].enabled);
            return `<div class="profile ${a.profile === name ? "today" : ""} ${on ? "" : "off"}">
                <div class="phead"><b>${esc(name)}</b>${
              a.profile === name ? `<span class="pill">${this._t("today")}</span>` : ""
            }<span class="muted">${esc(this._profileDays(meta[name]))}</span>${this._profileSwitch(a.room_id, name, on, "profile-toggle")}</div>
                <div class="sbar ro pick" data-action="sched-pick" data-room="${esc(a.room_id)}" data-profile="${esc(name)}" role="button"
                  tabindex="0" aria-label="${esc(`${this._t("edit")}: ${name}`)}">${this._barInner(a, name, slots, false)}</div>
                <ul class="intervals">${rows}</ul></div>`;
          })
          .join("");
        const targets = this._copyTargets(a);
        return this._fold(
          `sched-${a.room_id}`,
          this._t("schedule"),
          `${intro}${notice}<p class="hint">${this._t("sched_tap")}</p><div class="profiles">${profiles}</div>
           <div class="row wrap">${this._btn(this._t("edit"), `data-action="edit" data-room="${esc(a.room_id)}"`, {
             icon: "pencil",
             kind: "primary",
           })}${
             targets.length && this._copyFrom !== a.room_id
               ? this._btn(this._t("copy_rooms"), `data-action="copy-open" data-room="${esc(a.room_id)}"`, { icon: "content-copy" })
               : ""
           }</div>${this._copyBox(a, targets)}`
        );
      }
      const presets = a.presets || Object.keys(PRESET_COLORS);
      const option = (preset, current) =>
        `<option value="${esc(preset)}" ${preset === current ? "selected" : ""}>${esc(
          this._presetName(a, preset)
        )}</option>`;
      const names = Object.keys(this._draft || {});
      // One profile is open: the one picked, else today's, else the first.
      if (!names.includes(this._schedSel)) this._schedSel = names.includes(a.profile) ? a.profile : names[0];
      const blocks = Object.entries(this._draft || {})
        .map(([name, slots]) => {
          if (name !== this._schedSel) {
            const dm = (this._draftDays || {})[name] || { days: guessDays(name), enabled: false };
            return `<div class="profile edit closed ${dm.enabled ? "" : "off"}">
                <div class="phead"><b>${esc(name)}</b><span class="muted">${esc(this._profileDays(dm))}</span></div>
                <div class="sbar pick" data-action="sched-pick" data-room="${esc(a.room_id)}" data-profile="${esc(name)}" role="button"
                  tabindex="0" aria-label="${esc(`${this._t("edit")}: ${name}`)}">${this._barInner(a, name, slots, false)}</div>
              </div>`;
          }
          const intervals = this._intervals(slots);
          const sorted = [...slots]
            .map((slot, i) => ({ slot, i }))
            .sort((x, y) => toMinutes(x.slot.time) - toMinutes(y.slot.time));
          const rows = sorted
            .map(({ slot, i }, pos) => {
              const it = intervals[pos];
              return `<div class="slot-row">
                <span class="dot" style="--c:${PRESET_COLORS[slot.preset]}"></span>
                <input type="time" step="300" data-profile="${esc(name)}" data-index="${i}" data-field="time" value="${esc(slot.time)}"
                  aria-label="${this._t("starts")}">
                <span class="until">→ ${esc(it.to)}${it.nextDay ? ` <small>${this._t("next_day")}</small>` : ""}</span>
                <select data-profile="${esc(name)}" data-index="${i}" data-field="preset">${presets
                  .map((p) => option(p, slot.preset))
                  .join("")}</select>
                <button class="btn icon-only" data-action="del-slot" data-profile="${esc(name)}" data-index="${i}"
                  aria-label="${this._t("remove")}" title="${this._t("remove")}">${this._icon("delete-outline")}<span class="x">✕</span></button>
              </div>`;
            })
            .join("");
          const dm = (this._draftDays || {})[name] || { days: guessDays(name), enabled: false };
          const kind = Array.isArray(dm.days) ? "days" : dm.days;
          const daysSelect = `<label class="selectfield"><span>${this._t("days_label")}</span><select data-days="${esc(name)}">${[
            "all",
            "workday",
            "weekend",
            "days",
          ]
            .map((k) => `<option value="${k}" ${k === kind ? "selected" : ""}>${esc(this._t(`days_opt_${k}`))}</option>`)
            .join("")}</select></label>`;
          const dayChecks = Array.isArray(dm.days)
            ? `<div class="daychecks">${WEEKDAY_KEYS.map(
                (d, i) => `<label><input type="checkbox" data-dayof="${esc(name)}" data-day="${d}" ${
                  dm.days.includes(d) ? "checked" : ""
                }>${esc(this._weekdayName(i, "short"))}</label>`
              ).join("")}</div>`
            : "";
          return `<div class="profile edit ${dm.enabled ? "" : "off"}">
              <div class="phead"><b>${esc(name)}</b>${this._profileSwitch(a.room_id, name, !!dm.enabled, "draft-toggle")}
                ${this._copySelect(name)}
                ${this._btn(this._t("remove_profile"), `data-action="del-profile" data-profile="${esc(name)}"`, {
                  icon: "delete-outline",
                  kind: "danger",
                })}</div>
              <div class="row wrap">${daysSelect}${dayChecks}</div>
              <div class="sbar" data-bar="${esc(name)}">${this._barInner(a, name, slots, true)}</div>
              <div class="bar-ticks"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>24:00</span></div>
              ${this._segPopHtml(a, name, slots)}
              <div class="slot-head"><span></span><span>${this._t("starts")}</span><span>${this._t("ends")}</span><span>${this._t(
                "level"
              )}</span><span></span></div>
              ${rows}
              ${this._btn(this._t("add_slot"), `data-action="add-slot" data-profile="${esc(name)}"`, { icon: "plus" })}
            </div>`;
        })
        .join("");
      return `<div class="editor">
          <div class="ehead"><b>${this._t("schedule")}</b></div>
          ${intro}
          <p class="hint">${this._t("seg_hint")} ${this._t("drag_hint")}</p>
          ${(() => {
            const gap = this._gapText(uncoveredDays(this._draftDays));
            return gap ? `<p class="hint warn">${esc(this._t("gap_warning").replace("{days}", gap))}</p>` : "";
          })()}
          ${blocks}
          <div class="row wrap bottom">
            <label class="textfield"><span>${this._t("profile_name")}</span>
              <input type="text" class="newprofile" placeholder="home_office"></label>
            ${this._btn(this._t("add_profile"), `data-action="add-profile"`, { icon: "plus" })}
          </div>
          ${this._error[`sched-${a.room_id}`] ? `<p class="error">${esc(this._error[`sched-${a.room_id}`])}</p>` : ""}
          <div class="row wrap end">
            ${this._btn(this._t("cancel"), `data-action="cancel"`, {})}
            ${this._btn(this._t("save"), `data-action="save" data-room="${esc(a.room_id)}"`, {
              icon: "content-save",
              kind: "primary",
            })}
          </div>
        </div>`;
    }

    /** The other rooms of the house whose schedule can be written (not those on a Schedule helper). */
    _copyTargets(a) {
      return this._discover()
        .rooms.map((id) => this._hass.states[id]?.attributes)
        .filter((x) => x && x.entry_id === a.entry_id && x.room_id !== a.room_id && x.schedule_editable)
        .sort((x, y) => String(x.room_name).localeCompare(String(y.room_name)));
    }

    /**
     * Copying the saved schedule of a room (its profiles and their days) over
     * the schedules of other rooms: the rooms to choose, then Copy; what was
     * copied, or the error, stays shown.
     */
    _copyBox(a, targets) {
      const done = this._copyDone?.room === a.room_id ? this._copyDone : null;
      const result = done
        ? `<p class="hint ok">${esc(this._t("copy_done").replace("{rooms}", done.names.join(", ")))}</p>`
        : "";
      if (this._copyFrom !== a.room_id) return result;
      const chosen = this._copyTo || new Set();
      const boxes = targets
        .map(
          (t) => `<label class="copyroom"><input type="checkbox" data-copyto="${esc(t.room_id)}" ${chosen.has(t.room_id) ? "checked" : ""}>${esc(
            t.room_name
          )}</label>`
        )
        .join("");
      return `${result}<div class="copybox"><b>${esc(this._t("copy_to_rooms"))}</b><div class="daychecks">${boxes}</div>
          <p class="hint">${esc(this._t("copy_hint"))}</p>
          ${this._error[`sched-${a.room_id}`] ? `<p class="error">${esc(this._error[`sched-${a.room_id}`])}</p>` : ""}
          <div class="row wrap end">${this._btn(this._t("cancel"), `data-action="copy-cancel"`, {})}${this._btn(
            this._t("copy_run"),
            `data-action="copy-run" data-room="${esc(a.room_id)}" ${chosen.size ? "" : "disabled"}`,
            { icon: "content-copy", kind: "primary" }
          )}</div></div>`;
    }

    /** Copy the schedule of a room to the rooms chosen, one by one; the names of those that took it. */
    async _copySchedule(room) {
      const from = this._rooms().find((s) => s.attributes.room_id === room)?.attributes;
      if (!from) return;
      delete this._error[`sched-${room}`];
      const targets = this._copyTargets(from).filter((t) => this._copyTo?.has(t.room_id));
      const names = [];
      for (const t of targets) {
        const ok = await this._call(
          "advanced_climate",
          "set_schedule",
          { room: t.room_id, profiles: from.schedule, profile_days: from.profile_days || {} },
          `sched-${room}`
        );
        if (ok) names.push(t.room_name);
      }
      this._copyDone = names.length ? { room, names } : null;
      if (names.length === targets.length) {
        this._copyFrom = null;
        this._copyTo = null;
      } else {
        // The rooms that did not take it stay chosen (the error says why).
        for (const t of targets) if (names.includes(t.room_name)) this._copyTo.delete(t.room_id);
      }
    }

    /**
     * Day bar of a profile: each part with its level (and its temperature when there
     * is room), and about when the optimal start begins before a warmer level. In
     * the editor a part can be tapped (its level, a change there) and every start
     * time has a handle that can be dragged.
     */
    _barInner(a, name, slots, editable) {
      if (!slots || !slots.length) return "";
      // The parts in order, each with the slot it comes from (before the first
      // change of the day the last one goes on).
      const sorted = slots.map((slot, i) => ({ i, m: toMinutes(slot.time), preset: slot.preset })).sort((x, y) => x.m - y.m);
      const last = sorted[sorted.length - 1];
      const parts = [];
      if (sorted[0].m > 0) parts.push({ start: 0, end: sorted[0].m, slot: last });
      sorted.forEach((slot, k) => parts.push({ start: slot.m, end: k + 1 < sorted.length ? sorted[k + 1].m : 1440, slot }));
      // The bands of the optimal start / stop first: a part leaves out what a band covers,
      // so the band is not drawn over the colour of the part (the bar shows through both).
      const cuts = [];
      const marks = this._preheatMarks(a, sorted, editable, undefined, cuts);
      const segs = parts
        .filter((p) => p.end > p.start)
        .map((p) => {
          const preset = p.slot.preset;
          const w = ((p.end - p.start) / 1440) * 100;
          const temp = num(a.levels?.[preset]);
          const pname = this._presetName(a, preset);
          const label = w >= 20 && temp !== null ? `${pname} ${temp}°` : w >= 12 ? pname : "";
          const tap = editable ? ` data-action="seg" data-profile="${esc(name)}" data-index="${p.slot.i}"` : "";
          return `<div class="sseg" style="left:${(p.start / 1440) * 100}%;width:${w}%;--c:${
            PRESET_COLORS[preset] || "var(--ac-accent)"
          }${cutStyle(p.start, p.end, cuts)}"${tap} title="${esc(pname)} ${hhmm(p.start)}–${hhmm(p.end % 1440)}"><span>${esc(label)}</span></div>`;
        })
        .join("");
      if (!editable) return segs + marks;
      const handles = slots
        .map((slot, i) => {
          const m = toMinutes(slot.time);
          const dragging = this._drag && this._drag.profile === name && this._drag.index === i;
          return `<div class="handle ${dragging ? "dragging" : ""}" style="left:${(m / 1440) * 100}%" tabindex="0" role="slider"
              aria-label="${esc(this._t("starts"))} ${esc(this._presetName(a, slot.preset))}" aria-valuemin="0" aria-valuemax="1439"
              aria-valuenow="${m}" aria-valuetext="${esc(slot.time)}" data-handle="1" data-profile="${esc(name)}" data-index="${i}">
              <span class="htime">${esc(slot.time)}</span></div>`;
        })
        .join("");
      return segs + marks + handles;
    }

    /**
     * About when the optimal start begins before each change to a warmer level,
     * and the optimal stop before each change to a cooler one: the learned model
     * of the room, from one level to the next, at the outdoor temperature of now
     * (an estimate: the day of the change may be colder or warmer), at most the
     * longest optimal start / stop of the room. The start heats from cold
     * radiators up to the warmer level; the stop lets the room cool without heat
     * while it stays in the comfort of the level it leaves (its tolerance).
     * Nothing when they are off or the room has not learned yet. ``key`` places a
     * time of day on the bar (the today bar starts at the day start of the house).
     */
    _preheatMarks(a, sorted, labelled, key = (m) => m, cuts = null) {
      const startMax = num(a.optimal_start_max);
      const stopMax = num(a.optimal_stop_max);
      const heat = this._state(a.entities?.heating_rate);
      const model = roomModel(heat?.attributes?.learned ? heat.attributes.model : null);
      if ((startMax === null && stopMax === null) || !model || sorted.length < 2) return "";
      const F = String(a.temperature_unit || "°C").endsWith("F");
      const toC = (v) => (v === null ? null : F ? (v - 32) / 1.8 : v);
      const latest = toC(num(this._state(a.house_entities?.outdoor_average)?.attributes?.latest));
      const out = model.constant ? null : latest ?? model.mean;
      const tolerance = num(this._state(a.entities?.cooling_rate)?.attributes?.optimal_stop_tolerance);
      const tol = tolerance === null ? null : F ? tolerance / 1.8 : tolerance;
      return sorted
        .map((slot, k) => {
          const before = sorted[(k - 1 + sorted.length) % sorted.length];
          const from = toC(num(a.levels?.[before.preset]));
          const to = toC(num(a.levels?.[slot.preset]));
          if (from === null || to === null || to === from) return "";
          let [t, q, minutes] = [from, 0, 0];
          // The walls as warm as the level it leaves.
          let wall = model.wall === null ? null : from;
          const stop = to < from;
          if (stop) {
            // Without heat, as long as the room stays in the comfort of the level it leaves.
            if (stopMax === null || tol === null || tol <= 0) return "";
            while (minutes < stopMax) {
              [t, q, wall] = modelMinute(model, t, q, 0, out, 0, wall);
              if (t < from - tol) break;
              minutes++;
            }
          } else {
            if (startMax === null) return "";
            while (t < to && minutes < startMax) {
              [t, q, wall] = modelMinute(model, t, q, 1, out, 0, wall);
              minutes++;
            }
          }
          if (minutes < 1) return "";
          const at = (((slot.m - minutes) % 1440) + 1440) % 1440;
          const tip = esc(this._t(stop ? "prestop_mark" : "preheat_mark").replace("{time}", hhmm(at)));
          // The colour goes over from the level it leaves to the one it goes to (the
          // room warms or cools on the way), white stripes over it mark the estimate;
          // in two pieces across the start of the bar, the colour going on from one to the other.
          const c1 = PRESET_COLORS[before.preset] || "var(--ac-hot)";
          const c2 = PRESET_COLORS[slot.preset] || "var(--ac-hot)";
          const mix = (f) => `color-mix(in srgb, color-mix(in srgb, ${c2} ${Math.round(f * 100)}%, ${c1}) var(--a), transparent)`;
          const band = (s, e, f0, f1, label) =>
            (cuts && cuts.push([s, e]), "") +
            `<div class="pmark ${stop ? "stop" : ""}" style="left:${(s / 1440) * 100}%;width:${((e - s) / 1440) * 100}%;--g1:${mix(
              f0
            )};--g2:${mix(f1)}" title="${tip}">${label && labelled ? `<span>~${hhmm(at)}</span>` : ""}</div>`;
          const s = key(at);
          const e = key(slot.m) || 1440;
          if (s <= e) return band(s, e, 0, 1, true);
          const f = (1440 - s) / minutes;
          return band(s, 1440, 0, f, true) + band(0, e, f, 1, false);
        })
        .join("");
    }

    /** What a tapped part of the bar offers: its level, a change where it was tapped, removing its change. */
    _segPopHtml(a, name, slots) {
      const pop = this._segPop;
      if (!pop || pop.profile !== name || !slots[pop.index]) return "";
      const slot = slots[pop.index];
      const it = this._intervals(slots).find((x) => x.from === slot.time);
      const presets = a.presets || Object.keys(PRESET_COLORS);
      const chips = presets
        .map((p) => {
          const temp = num(a.levels?.[p]);
          return `<button class="lvchip ${p === slot.preset ? "on" : ""}" data-action="seg-level" data-profile="${esc(name)}"
              data-index="${pop.index}" data-preset="${esc(p)}" aria-pressed="${p === slot.preset}">
              <span class="dot" style="--c:${PRESET_COLORS[p] || "var(--ac-accent)"}"></span>${esc(this._presetName(a, p))}${
            temp !== null ? ` <small>${temp}°</small>` : ""
          }</button>`;
        })
        .join("");
      const taken = slots.some((x) => toMinutes(x.time) === pop.minute);
      const split = taken
        ? ""
        : this._btn(this._t("seg_new").replace("{time}", hhmm(pop.minute)), `data-action="seg-split" data-profile="${esc(name)}" data-index="${pop.index}"`, {
            icon: "plus",
          });
      const remove =
        slots.length > 1
          ? this._btn(this._t("seg_remove").replace("{time}", slot.time), `data-action="seg-del" data-profile="${esc(name)}" data-index="${pop.index}"`, {
              icon: "delete-outline",
              kind: "danger",
            })
          : "";
      return `<div class="segpop">
          <div class="segpop-head">${esc(this._t("seg_title").replace("{from}", slot.time).replace("{to}", it ? it.to : ""))}</div>
          <div class="lvchips">${chips}</div>
          <div class="row wrap">${split}${remove}</div>
        </div>`;
    }

    /** "Copy over…" select of the schedule editor. */
    _copySelect(name) {
      const existing = Object.keys(this._draft || {});
      const targets = [...existing, ...["workday", "weekend", ...WEEKDAY_KEYS].filter((p) => !existing.includes(p))]
        .filter((p) => p !== name);
      const label = (p) => {
        const day = WEEKDAY_KEYS.indexOf(p);
        const suffix = day >= 0 ? ` (${this._weekdayName(day)})` : "";
        return `${p}${suffix}${existing.includes(p) ? "" : ` – ${this._t("new_profile")}`}`;
      };
      return `<select class="copysel" data-copy="${esc(name)}" aria-label="${esc(this._t("copy_to"))}">
          <option value="">${esc(this._t("copy_to"))}</option>
          ${targets.map((p) => `<option value="${esc(p)}">${esc(label(p))}</option>`).join("")}
        </select>`;
    }

    /** Limits of a handle: it stays between its neighbours (5 minutes apart). */
    _handleLimits(slots, index) {
      const order = slots
        .map((slot, i) => ({ i, m: toMinutes(slot.time) }))
        .sort((x, y) => x.m - y.m);
      const pos = order.findIndex((o) => o.i === index);
      const min = pos > 0 ? order[pos - 1].m + 5 : 0;
      const max = pos + 1 < order.length ? order[pos + 1].m - 5 : 1435;
      return [min, max];
    }

    /** Move a slot start of the draft; False when nothing changed. */
    _moveHandle(profile, index, minutes) {
      const slots = this._draft?.[profile];
      if (!slots || !slots[index]) return false;
      const [min, max] = this._handleLimits(slots, index);
      const value = Math.min(max, Math.max(min, minutes));
      if (hhmm(value) === slots[index].time) return false;
      slots[index].time = hhmm(value);
      return true;
    }
  };
