// A room, open: header, dial, reason, today, its sections.

import { PRESET_COLORS, TEMP_COLOR } from "../core/constants.js";
import { esc, hhmm, num, toMinutes } from "../core/format.js";
import { cutStyle } from "../schedule/editor.js";

export const RoomMixin = (Base) =>
  class extends Base {
    /** Lines next to the arc: the reason, the time to target, the TRV boost, the device reading. */
    _chipsHtml(a, e, stateObj, eta) {
      // Now: why the room is at this level, and the time to the target.
      const sub = eta && eta === this._t("eta_learning") ? this._heatDefault(e) : "";
      // An optimal start that is late: said beside the time to the target.
      const late = a.preheat?.state === "late" ? this._t("pre_late_now") : "";
      const etaText = [eta, late].filter(Boolean).join(" · ");
      const etaLine = etaText
        ? `<span class="csub" title="${esc(this._t(a.stop_forecast ? "stop_help" : "eta_help"))}">${esc(etaText)}${
            sub ? ` · ${esc(sub)}` : ""
          }</span>`
        : "";
      // Another device heats the room: Now says so, the chip right under it says which
      // and what it does (its mode, its target; a tap opens it). Elsewhere the reason
      // keeps the name (no chip there).
      const other = a.reason_key === "other_heat" ? this._state(a.reason_params?.entity) : null;
      const chips = [
        `<span class="chip line"><span class="clabel">${esc(this._t("now_tag"))}</span><span class="cval">${esc(
          other ? this._t("r_other_heat_now") : this._reasonText(a)
        )}</span>${etaLine}${this._preheatLine(a)}</span>`,
      ];
      if (other) {
        const target = num(other.attributes.temperature);
        const parts = [other.attributes.friendly_name || other.entity_id, this._label(other)];
        if (target !== null) parts.push(this._temp(target));
        chips.push(
          `<span class="chip soft heat link" ${this._more(other.entity_id)}>${this._icon(
            this._otherHeatIcon(other.entity_id)
          )}<span>${esc(parts.join(" · "))}</span></span>`
        );
      }
      // A second device: what heats now (instead, or helping) and why; or why it is not
      // used while it is wanted (turned off by hand, unavailable...). A tap opens it.
      const second = this._secondHtml(a);
      if (second) chips.push(second);
      // Next: the next change of level and when.
      if (a.next_change) {
        const level = a.next_preset ? num(a.levels?.[a.next_preset]) : null;
        chips.push(
          `<span class="chip line"><span class="clabel">${esc(this._t("next"))}</span><span class="cval"><span class="dot" style="--c:${
            PRESET_COLORS[a.next_preset] || TEMP_COLOR
          }"></span>${esc(
            this._t("next_at")
              .replace("{preset}", `${this._presetName(a, a.next_preset)}${level !== null ? ` ${this._temp(level)}` : ""}`)
              .replace("{time}", this._fmtTime(a.next_change))
          )}</span></span>`
        );
      }
      if (this._guestOn(a)) {
        chips.push(`<span class="chip guest">${this._icon("account-group-outline")}<span>${esc(this._t("guests_chip"))}</span></span>`);
      }
      if (a.trv_boost) {
        chips.push(
          `<span class="chip soft ${a.trv_boost.active ? "on" : ""}">${this._icon("lightning-bolt-outline")}<span>${esc(
            this._t(a.trv_boost.active ? "trv_boost_chip" : "trv_boost_chip_off").replace("{temp}", this._temp(a.trv_boost.temperature))
          )}</span></span>`
        );
      }
      // What the device itself measures (a Generic Thermostat reads the room sensor).
      if (a.source !== "generic_thermostat") {
        const dev = (a.climate_entities || [])
          .map((id) => this._state(id))
          .find((s) => s && num(s.attributes.current_temperature) !== null);
        // Only when it reads otherwise than the room (at the precision shown): a TRV next
        // to the radiator, or a calibration that does not reach it.
        if (dev && this._temp(dev.attributes.current_temperature) !== this._temp(a.current_temperature)) {
          chips.push(
            `<span class="chip soft neutral link" ${this._more(dev.entity_id)}>${this._icon("thermostat")}<span>${esc(
              this._t("device_temp").replace("{temp}", this._temp(dev.attributes.current_temperature))
            )}</span></span>`
          );
        }
      }
      return chips.join("");
    }

    /** The second device of the room: a chip when it heats or helps, or why it does not. */
    _secondHtml(a) {
      const sd = a.second_device;
      if (!sd || (!sd.use && !sd.fallback)) return "";
      const first = (sd.using && sd.using[0]) || (sd.entities && sd.entities[0]);
      const text = this._secondText(sd, first, sd.use === "instead" ? sd.target : null);
      return `<span class="chip soft ${sd.use ? "heat" : "neutral"} link" ${this._more(first)}>${this._icon(
        sd.use === "help" ? "plus-circle-outline" : "swap-horizontal"
      )}<span>${esc(text)}</span></span>`;
    }

    /**
     * What the second device does, in words: "Heating with AC · cheap power · 22°",
     * "AC helps · far below the target", why it is not used, or that it stopped.
     * The same for the chip of the room and a line of the history.
     */
    _secondText(sd, entity, target = null) {
      const name = this._state(entity)?.attributes?.friendly_name || entity || "";
      if (sd.use) {
        const why = this._t(sd.why === "criterion" ? `second_why_${sd.criterion}` : `second_why_${sd.why}`);
        const parts = [this._t(sd.use === "help" ? "second_helps" : "second_with").replace("{name}", name)];
        if (why && !why.startsWith("second_why_")) parts.push(why);
        if (num(target) !== null) parts.push(this._temp(target));
        return parts.join(" · ");
      }
      if (sd.fallback) return this._t(`second_fb_${sd.fallback}`).replace("{name}", name);
      return this._t("second_stopped").replace("{name}", name);
    }

    /** A small icon of a folded room, a tile or the list of the panel while the second device heats or helps. */
    _secondStat(a, cls) {
      const sd = a.second_device;
      if (!sd?.use) return "";
      const first = (sd.using && sd.using[0]) || sd.entities?.[0];
      return `<span class="${cls} hot" title="${esc(this._secondText(sd, first))}">${this._icon(
        sd.use === "help" ? "plus-circle-outline" : "swap-horizontal"
      )}</span>`;
    }

    /** The choice of what heats a room with a second device used instead: Automatic, its own heating, the device. */
    _secondChoiceHtml(a, e) {
      const sd = a.second_device;
      const entity = e?.second_device;
      if (!sd || !sd.instead || !entity || !Array.isArray(sd.options)) return "";
      const first = sd.entities?.[0];
      const name = this._state(first)?.attributes?.friendly_name || this._t("second_label");
      // Short, so the three fit a phone; the name of the device in its title (and in the chip).
      const label = (opt) =>
        opt === "auto" ? this._t("second_auto") : opt === "primary" ? this._t("second_own") : this._t("second_short");
      const title = (opt) => (opt === "secondary" ? name : label(opt));
      let info = this._t("second_label");
      if (sd.switch_at) {
        const time = this._fmt(sd.switch_at, { hour: "2-digit", minute: "2-digit" });
        const next = sd.use === "instead" ? this._t("second_own") : name;
        info += ` · ${this._t("source_switch").replace("{name}", next).replace("{time}", time)}`;
      }
      const buttons = sd.options
        .map(
          (opt) => `<button class="seg ${sd.choice === opt ? "active" : ""}" data-action="mode" title="${esc(title(opt))}"
            aria-pressed="${sd.choice === opt}" data-entity="${esc(entity)}" data-option="${esc(opt)}">${esc(label(opt))}</button>`
        )
        .join("");
      return `<div class="scenarios sources">
          <span class="sclabel">${this._icon("swap-horizontal")}<span>${esc(info)}</span></span>
          <div class="segmented" style="--n:${sd.options.length}" role="group" aria-label="${esc(this._t("second_label"))}">${buttons}</div>
        </div>`;
    }

    /** Today's profile as a bar from 00 to 24, with the time now. */
    _todayHtml(a) {
      const slots = a.profile && a.schedule ? a.schedule[a.profile] : null;
      // The profile of the day and the next change, on one line above the bar.
      const label = (profile) => `<span class="tlabel"><span>${esc(this._t("today"))} · <b>${esc(profile)}</b></span>${
        a.next_change
          ? `<span>${esc(this._t("next"))} <b>${esc(this._fmtTime(a.next_change))}</b> → ${esc(this._presetName(a, a.next_preset))}</span>`
          : ""
      }</span>`;
      if (!slots || !slots.length) {
        // No profile today: the room keeps frost protection, said without a bar.
        return a.profile_days && a.schedule ? `<div class="today">${label(this._t("frost_level"))}</div>` : "";
      }
      // The schedule day starts at the day start of the house (Day starts at), as the integration counts it;
      // before its first time the last time of the profile goes on.
      const start = ((Math.round(num(a.day_boundary) ?? 0) % 1440) + 1440) % 1440;
      const key = (m) => (m - start + 1440) % 1440;
      const sorted = slots
        .map((sl) => ({ k: key(toMinutes(sl.time)), preset: sl.preset }))
        .sort((x, y) => x.k - y.k);
      const parts = [];
      if (sorted[0].k > 0) parts.push({ s: 0, e: sorted[0].k, preset: sorted[sorted.length - 1].preset });
      sorted.forEach((sl, i) => parts.push({ s: sl.k, e: i + 1 < sorted.length ? sorted[i + 1].k : 1440, preset: sl.preset }));
      const clock = (k) => hhmm((k + start) % 1440);
      // About when the optimal start and stop begin, as on the bars of the schedule; first, so
      // a part leaves out what a band covers.
      const cuts = [];
      const marks = this._preheatMarks(
        a,
        slots.map((sl) => ({ m: toMinutes(sl.time), preset: sl.preset })).sort((x, y) => x.m - y.m),
        false,
        key,
        cuts
      );
      const segs = parts
        .filter((sg) => sg.e > sg.s)
        .map(
          (sg) =>
            `<i style="left:${(sg.s / 1440) * 100}%;width:${((sg.e - sg.s) / 1440) * 100}%;--c:${
              PRESET_COLORS[sg.preset] || TEMP_COLOR
            }${cutStyle(sg.s, sg.e, cuts)}" title="${esc(`${this._presetName(a, sg.preset)} ${clock(sg.s)}–${clock(sg.e)}`)}"></i>`
        )
        .join("");
      const p = this._parts(Date.now());
      const now = (key(p.h * 60 + p.mi) / 1440) * 100;
      const tick = (k) => {
        const text = clock(k);
        return text.endsWith(":00") ? text.slice(0, 2) : text;
      };
      return `<div class="today">
          ${label(a.profile)}
          <div class="tbar">${segs}${marks}<b style="left:${now}%"></b></div>
          <div class="tticks">${[0, 360, 720, 1080, 1440].map((k) => `<span>${tick(k)}</span>`).join("")}</div>
        </div>`;
    }

    /** Buttons that open the room sections (independently), then the open sections in a fixed order. */
    _sectionsHtml(a, e, stateObj) {
      const parts = this._sectionParts(a, e, stateObj);
      return parts ? `${parts.buttons}${parts.bodies}` : "";
    }

    /**
     * The buttons of the room sections and the open sections, apart.
     * ``inlineChart``: the chart is drawn beside the room (the panel), so it has no button.
     */
    _sectionParts(a, e, stateObj, inlineChart = false) {
      const cfg = this._config;
      const id = a.room_id;
      const defs = [];
      if (cfg.show_quick_override) defs.push([`quick-${id}`, "btn_quick", "timer-edit-outline", () => this._quickHtml(a, e)]);
      if (cfg.show_schedule_editor) defs.push([`sched-${id}`, "schedule", "calendar-edit", () => this._scheduleHtml(a, stateObj)]);
      // The chart opens on its own button (its history is loaded only then).
      if (cfg.show_timeline && !inlineChart) defs.push([`chart-${id}`, "chart", "chart-line", () => this._timelineHtml(a)]);
      if (cfg.show_levels && Object.entries(e).some(([k, id]) => k.startsWith("level_") && this._state(id))) {
        defs.push([`levels-${id}`, "btn_levels", "tune-variant", () => this._levelsHtml(a, e)]);
      }
      if (cfg.show_details) defs.push([`details-${id}`, "details", "information-outline", () => this._detailsHtml(a, e)]);
      const lock = e.child_lock ? this._state(e.child_lock) : null;
      if (!defs.length && !lock && !a.override && !a.can_advance && !a.advance) return null;
      const open = (k) => !!this._open[k] || (k === `sched-${id}` && this._editing === id);
      const locked = lock?.state === "on";
      // While there is a manual change: back to automatic, first in the row.
      const back = a.override
        ? `<button class="sbtn back" data-action="clear" data-room="${esc(id)}" title="${esc(this._t("clear_override"))}">${this._icon(
            "autorenew"
          )}<span>${esc(this._t("auto_short"))}</span></button>`
        : "";
      // Next: moves the schedule on now; on (pressed again) while it is moved, goes back.
      const next = a.advance
        ? `<button class="sbtn on" data-action="advance" data-cancel="1" data-room="${esc(id)}" aria-pressed="true" title="${esc(
            this._t("advance_back_hint").replace("{time}", this._fmtTime(a.advance.until))
          )}">${this._icon("skip-next-outline")}<span>${esc(this._t("advance"))}</span></button>`
        : a.can_advance
          ? `<button class="sbtn" data-action="advance" data-room="${esc(id)}" aria-pressed="false" title="${esc(
              this._t("advance_hint")
                .replace("{preset}", this._presetName(a, a.next_preset))
                .replace("{time}", this._fmtTime(a.next_change))
            )}">${this._icon("skip-next-outline")}<span>${esc(this._t("advance"))}</span></button>`
          : "";
      const fold = ([k, label, icon]) => `<button class="sbtn ${open(k) ? "on" : ""}" data-action="fold" data-key="${esc(k)}"
            aria-expanded="${open(k)}">${this._icon(icon)}<span>${esc(this._t(label))}</span></button>`;
      const lockBtn = lock
        ? `<button class="sbtn lock ${locked ? "on" : ""}" data-action="toggle" data-entity="${esc(e.child_lock)}" role="switch"
            aria-checked="${locked}" title="${esc(this._t("child_lock"))}">${this._icon(
              locked ? "lock-outline" : "lock-open-variant-outline"
            )}<span>${esc(this._t("lock_short"))}</span></button>`
        : "";
      // What is used most, big: back to automatic, For a while and Schedule; the others smaller, under them.
      const isMain = ([k]) => k === `quick-${id}` || k === `sched-${id}`;
      const main = [back, ...defs.filter(isMain).map(fold)].filter(Boolean);
      const minor = [next, ...defs.filter((d) => !isMain(d)).map(fold), lockBtn].filter(Boolean);
      // The chart is not drawn here: it opens in a window (``_chartPopup``).
      const bodies = defs
        .filter(([k]) => open(k) && !k.startsWith("chart-"))
        .map(([, , , html]) => html())
        .join("");
      const buttons =
        (main.length ? `<div class="sbtns c${main.length}" style="--cols:${main.length}">${main.join("")}</div>` : "") +
        (minor.length ? `<div class="minor">${minor.join("")}</div>` : "");
      return { buttons, bodies };
    }

    /**
     * How the optimal start got to the level: early (a tick, until the time of the
     * level) or late (plain, while that level holds); "late" while it still heats is
     * said beside the time to the target.
     */
    _preheatLine(a) {
      const p = a.preheat;
      if (!p || !p.reached || !["early", "reached_late"].includes(p.state)) return "";
      const at = Date.parse(p.at);
      const reached = Date.parse(p.reached);
      if (!Number.isFinite(at) || !Number.isFinite(reached)) return "";
      const minutes = Math.max(1, Math.round(Math.abs(at - reached) / 60000));
      const early = p.state === "early";
      const text = this._t(early ? "pre_early" : "pre_late")
        .replace("{temp}", this._temp(p.target))
        .replace("{time}", this._fmtTime(p.reached))
        .replace("{m}", this._duration(minutes));
      return `<span class="csub preheat ${early ? "ok" : ""}">${early ? this._icon("check-circle-outline") : ""}<span>${esc(text)}</span></span>`;
    }

    /** The colour of the level of a room (its name, arc and marks). */
    _roomColor(a) {
      return PRESET_COLORS[a.preset] || "var(--secondary-text-color)";
    }

    /** Room block (or one compact tile / folded row); the sections are shown when it is open. */
    _roomHtml(stateObj) {
      const cfg = this._config;
      const a = stateObj.attributes;
      const e = a.entities || {};
      const key = a.room_id;
      const folded =
        this._open[`room-${key}`] === undefined ? cfg.collapsed || cfg.compact : !this._open[`room-${key}`];
      const color = this._roomColor(a);
      if (cfg.compact && folded) return this._compactRow(stateObj, color);
      if (folded) return this._foldedRow(stateObj, color);
      const { head, hero, overrideMsg } = this._roomTop(stateObj);
      // The buttons (and the sections they open) right under the arc, before the day bar and the chart.
      const parts = [
        head,
        hero,
        overrideMsg,
        this._secondChoiceHtml(a, e),
        this._noHeatHtml(a),
        this._alertsHtml(a),
        this._sectionsHtml(a, e, stateObj),
        this._todayHtml(a),
      ];
      return `<section class="block room open ${this._alertLevel(a)}" style="--c:${color}">${this._lightHtml(a)}${parts.join("")}</section>`;
    }

    /** The title row of an open room (name, reason, badges), its arc with the chips, and its manual change. */
    _roomTop(stateObj) {
      const a = stateObj.attributes;
      const e = a.entities || {};
      const key = a.room_id;
      const badges = [];
      let overrideMsg = "";
      // "Heating" (pulsing) while the heat source runs for the room; "Asks for heat" while it waits.
      if (a.heat_demand) badges.push(this._flame(!!a.heating, e.heat_demand));
      const alertIcon = this._alertIcon(a);
      if (alertIcon) badges.push(alertIcon);
      if (a.window_open)
        badges.push(`<span class="pill warn link" ${this._more(e.window_open)}>${this._icon("window-open-variant")}${this._t("window")}</span>`);
      const mold = (a.alerts || []).find((x) => x.code === "mold_risk");
      if (mold) {
        badges.push(
          `<span class="pill warn" title="${esc(this._alertText(mold))}">${this._icon("water-alert-outline")}${esc(
            this._t("humidity_risk")
          )}</span>`
        );
      }
      if (a.override) {
        const until = this._overrideUntil(a);
        const src = a.override.source_device;
        const origin =
          a.override.origin === "room" && src
            ? ` · ${this._t("origin_room").replace("{device}", this._hass?.states?.[src]?.attributes?.friendly_name || src)}`
            : a.override.origin
              ? ` · ${this._t(`origin_${a.override.origin}`)}`
              : "";
        // While a higher rule wins: not sent yet, or set again once it ends.
        // (The maximum temperature limits the manual value for good.)
        const blocked = !["manual_override", "maximum_temperature"].includes(stateObj.state);
        const back = !blocked
          ? ""
          : a.override.applied === false
            ? ` · ${this._t("applied_after").replace("{rule}", this._label(stateObj))}`
            : a.override.interrupted
              ? ` · ${this._t("back_after").replace("{rule}", this._label(stateObj))}`
              : "";
        overrideMsg = this._msg({
          kind: "plain override",
          icon: "hand-back-right-outline",
          lead: this._t("override"),
          text: `${until}${origin}${back}`,
          link: e.manual_override,
        });
      }

      const head = `
        <div class="room-head">
          <div class="rh-left">
            <button class="room-title" data-action="fold" data-key="room-${esc(key)}" aria-expanded="true">
              <span class="chev open"></span><span class="name">${esc(a.room_name)}</span>
            </button>
          </div>
          ${
            // Only the level: the rule is under Now (and a manual change has its own band).
            a.preset
              ? `<span class="pill rule link" ${this._more(e.decision)} title="${esc(this._label(stateObj))}"><span class="dot"></span>${esc(
                  this._presetName(a, a.preset)
                )}</span>`
              : ""
          }
          ${badges.length ? `<div class="decision">${badges.join("")}</div>` : ""}
        </div>`;
      // + / − beside the dial, when they apply (under it, in its own box).
      const dial = this._gauge(a, e, 168, true, stateObj);
      const nudge = this._nudgeHtml(a, stateObj);
      const nudgeError = this._error[`nudge-${a.room_id}`];
      const hero = `<div class="hero">${nudge ? `<div class="gwrap">${dial}${nudge}</div>` : dial}<div class="chips">${this._chipsHtml(
        a,
        e,
        stateObj,
        this._eta(a)
      )}</div></div>${nudgeError ? `<p class="error" role="alert">${esc(nudgeError)}</p>` : ""}`;

      return { head, hero, overrideMsg };
    }

    /** The level the room is at (its colour and name); a temperature without a level shows only the value. */
    _presetPill(a, withTarget = false) {
      const target = withTarget ? ` ${this._temp(a.target_temperature)}` : "";
      if (!a.preset) return withTarget ? `<span class="pill preset">${this._temp(a.target_temperature)}</span>` : "";
      return `<span class="pill preset"><span class="dot"></span>${esc(this._presetName(a, a.preset))}${target}</span>`;
    }

    /** Small icons of a folded room: heating, window open, another device heating, manual change. */
    _statusIcons(a) {
      const icons = [];
      if (a.heat_demand) icons.push(this._flame(!!a.heating, null, true));
      icons.push(this._alertIcon(a, true));
      if (a.window_open) icons.push(`<span class="cicon warn" title="${esc(this._t("window"))}">${this._icon("window-open-variant")}</span>`);
      icons.push(this._otherHeatStat(a, "cicon"));
      icons.push(this._secondStat(a, "cicon"));
      icons.push(this._moldIcon(a, "cicon"));
      if (a.override) icons.push(`<span class="cicon" title="${esc(`${this._t("override")} ${this._overrideUntil(a)}`)}">${this._icon("hand-back-right-outline")}</span>`);
      if (this._guestOn(a)) icons.push(`<span class="cicon teal" title="${esc(this._t("guests_banner"))}">${this._icon("account-group-outline")}</span>`);
      return icons.join("");
    }

    /** True while the guest mode of the room's house is on. */
    _guestOn(a) {
      return this._state(a.house_entities?.guest_mode)?.state === "on";
    }
  };
