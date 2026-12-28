// Details of a room: humidity, devices, what it learned.

import { PRESET_COLORS } from "../core/constants.js";
import { modelMinute, roomModel } from "../chart/data.js";
import { esc, num } from "../core/format.js";

// The icon of each role of an entity of a room.
const DEVICE_ICONS = {
  thermostat: "thermostat",
  switch: "power-socket-eu",
  temperature: "thermometer",
  humidity: "water-percent",
  window: "window-closed-variant",
  window_linked: "window-closed-variant",
  other_heat: "heat-wave",
  second_device: "swap-horizontal",
  occupancy: "motion-sensor",
  user: "account",
  calibration: "tune-vertical",
};

export const DetailsMixin = (Base) =>
  class extends Base {
    /** Details: temperatures, heating rate and time, device preset, adjustments, levels. */
    _detailsHtml(a, e) {
      const runtime = this._state(e.heating_runtime);
      // Only when there are some: "none" says nothing.
      const offsets = (a.offsets || []).map(([label, delta]) => `${this._offsetName(label)} ${delta > 0 ? "+" : ""}${delta}°`).join(", ");
      const active = a.device_level !== undefined ? a.device_level : a.device_preset;
      const fromDevice = a.custom_levels ? a.device_levels || [] : [];
      const levelTemps = Object.entries(a.levels || {})
        .filter(([, t]) => t !== null && t !== undefined)
        .map(
          ([p, t]) =>
            `<span class="lv ${p === active ? "active" : ""}"><span class="dot" style="--c:${PRESET_COLORS[p]}"></span>${esc(
              this._presetName(a, p)
            )} ${t}°${fromDevice.includes(p) ? ` <small>${this._t("from_device")}</small>` : ""}${
              p === active ? ` <small>${this._t("active")}</small>` : ""
            }</span>`
        )
        .join("");
      const rawPreset = a.device_preset;
      const devicePreset =
        a.climate_entities && a.climate_entities.length
          ? !rawPreset || rawPreset === "none"
            ? this._t("no_preset")
            : rawPreset
          : null;
      const dl = (k, v) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`;
      // A group: a title with its icon (and an action), then its rows.
      const group = (title, icon, body, action = "") =>
        body.trim()
          ? `<section class="dgroup"><div class="dgroup-head">${this._icon(icon)}<span>${esc(title)}</span>${action}</div>${body}</section>`
          : "";
      const estimate = a.next_estimate
        ? `<div class="wide stacked link" ${this._more(e.decision)}><dt>${esc(this._t("est_label"))}</dt><dd>${esc(
            this._estimate(a)
          )}${
            a.next_estimate.kind === "optimal_start" && !a.next_estimate.learned && this._heatDefault(e)
              ? `<small class="sub">${esc(this._heatDefault(e))}</small>`
              : ""
          }</dd></div>`
        : "";
      const runtimeHtml = runtime ? `<div>${this._runtimeButton(e.heating_runtime, "dt")}</div>` : "";
      // The heating time of the second device, in the same period, apart from the room's own.
      const secondRuntime = this._state(e.second_heating_runtime)
        ? `<div>${this._runtimeButton(e.second_heating_runtime, "dt", "second_label")}</div>`
        : "";
      const temps = `<dl class="details">
          ${dl(this._t("room_temp"), esc(this._temp(a.current_temperature)))}
          ${dl(
            this._t("target"),
            `${esc(this._temp(a.target_temperature))}${num(a.held_at) !== null ? `<small class="sub">${esc(this._heldAt(a))}</small>` : ""}`
          )}
          ${devicePreset !== null ? dl(this._t("device_preset"), esc(devicePreset)) : ""}
          ${
            a.trv_boost
              ? dl(
                  this._t("trv_boost"),
                  esc(
                    this._t(a.trv_boost.active ? "trv_boost_on" : "trv_boost_off").replace(
                      "{temp}",
                      this._temp(a.trv_boost.temperature)
                    )
                  )
                )
              : ""
          }
          ${this._humidityHtml(a, dl)}
          ${offsets ? dl(this._t("adjustments"), esc(offsets)) : ""}
        </dl>
        ${
          levelTemps
            ? `<div class="sublabel">${a.custom_levels ? this._t("levels") : this._t("level_temps_gt")}</div>
               <div class="levels-line">${levelTemps}</div>`
            : ""
        }`;
      const program = estimate ? `<dl class="details">${estimate}</dl>` : "";
      const heating = `<dl class="details">${this._heatingHtml(a, dl)}${runtimeHtml}${secondRuntime}</dl>`;
      const learning = this._learnHtml(e, a);
      const html = `${a.schedule_error ? `<p class="error">${esc(a.schedule_error)}</p>` : ""}
        <div class="dgroups">
        ${group(this._t("grp_temps"), "thermometer", temps)}
        ${group(this._t("grp_heating"), "fire", heating)}
        ${group(this._t("grp_program"), "calendar-clock", program)}
        ${group(this._t("grp_learning"), "school-outline", learning ? `<dl class="details">${learning}</dl>` : "", this._resetButton(e))}
        ${group(this._t("grp_devices"), "devices", this._devicesHtml(a))}
        </div>`;
      return this._fold(`details-${a.room_id}`, this._t("details"), html);
    }

    /** The heat demand of the room: since when it asks for heat and heats (or stopped). */
    _heatingHtml(a, dl) {
      const since = (iso) => {
        const t = Date.parse(iso || "");
        if (Number.isNaN(t)) return "";
        const minutes = Math.max(1, (Date.now() - t) / 60000);
        return ` · ${this._t("hd_since").replace("{time}", this._fmtTime(iso)).replace("{d}", this._duration(minutes))}`;
      };
      const yesNo = (on) => this._t(on ? "hd_yes" : "hd_no");
      let html =
        dl(this._t("asks_heat"), esc(`${yesNo(a.heat_demand)}${since(a.demand_since)}`)) +
        dl(this._t("heating"), `${esc(`${yesNo(a.heating)}${since(a.heating_since)}`)}${this._warmedHtml(a)}`);
      return html;
    }

    /** How much the room warmed since it began to heat ("+0.2° · from 22.2°"), only while it heats. */
    _warmedHtml(a) {
      const from = num(a.heating_from);
      const now = num(a.current_temperature);
      if (!a.heating || from === null || now === null) return "";
      // Of the values as shown, so that the start and the change give the temperature of the room.
      const change = Number(now.toFixed(1)) - Number(from.toFixed(1));
      const text = `${change < -0.05 ? "−" : "+"}${Math.abs(change).toFixed(1)}° · ${this._t("hd_from").replace("{temp}", this._temp(from))}`;
      return `<small class="sub">${esc(text)}</small>`;
    }

    /** Humidity of the room and at its coldest wall (with a humidity sensor). */
    _humidityHtml(a, dl) {
      const air = num(a.humidity);
      if (air === null) return "";
      const wall = num(a.surface_humidity);
      const text =
        wall === null
          ? this._t("humidity_air").replace("{air}", Math.round(air))
          : this._t("humidity_value").replace("{air}", Math.round(air)).replace("{wall}", Math.round(wall));
      // 80 % at the coldest wall is where mold can grow (DIN 4108-2).
      const risk = wall !== null && wall >= 80 ? ` <small class="warn">${esc(this._t("humidity_risk"))}</small>` : "";
      return dl(this._t("humidity"), `${esc(text)}${risk}`);
    }

    /**
     * The learned thermal model, each value linked to its sensor: the state of
     * the learning (with the reset; two bars while learning), then one tile for
     * the heating, its inertia, the weather curve, the sun and the heat loss.
     */
    _learnHtml(e, a = {}) {
      const heat = this._state(e.heating_rate);
      const cool = this._state(e.cooling_rate);
      const learned = !!(heat && heat.attributes.learned);
      const fill = (u, n) => (u ? String(n).split("{u}").join(u) : n);
      const tile = (entityId, label, text, sub) =>
        `<div class="link ltile" ${this._more(entityId)}><dt>${esc(label)}</dt><dd>${esc(text)}${
          sub ? `<small class="sub">${esc(sub)}</small>` : ""
        }</dd></div>`;
      let html = "";
      if (heat) {
        const unit = heat.attributes.unit_of_measurement || "min/°C";
        const deg = unit.replace(/^min\//, "");
        const value = num(heat.state);
        const tau = num(heat.attributes.inertia_minutes) ?? 0;
        // The heat fades with its own inertia when it was learned apart.
        const fade = num(heat.attributes.inertia_fade_minutes) ?? tau;
        const need = num(heat.attributes.hours_needed) ?? 4;
        const err = num(heat.attributes.error_per_hour);
        let body;
        if (learned) {
          body = esc(
            err === null ? this._t("learn_state_done_short") : this._t("learn_state_done").replace("{err}", `${err.toFixed(2)}\u00a0${deg}`)
          );
        } else {
          // The hours seen so far, of the hours needed with and without heating.
          const bar = (key, hours) => {
            const v = Math.min(need, num(hours) ?? 0);
            const pct = need > 0 ? Math.round((100 * v) / need) : 0;
            const text = this._t(key).replace("{v}", String(v)).replace("{need}", String(need));
            return `<span class="lbar"><span class="lbar-text">${esc(text)}</span><span class="lbar-track" role="progressbar"
              aria-valuemin="0" aria-valuemax="${need}" aria-valuenow="${v}" aria-label="${esc(text)}"><span style="width:${pct}%"></span></span></span>`;
          };
          const sub = this._heatDefault(e);
          body = `${esc(this._t("learn_progress"))}${bar("learn_bar_heat", heat.attributes.hours_heating)}${bar(
            "learn_bar_idle",
            heat.attributes.hours_idle
          )}${sub ? `<small class="sub">${esc(sub)}</small>` : ""}`;
        }
        html += `<div class="wide link ${learned ? "" : "stacked"}" ${this._more(e.heating_rate)}><dt>${esc(
          this._t("learn_state")
        )}</dt><dd>${body}</dd></div>`;
        if (learned) {
          html += tile(e.heating_rate, this._t("learn_heat"), value === null ? "–" : `${Math.round(value)} ${unit}`, this._t("learn_heat_sub"));
          html +=
            Math.round(fade) === Math.round(tau)
              ? tile(e.heating_rate, this._t("learn_inertia"), `${Math.round(tau)} min`, this._t("learn_inertia_sub"))
              : tile(
                  e.heating_rate,
                  this._t("learn_inertia"),
                  `${Math.round(tau)} / ${Math.round(fade)} min`,
                  this._t("learn_inertia_sub_fade")
                );
          // The curve is °C/h per °C, the same number in °F/h per °F.
          const c = num(heat.attributes.weather_curve) ?? 0;
          html +=
            Math.abs(c) < 0.0005
              ? tile(e.heating_rate, this._t("learn_curve"), this._t("learn_curve_none"), this._t("learn_curve_none_sub"))
              : tile(
                  e.heating_rate,
                  this._t("learn_curve"),
                  fill(deg, this._t("learn_curve_value").replace("{value}", `${c > 0 ? "+" : "−"}${Math.abs(c).toFixed(3)}`)),
                  fill(deg, this._t("learn_curve_sub"))
                );
          // The sun gain, only once it is seen: per unit of the sun signal and now.
          const sunGain = num(heat.attributes.sun_gain) ?? 0;
          if (sunGain > 0) {
            const signal = num(this._state(a.house_entities?.outdoor_average)?.attributes?.sun_forecast?.[0]?.[1]) ?? 0;
            html += tile(
              e.heating_rate,
              this._t("learn_sun"),
              fill(deg, this._t("learn_sun_value").replace("{value}", sunGain.toFixed(2))),
              fill(deg, this._t("learn_sun_sub").replace("{now}", (sunGain * signal).toFixed(2)))
            );
          }
        }
      }
      if (cool && learned) {
        const value = num(cool.state);
        const unit = cool.attributes.unit_of_measurement || "°C/h";
        html += tile(e.cooling_rate, this._t("learn_cool"), value === null ? "–" : `${value.toFixed(2)} ${unit}`, this._t("learn_cool_sub"));
      }
      if (learned) html += this._warmCurve(heat, a);
      return html;
    }

    /**
     * How the room warms from now with the learned model: the heating on from cold
     * radiators (q 0) and, for comparison, the heating stopped after full heat (q 1),
     * at the outdoor temperature of now, until it rose 3 degrees (at most 6 hours).
     */
    _warmCurve(heat, a) {
      const model = roomModel(heat.attributes.model);
      const unit = String(a.temperature_unit || "°C");
      const F = unit.endsWith("F");
      const toC = (v) => (v === null ? null : F ? (v - 32) / 1.8 : v);
      const fromC = (v) => (F ? v * 1.8 + 32 : v);
      const start = toC(num(a.current_temperature));
      if (!model || start === null) return "";
      const outdoor = this._state(a.house_entities?.outdoor_average);
      const latest = toC(num(outdoor?.attributes?.latest));
      const out = model.constant ? null : latest ?? model.mean;
      const degree = F ? 1 / 1.8 : 1; // one degree of the house, in °C
      const on = [start];
      const off = [start];
      const reached = [];
      let [tOn, qOn, wOn] = [start, 0, model.wall];
      let [tOff, qOff, wOff] = [start, 1, model.wall];
      for (let minute = 1; minute <= 360 && reached.length < 3; minute++) {
        [tOn, qOn, wOn] = modelMinute(model, tOn, qOn, 1, out, 0, wOn);
        [tOff, qOff, wOff] = modelMinute(model, tOff, qOff, 0, out, 0, wOff);
        on.push(tOn);
        off.push(tOff);
        while (reached.length < 3 && tOn >= start + (reached.length + 1) * degree) reached.push(minute);
      }
      const span = Math.max(60, on.length - 1);
      const values = [...on, ...off];
      const lo = Math.min(...values);
      const hi = Math.max(...values, start + degree);
      const W = 300;
      const H = 84;
      const x = (minute) => ((minute / span) * W).toFixed(1);
      const y = (t) => (6 + (1 - (t - lo) / (hi - lo || 1)) * (H - 12)).toFixed(1);
      const line = (pts) => pts.map((t, i) => `${x(i)},${y(t)}`).join(" ");
      const dots = reached
        // A zero-length line with a round cap: a round dot however the curve is stretched.
        .map(
          (m, i) =>
            `<line class="mark" x1="${x(m)}" x2="${x(m)}" y1="${y(on[m])}" y2="${y(on[m])}" style="stroke:var(--ac-hot)" stroke-width="7"
              stroke-linecap="round" vector-effect="non-scaling-stroke"><title>+${i + 1}° · ${esc(this._duration(m))}</title></line>`
        )
        .join("");
      // A faint line every hour.
      const hours = Array.from({ length: Math.floor(span / 60) }, (_, i) => (i + 1) * 60)
        .map((m) => `<line x1="${x(m)}" x2="${x(m)}" y1="0" y2="${H}" style="stroke:var(--ac-line)" vector-effect="non-scaling-stroke"/>`)
        .join("");
      const steps = reached.map((m, i) => `+${i + 1}° ${this._duration(m)}`).join(" · ");
      const stepsHtml = reached.map((m, i) => `<span class="step">+${i + 1}° ${esc(this._duration(m))}</span>`).join(" · ");
      const outText = out === null ? "" : this._t("learn_warm_out").replace("{out}", this._temp(+fromC(out).toFixed(1)));
      return `<div class="lcurve link" ${this._more(heat.entity_id)}>
          <dt>${esc(this._t("learn_warm"))}<small class="sub">${esc(
            this._t("learn_warm_sub").replace("{temp}", this._temp(+fromC(start).toFixed(1)))
          )}${outText ? ` ${esc(outText)}` : ""}</small></dt>
          <dd><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${esc(`${this._t("learn_warm")}: ${steps}`)}">
            ${hours}
            <polyline points="${line(off)}" fill="none" style="stroke:var(--ac-blue)" stroke-width="2" stroke-dasharray="5 4" vector-effect="non-scaling-stroke"/>
            <polyline points="${line(on)}" fill="none" style="stroke:var(--ac-hot)" stroke-width="2.5" vector-effect="non-scaling-stroke"/>
            ${dots}
          </svg>
          <small class="lcurve-legend"><span class="on">${esc(this._t("learn_warm_on"))}${steps ? `: ${stepsHtml}` : ""}</span>
            <span class="off">${esc(this._t("learn_warm_off"))}</span></small></dd>
        </div>`;
    }

    /** Forget the learning: in the head of its group (a second tap confirms). */
    _resetButton(e) {
      const resetId = e.reset_learning;
      if (!resetId || !this._state(resetId) || !this._state(e.heating_rate)) return "";
      const confirming = this._confirmPress === resetId;
      return this._btn(this._t(confirming ? "reset_confirm" : "reset"), `data-action="confirm-press" data-entity="${esc(resetId)}"`, {
        icon: "refresh",
        kind: `small ${confirming ? "soft-warn" : ""}`,
      });
    }

    /** One entity of a room: its name, icon, its state now in words and whether it is unavailable. */
    _deviceInfo(entityId, role) {
      const st = this._state(entityId);
      const name = st?.attributes?.friendly_name || entityId;
      let value;
      let bad = false;
      if (!st) {
        value = this._t("dev_missing");
        bad = true;
      } else if (st.state === "unavailable" || st.state === "unknown") {
        value = this._t(st.state === "unavailable" ? "dev_unavailable" : "dev_unknown");
        bad = true;
      } else if (role === "thermostat" || (role === "second_device" && entityId.startsWith("climate."))) {
        const at = st.attributes || {};
        const parts = [];
        if (num(at.current_temperature) !== null) parts.push(this._temp(at.current_temperature));
        if (num(at.temperature) !== null) parts.push(`→ ${this._temp(at.temperature)}`);
        if (st.state === "off") parts.push(this._t("off").toLowerCase());
        else if (at.hvac_action === "heating") parts.push(this._t("dev_heating"));
        else if (at.hvac_action === "idle") parts.push(this._t("dev_idle"));
        value = parts.join(" ") || st.state;
      } else if (role === "window" || role === "window_linked") {
        value = this._t(st.state === "on" ? "dev_open" : "dev_closed");
      } else if (role === "other_heat" || role === "user") {
        // As Home Assistant says it (Heat, Off…; Home, Away, a zone; On, Off).
        value = this._label(st);
      } else if (role === "occupancy") {
        value = this._t(st.state === "on" ? "dev_present" : "dev_clear");
      } else if (role === "switch" || role === "second_device") {
        value = this._t(st.state === "on" ? "on" : "off");
      } else {
        const unit = st.attributes?.unit_of_measurement || "";
        value = `${st.state}${unit ? ` ${unit}` : ""}`;
      }
      const own = st?.attributes?.icon;
      const icon =
        role === "other_heat"
          ? this._otherHeatIcon(entityId)
          : role === "user" && typeof own === "string" && own.startsWith("mdi:")
            ? own.slice(4)
            : DEVICE_ICONS[role] || "devices";
      return { st, name, value, bad, icon };
    }

    /** The entities of the room with their state now; an unavailable one stands out (opens its dialog). */
    _devicesHtml(a) {
      const list = Array.isArray(a.devices) ? a.devices : [];
      if (!list.length) return "";
      const rows = list
        .map(([entityId, role]) => {
          const { name, value, bad, icon } = this._deviceInfo(entityId, role);
          // A thermostat whose report the room does not believe (device_trust):
          // why, under its name. Nothing when it is believed, or off.
          const verdict = a.device_trust?.[entityId]?.verdict;
          const distrust = verdict === "fallback" || verdict === "ignored";
          const note = distrust ? `<small class="trust">${esc(this._t(`trust_${verdict}`))}</small>` : "";
          return `<div class="wide dev link ${bad || distrust ? "bad" : ""}" ${this._more(entityId)}>
              ${this._icon(icon)}
              <span class="dname"><span>${esc(name)}</span><small>${esc(this._t(`dev_${role}`))}</small>${note}</span>
              <span class="dval">${esc(value)}</span>
            </div>`;
        })
        .join("");
      return `<dl class="details devices">${rows}</dl>`;
    }
  };
