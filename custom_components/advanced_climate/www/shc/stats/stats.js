// Statistics of the panel: the heating time of the house and of each room, by
// day, week or month (the long-term statistics of Home Assistant), with the
// temperature outside and in each room and its target (their mean, minimum and
// maximum), and how many times a day the heat source was asked to start (the
// history of the house demand).

import { PRESET_COLORS, stale } from "../core/constants.js";
import { esc, num } from "../core/format.js";

// How many days, weeks or months are shown.
export const STATS_RANGE = { day: 14, week: 12, month: 12 };
const PERIOD_MS = { day: 864e5, week: 7 * 864e5, month: 31 * 864e5 };
// The statistics and the history are asked for again after this long.
const STATS_REFRESH_MS = 5 * 60e3;
// The rules that kept the house lower than its schedule (house sensors time_<key>), with
// their colour (of the level they keep: away, eco, sleep; the window as its badge) and icon.
const RULE_TIMES = [
  ["away", PRESET_COLORS.away, "home-export-outline"],
  ["unoccupied", PRESET_COLORS.eco, "door-open"],
  ["optimal_stop", PRESET_COLORS.sleep, "calendar-clock"],
  ["window", "var(--warning-color, #f0ad4e)", "window-open-variant"],
];

export const StatsMixin = (Base) =>
  class extends Base {
    /** The period shown: day, week or month. */
    _statsPeriod() {
      return this._statsP || "day";
    }

    /**
     * The sensors of a house: its heating time and the outdoor temperature, then
     * every room with its heating time, temperature and target.
     */
    _statsSeries(house) {
      const out = [];
      if (house.entities?.heating_runtime) {
        out.push({
          id: house.entities.heating_runtime,
          house: true,
          name: house.name,
          outdoor: house.entities.outdoor_average,
          rules: RULE_TIMES.map(([key]) => [key, house.entities[`time_${key}`]]).filter(([, id]) => id),
        });
      }
      for (const r of house.rooms) {
        const a = r.attributes;
        const e = a.entities || {};
        if (e.heating_runtime) {
          // The heating time of its second device apart (not added to the room's).
          const second = e.second_heating_runtime
            ? { id: e.second_heating_runtime, entity: a.second_device?.entities?.[0] || null }
            : null;
          out.push({ id: e.heating_runtime, room: a.room_id, name: a.room_name, temp: e.room_temperature, target: e.target_temperature, second });
        }
      }
      return out;
    }

    /** Every statistic asked for: the heating times and the temperatures. */
    _statsIds(houses) {
      return houses
        .flatMap((h) =>
          this._statsSeries(h).flatMap((s) => [s.id, s.outdoor, s.temp, s.target, s.second?.id, ...(s.rules || []).map(([, id]) => id)])
        )
        .filter(Boolean);
    }

    /** The statistics of a period, fetched when missing or old (drawn again when they come). */
    _statsData(houses, period) {
      this._stats = this._stats || {};
      const ids = this._statsIds(houses);
      const key = `${period}|${ids.join(",")}`;
      const cached = this._stats[key];
      if (stale(cached, STATS_REFRESH_MS)) this._fetchStats(key, period, ids, houses);
      return cached && !cached.loading ? cached : cached?.data ? cached : null;
    }

    async _fetchStats(key, period, ids, houses) {
      const prev = this._stats[key];
      this._stats[key] = { ...(prev || {}), at: Date.now(), loading: true };
      const span = (STATS_RANGE[period] + 1) * PERIOD_MS[period];
      const start = new Date(Date.now() - span).toISOString();
      const end = new Date().toISOString();
      let data = null;
      let requests = null;
      let failed = false;
      try {
        data = ids.length
          ? await this._hass.callWS({ type: "recorder/statistics_during_period", start_time: start, end_time: end, statistic_ids: ids, period, types: ["change", "mean", "min", "max"] })
          : {};
      } catch (_err) {
        failed = true;
      }
      if (data) await this._fetchNow(data, period, houses);
      if (period === "day") requests = await this._fetchRequests(houses, start, end);
      // A failed refresh keeps what was read before (asked again soon); with nothing yet, the warning.
      this._stats[key] =
        failed && prev?.data ? { ...prev, at: Date.now(), loading: false, retry: true } : { at: Date.now(), loading: false, data, requests, failed };
      if (failed) this._retrySoon?.();
      if (this._tab === "stats") this._render();
    }

    /**
     * The heating time of the period now, as the card shows it. The long-term
     * statistics have it only up to the last full hour; the statistic of the
     * calendar period (what the card asks for) also counts the minutes since.
     * It replaces the last row when that is the period now, or is added after
     * it when the period now has no row yet (its first hour).
     */
    async _fetchNow(data, period, houses) {
      const ids = houses.flatMap((h) =>
        this._statsSeries(h).flatMap((x) => [x.id, ...(x.second ? [x.second.id] : []), ...(x.rules || []).map(([, id]) => id)])
      );
      const ms = (v) => (typeof v === "number" ? v : Date.parse(v));
      const now = Date.now();
      await Promise.all(
        ids.map(async (id) => {
          const rows = data[id];
          const last = rows?.[rows.length - 1];
          if (!last) return;
          let value;
          try {
            const res = await this._hass.callWS({ type: "recorder/statistic_during_period", statistic_id: id, calendar: { period }, types: ["change"] });
            value = num(res?.change);
          } catch (_err) {
            return;
          }
          if (value === null) return;
          const end = ms(last.end);
          if (end > now) last.change = value;
          else if (now - end < PERIOD_MS[period]) rows.push({ start: end, end: now, change: value });
        })
      );
    }

    /** Times a day each house asked its heat source to start (off → on of the house demand). */
    async _fetchRequests(houses, start, end) {
      const ids = houses.map((h) => h.entities?.heat_demand).filter(Boolean);
      if (!ids.length) return null;
      try {
        const res = await this._hass.callWS({
          type: "history/history_during_period",
          start_time: start,
          end_time: end,
          entity_ids: ids,
          minimal_response: true,
          no_attributes: true,
          significant_changes_only: false,
        });
        const out = {};
        for (const id of ids) {
          // The days before the first value kept are not known (not 0).
          const days = {};
          let last = null;
          let first = null;
          for (const p of res?.[id] || []) {
            const state = p.s ?? p.state;
            const t = (p.lu ?? p.lc ?? 0) * 1000 || Date.parse(p.last_updated || p.last_changed);
            if (first === null && Number.isFinite(t)) first = t;
            if (state === "on" && last === "off") days[this._dayKey(t)] = (days[this._dayKey(t)] || 0) + 1;
            if (state === "on" || state === "off") last = state;
          }
          out[id] = { days, from: first === null ? null : this._dayKey(first) };
        }
        return out;
      } catch (_err) {
        return null;
      }
    }

    /** The day of a moment in the time zone of the card (yyyy-mm-dd). */
    _dayKey(t) {
      const p = this._parts(t);
      return `${p.y}-${String(p.mo).padStart(2, "0")}-${String(p.d).padStart(2, "0")}`;
    }

    /** The values of one sensor: [[start ms, hours], …], the last periods of the range. */
    _statsValues(data, id, period) {
      const rows = (data?.[id] || []).map((r) => [typeof r.start === "number" ? r.start : Date.parse(r.start), num(r.change) ?? 0]);
      return rows.slice(-STATS_RANGE[period]);
    }

    /** A temperature of each period: [[start ms, {mean, min, max}], …] (only the periods it has). */
    _statsTemps(data, id) {
      return new Map(
        (data?.[id] || []).map((r) => [
          typeof r.start === "number" ? r.start : Date.parse(r.start),
          { mean: num(r.mean), min: num(r.min), max: num(r.max) },
        ])
      );
    }

    /**
     * A temperature over some periods: the mean of their means, the lowest
     * minimum and the highest maximum (null when none has a value).
     */
    _statsTempOver(temps, starts) {
      const rows = starts.map((t) => temps.get(t)).filter((r) => r && r.mean !== null);
      if (!rows.length) return null;
      const mins = rows.map((r) => r.min).filter((v) => v !== null);
      const maxs = rows.map((r) => r.max).filter((v) => v !== null);
      return {
        mean: rows.reduce((a, r) => a + r.mean, 0) / rows.length,
        min: mins.length ? Math.min(...mins) : null,
        max: maxs.length ? Math.max(...maxs) : null,
      };
    }

    /** "4.2° (−1.0° … 9.3°)": a temperature with its range. */
    _statsTempText(v) {
      if (!v) return "–";
      return v.min !== null && v.max !== null ? `${this._temp(v.mean)} (${this._temp(v.min)} … ${this._temp(v.max)})` : this._temp(v.mean);
    }

    /** The label of a period under its bar. */
    _statsLabel(t, period) {
      if (period === "month") return this._fmt(t, { month: "short" });
      // On a phone only the day of the month (the bars are narrow).
      if (this._narrow) return this._fmt(t, { day: "numeric" });
      if (period === "week") return this._fmt(t, { day: "numeric", month: "short" });
      return this._fmt(t, { weekday: "short", day: "numeric" });
    }

    /** Hours with one decimal, short enough to stand over a bar ("3.3 h"). */
    _shortHours(h) {
      // "2h25", the same time as "2 h 25 min" elsewhere in a narrow column; whole hours from 100 h.
      const minutes = Math.round(h * 60);
      if (minutes < 60) return `${minutes}min`;
      if (minutes >= 6000) return `${Math.round(minutes / 60)}h`;
      const m = minutes % 60;
      return `${Math.floor(minutes / 60)}h${m ? String(m).padStart(2, "0") : ""}`;
    }

    /** Hours as "3 h 20 min". */
    _hours(h) {
      return h > 0 ? this._duration(h * 60) : "0 min";
    }

    /**
     * The end of a period that starts at t: the start of the next one shown, else a day or a
     * week later, or the same day of the next month (a month has 28 to 31 days).
     */
    _statsPeriodEnd(t, period, starts) {
      const next = starts.filter((s) => s > t).sort((a, b) => a - b)[0];
      if (next !== undefined) return next;
      if (period !== "month") return t + PERIOD_MS[period];
      const d = new Date(t);
      d.setMonth(d.getMonth() + 1);
      return d.getTime();
    }

    /** The period chosen by a tap on its bar (its start), or null: the whole range. */
    _statsPicked(values) {
      const t = this._statsPick;
      return t != null && values.some(([s]) => s === t) ? t : null;
    }

    /** The whole name of a period: "Tuesday, 11 November", "10 Nov – 16 Nov", "November 2026". */
    _statsLong(t, period) {
      if (period === "month") return this._fmt(t, { month: "long", year: "numeric" });
      if (period === "week") return `${this._fmt(t, { day: "numeric", month: "short" })} – ${this._fmt(t + 6 * 864e5, { day: "numeric", month: "short" })}`;
      return this._fmt(t, { weekday: "long", day: "numeric", month: "long" });
    }

    /**
     * Bars standing up, one per period, the value over each; a tap chooses the
     * period. ``line`` (a value per column, or null) is drawn over them as a line
     * on a scale of its own (the outdoor temperature); ``gutter``: the room of
     * that scale left empty, so the columns stand under those of a chart with one.
     */
    _statsColumns(values, label, fmt, color, short = fmt, under = null, line = null, gutter = false) {
      // null: not known (no bar, a dash in its title).
      const max = Math.max(0, ...values.map(([, v]) => v ?? 0));
      const picked = this._statsPicked(values);
      const cols = values
        .map(([t, v]) => {
          const h = max > 0 && v > 0 ? Math.max(2, (v / max) * 100) : 0;
          const state = picked === null ? "" : picked === t ? "picked" : "dim";
          return `<button class="ps-col ${state}" data-action="stats-pick" data-t="${t}" aria-pressed="${picked === t}"
            title="${esc(`${label(t)}: ${fmt(v)}`)}"><span class="ps-val">${esc(v > 0 ? short(v) : "")}</span>
            <span class="ps-area"><span class="ps-bar" style="height:${h.toFixed(1)}%;--c:${color}"></span></span><span class="ps-lab">${esc(
              label(t)
            )}</span>${under ? `<span class="ps-out">${esc(under(t))}</span>` : ""}</button>`;
        })
        .join("");
      const drawn = line ? this._statsLine(line, label, !!under) : null;
      const scroller = `<div class="ps-cols"><div class="ps-inner">${cols}${drawn ? drawn.html : ""}</div></div>`;
      // The scale of the line on its own on the right, so it covers no bar.
      if (drawn?.axis) return `<div class="ps-chart">${scroller}${drawn.axis}</div>`;
      return gutter ? `<div class="ps-chart">${scroller}<div class="ps-axis empty" aria-hidden="true"></div></div>` : scroller;
    }

    /**
     * A line over the columns: its points at the centres of the columns, from
     * its lowest mean (bottom) to its highest (top), with a tenth of the height
     * kept above and below; a gap where a value is missing. A tap on a point
     * shows its mean with the lowest and highest of that period (again: hides it).
     */
    _statsLine(points, label, under) {
      const values = points.map((p) => (p?.mean === null || p?.mean === undefined ? null : p.mean));
      const known = values.filter((v) => v !== null);
      if (known.length < 2) return null;
      const lo = Math.min(...known);
      const hi = Math.max(...known);
      const n = values.length;
      const xp = (i) => ((i + 0.5) / n) * 100;
      const yp = (v) => (hi === lo ? 50 : 90 - ((v - lo) / (hi - lo)) * 80);
      const x = (i) => `${xp(i).toFixed(3)}%`;
      const y = (v) => `${yp(v).toFixed(2)}%`;
      const parts = [];
      values.forEach((v, i) => {
        if (v === null) return;
        const next = values[i + 1];
        if (next !== null && next !== undefined) parts.push(`<line x1="${x(i)}" y1="${y(v)}" x2="${x(i + 1)}" y2="${y(next)}"/>`);
      });
      let tip = "";
      values.forEach((v, i) => {
        if (v === null) return;
        const p = points[i];
        const on = this._statsDot === p.t;
        const text = `${label(p.t)}: ${this._statsTempText(p)}`;
        // A wider transparent circle to tap, then the point.
        parts.push(
          `<circle class="ps-hit" cx="${x(i)}" cy="${y(v)}" r="12" data-action="stats-dot" data-t="${p.t}" role="button" aria-label="${esc(text)}"><title>${esc(
            text
          )}</title></circle><circle class="${on ? "on" : ""}" cx="${x(i)}" cy="${y(v)}" r="${on ? 5 : 3}"/>`
        );
        if (on) {
          const side = xp(i) > 60 ? "right" : "left";
          tip = `<span class="ps-tip ${side}" style="left:${x(i)};--y:${(yp(v) / 100).toFixed(4)}">${esc(this._statsTempText(p))}<small>${esc(
            this._statsLong(p.t, this._statsPeriod())
          )}</small></span>`;
        }
      });
      // Its scale, beside the columns: the highest, the middle and the lowest mean.
      const marks = hi === lo ? [[lo, 50]] : [[hi, 10], [(hi + lo) / 2, 50], [lo, 90]];
      const axis = `<div class="ps-axis ${under ? "under" : ""}" aria-hidden="true">${marks
        .map(([v, at]) => `<span style="--y:${at / 100}">${esc(this._temp(Math.round(v * 10) / 10))}</span>`)
        .join("")}</div>`;
      return { html: `<svg class="ps-line ${under ? "under" : ""}">${parts.join("")}</svg>${tip}`, axis };
    }

    /**
     * How the optimal starts of each room ended in [from, to): in time (how
     * early on average), late (how late on average), not reached. From the
     * history of the house (advanced_climate/history); rooms without any are left out.
     */
    _statsPreheat(house, from, to) {
      const h = this._historyData();
      if (!h?.data) return "";
      const byRoom = {};
      for (const hh of h.data.houses || []) for (const r of hh.rooms || []) byRoom[r.room_id] = r.preheats || [];
      const mean = (xs) => xs.reduce((a, b) => a + b, 0) / xs.length;
      const rows = (house.rooms || [])
        .map((room) => {
          const all = (byRoom[room.attributes?.room_id] || []).filter((p) => {
            const t = Date.parse(p.at);
            return t >= from && t < to;
          });
          if (!all.length) return "";
          const early = all.filter((p) => p.offset !== null && p.offset <= 0).map((p) => -p.offset);
          const late = all.filter((p) => p.offset !== null && p.offset > 0).map((p) => p.offset);
          const missed = all.filter((p) => p.offset === null).length;
          const parts = [this._t("st_pre_starts").replace("{n}", all.length)];
          if (early.length)
            parts.push(this._t("st_pre_early").replace("{n}", early.length).replace("{m}", this._duration(Math.max(1, Math.round(mean(early))))));
          if (late.length)
            parts.push(this._t("st_pre_late").replace("{n}", late.length).replace("{m}", this._duration(Math.max(1, Math.round(mean(late))))));
          if (missed) parts.push(this._t("st_pre_missed").replace("{n}", missed));
          return `<div class="ps-pre"><span class="ps-name">${esc(room.attributes?.room_name || room.name || "")}</span><span>${esc(parts.join(" · "))}</span></div>`;
        })
        .join("");
      return rows
        ? `<h3 class="ps-title">${esc(this._t("st_preheat"))}</h3><div class="ps-pres">${rows}</div><p class="muted">${esc(this._t("st_pre_note"))}</p>`
        : "";
    }

    /**
     * The time the house was kept below its schedule by each rule, in the chosen
     * period or over the range shown (a row for each rule with a sensor).
     */
    _statsRules(data, own, period, picked) {
      const rules = own?.rules || [];
      if (!rules.length) return "";
      const rows = rules.map(([key, id]) => {
        const values = this._statsValues(data, id, period);
        const hours = picked === null ? values.reduce((a, [, v]) => a + v, 0) : (values.find(([t]) => t === picked)?.[1] ?? 0);
        return { key, hours, known: values.length > 0 };
      });
      if (!rows.some((r) => r.known)) return "";
      const max = Math.max(0, ...rows.map((r) => r.hours));
      const color = Object.fromEntries(RULE_TIMES.map(([k, c, i]) => [k, [c, i]]));
      return `<h3 class="ps-title">${esc(this._t("st_rules"))}</h3><div class="ps-rules">${rows
        .map(
          (r) => `<div class="ps-rule" style="--c:${color[r.key][0]}">${this._icon(color[r.key][1])}<span class="ps-name">${esc(
            this._t(`st_rule_${r.key}`)
          )}</span><span class="ps-track"><span class="ps-fill" style="width:${
            max > 0 ? ((r.hours / max) * 100).toFixed(1) : 0
          }%"></span></span><span class="ps-h">${esc(this._hours(r.hours))}</span></div>`
        )
        .join("")}</div><p class="muted">${esc(this._t("st_rules_note"))}</p>`;
    }

    /**
     * A period against the one before it, for the same cold: the heating hours per
     * degree between the mean target of the rooms and the outdoor mean. The chosen
     * period, else the last whole one (a period is whole once the next one began).
     * Nothing without both values, or with the outdoor not below the targets.
     */
    _statsWeather(total, outdoor, targets, period, picked) {
      const i = picked === null ? total.length - 2 : total.findIndex(([t]) => t === picked);
      if (i < 1 || i >= total.length - 1) return "";
      const per = (j) => {
        const [t, hours] = total[j];
        const out = outdoor.get(t)?.mean;
        const ins = targets.map((m) => m.get(t)?.mean).filter((v) => v !== null && v !== undefined);
        if (!(hours > 0) || out === null || out === undefined || !ins.length) return null;
        const diff = ins.reduce((a, b) => a + b, 0) / ins.length - out;
        return diff > 0 ? hours / diff : null;
      };
      const now = per(i);
      const before = per(i - 1);
      if (now === null || before === null) return "";
      const pct = Math.round((now / before - 1) * 100);
      const text = this._t("st_weather")
        .replace("{when}", this._statsLong(total[i][0], period))
        .replace("{pct}", `${pct > 0 ? "+" : pct < 0 ? "−" : "±"}${Math.abs(pct)}%`)
        .replace("{prev}", this._statsLong(total[i - 1][0], period));
      const tip = this._t("st_weather_tip").replace("{a}", `${now.toFixed(2)} h/°`).replace("{b}", `${before.toFixed(2)} h/°`);
      return `<p class="ps-weather ${pct < 0 ? "less" : ""}" title="${esc(tip)}">${esc(text)}</p>`;
    }

    /**
     * The row of the second device of a room, under it: its name, its time on the
     * scale of the rooms, in its own colour (it is not part of the room's time nor
     * of the shares, which are those of the heat of the rooms).
     */
    _statsSecondRow(r, max) {
      if (!r.second || r.secondHours === null) return "";
      const name = this._state(r.second.entity)?.attributes?.friendly_name || this._t("second_label");
      const title = `${this._t("second_runtime")}: ${this._hours(r.secondHours)}`;
      return `<div class="ps-row ps-second" title="${esc(title)}"><span class="ps-name">${this._icon("swap-horizontal")}${esc(
        name
      )}</span><span class="ps-track"><span class="ps-fill" style="width:${
        max > 0 ? ((r.secondHours / max) * 100).toFixed(1) : 0
      }%;--c:var(--ac-accent)"></span></span><span class="ps-temp"></span><span class="ps-h">${esc(
        this._hours(r.secondHours)
      )}</span><span class="ps-pct"></span></div>`;
    }

    /** The statistics of every house. */
    _statsHtml(houses) {
      const period = this._statsPeriod();
      const seg = ["day", "week", "month"]
        .map(
          (p) => `<button class="seg ${p === period ? "active" : ""}" data-action="stats-period" data-option="${p}" aria-pressed="${
            p === period
          }">${esc(this._t(`st_${p}`))}</button>`
        )
        .join("");
      const head = `<div class="segmented ps-periods" style="--n:3" role="group">${seg}</div>`;
      const stats = this._statsData(houses, period);
      if (!stats) return `<section class="block ps-stats">${head}<p class="muted">${esc(this._t("loading"))}</p></section>`;
      if (stats.failed) return `<section class="block ps-stats">${head}<p class="muted">${esc(this._t("st_failed"))}</p></section>`;
      const parts = houses.map((house) => {
        const series = this._statsSeries(house);
        const own = series.find((s) => s.house);
        const rooms = series.filter((s) => s.room);
        const total = own ? this._statsValues(stats.data, own.id, period) : [];
        const starts = total.map(([t]) => t);
        const outdoor = own?.outdoor ? this._statsTemps(stats.data, own.outdoor) : new Map();
        const range = this._t(`st_last_${period}`).replace("{n}", STATS_RANGE[period]);
        const sum = (vals) => vals.reduce((a, [, v]) => a + v, 0);
        // A chosen period: the rooms in that period; else over the whole range.
        const picked = this._statsPicked(total);
        const inPick = (vals) => (picked === null ? sum(vals) : (vals.find(([t]) => t === picked)?.[1] ?? 0));
        const span = picked === null ? starts : [picked];
        const roomTotals = rooms
          .map((r) => ({
            ...r,
            hours: inPick(this._statsValues(stats.data, r.id, period)),
            tempOver: r.temp ? this._statsTempOver(this._statsTemps(stats.data, r.temp), span) : null,
            targetOver: r.target ? this._statsTempOver(this._statsTemps(stats.data, r.target), span) : null,
            secondHours: r.second ? inPick(this._statsValues(stats.data, r.second.id, period)) : null,
          }))
          .sort((a, b) => b.hours - a.hours);
        // One scale for the rooms and their second devices.
        const roomMax = Math.max(0, ...roomTotals.map((r) => Math.max(r.hours, r.secondHours ?? 0)));
        const roomSum = sum(roomTotals.map((r) => [0, r.hours]));
        const roomRows = roomTotals
          .map(
            (r) => `<div class="ps-row" title="${esc(this._statsTempText(r.tempOver))}"><span class="ps-name">${esc(
              r.name
            )}</span><span class="ps-track"><span class="ps-fill" style="width:${
              roomMax > 0 ? ((r.hours / roomMax) * 100).toFixed(1) : 0
            }%;--c:var(--ac-hot)"></span></span><span class="ps-temp">${
              r.tempOver
                ? esc(
                    this._t("st_room_temp")
                      .replace("{t}", this._temp(r.tempOver.mean))
                      .replace("{target}", r.targetOver ? this._temp(r.targetOver.mean) : "–")
                  )
                : ""
            }</span><span class="ps-h">${esc(this._hours(r.hours))}</span><span class="ps-pct">${
              roomSum > 0 ? Math.round((r.hours / roomSum) * 100) : 0
            }%</span></div>${this._statsSecondRow(r, roomMax)}`
          )
          .join("");
        // The time of the house, the outdoor temperature over it (its scale on the right).
        const houseChart = total.length
          ? this._statsColumns(
              total,
              (t) => this._statsLabel(t, period),
              (v) => this._hours(v),
              "var(--ac-hot)",
              (v) => this._shortHours(v),
              null,
              outdoor.size ? starts.map((t) => ({ t, ...(outdoor.get(t) || { mean: null, min: null, max: null }) })) : null
            )
          : "";
        let requests = "";
        let asked = null;
        const demand = house.entities?.heat_demand;
        if (period === "day" && stats.requests && demand && total.length) {
          const { days = {}, from = null } = stats.requests[demand] || {};
          const values = total.map(([t]) => {
            const day = this._dayKey(t);
            return [t, from === null || day < from ? null : (days[day] ?? 0)];
          });
          if (picked !== null) asked = values.find(([t]) => t === picked)?.[1] ?? null;
          requests = `<h3 class="ps-title">${esc(this._t("st_requests"))}</h3>
            ${this._statsColumns(
              values,
              (t) => this._statsLabel(t, period),
              (v) => (v === null ? "–" : String(v)),
              "color-mix(in srgb, var(--ac-hot) 45%, var(--ac-surface-2))",
              undefined,
              null,
              null,
              houseChart.includes('class="ps-axis')
            )}
            <p class="muted">${esc(this._t("st_requests_note"))}</p>`;
        }
        const name = houses.length > 1 ? `<h2 class="ps-house">${esc(house.name || "")}</h2>` : "";
        // The chosen period: its name, the time of the house, the starts asked; ✕ back to the range.
        const when = picked === null ? range : this._statsLong(picked, period);
        const detail =
          picked === null
            ? ""
            : `<div class="ps-detail"><span><b>${esc(when)}</b> · ${esc(this._hours(total.find(([t]) => t === picked)?.[1] ?? 0))}${
                outdoor.size ? ` · ${esc(this._t("st_outdoor").replace("{t}", this._statsTempText(this._statsTempOver(outdoor, [picked]))))}` : ""
              }${asked !== null ? ` · ${esc(this._t("st_starts").replace("{n}", asked))}` : ""
              }</span><button class="ps-unpick" data-action="stats-pick" data-t="" title="${esc(this._t("close"))}" aria-label="${esc(
                this._t("close")
              )}">${this._icon("close")}</button></div>`;
        const wholeOutdoor = outdoor.size ? this._statsTempOver(outdoor, starts) : null;
        const outdoorTitle = wholeOutdoor ? ` · ${esc(this._t("st_outdoor").replace("{t}", this._statsTempText(wholeOutdoor)))}` : "";
        const legend = outdoor.size ? `<span class="ps-legend"><i></i>${esc(this._t("st_outdoor_line"))}</span>` : "";
        return `${name}<h3 class="ps-title">${esc(this._t("st_house"))} · ${esc(range)} · ${esc(this._hours(sum(total)))}${outdoorTitle}${legend}</h3>
          ${
            total.length
              ? houseChart
              : `<p class="muted">${esc(this._t("st_none"))}</p>`
          }
          ${detail}
          ${total.length && outdoor.size ? this._statsWeather(total, outdoor, rooms.filter((r) => r.target).map((r) => this._statsTemps(stats.data, r.target)), period, picked) : ""}
          ${this._statsRules(stats.data, own, period, picked)}
          <h3 class="ps-title">${esc(this._t("st_rooms"))} · ${esc(when)}</h3>
          ${roomRows ? `<div class="ps-rows">${roomRows}</div>` : `<p class="muted">${esc(this._t("st_none"))}</p>`}
          ${requests}
          ${this._statsPreheat(
            house,
            picked === null ? Date.now() - STATS_RANGE[period] * PERIOD_MS[period] : picked,
            picked === null ? Date.now() + 1 : this._statsPeriodEnd(picked, period, starts)
          )}`;
      });
      return `<section class="block ps-stats">${head}${parts.join("")}</section>`;
    }
  };
