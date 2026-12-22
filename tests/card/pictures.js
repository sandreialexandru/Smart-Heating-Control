// The pictures of the README and the website (docs/images), drawn from the card
// and the panel of this repository, on a made-up house (invented people and data).
//
//   node pictures.js                  every picture, into docs/images
//   node pictures.js card-hero        only the pictures whose name contains this
//   node pictures.js --icons          the names of the icons the pictures use
//
// The icons are the Material Design Icons Home Assistant uses: from
// $SHC_ICONS (a folder of their SVG files, e.g. the one of mkdocs-material:
// material/templates/.icons/material) when given, else from jsDelivr.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const { start, REPO } = require("./server");

const args = process.argv.slice(2);
const listIcons = args.includes("--icons");
const only = args.find((a) => !a.startsWith("--"));
const OUT = path.join(REPO, "docs", "images");
const ICONS = process.env.SHC_ICONS
  ? Object.fromEntries(fs.readdirSync(process.env.SHC_ICONS).filter((f) => f.endsWith(".svg"))
    .map((f) => [f.slice(0, -4), /<path[^>]* d="([^"]+)"/.exec(fs.readFileSync(path.join(process.env.SHC_ICONS, f), "utf8"))?.[1]]))
  : null;

// 18:40 on a Wednesday in January.
const NOW = Date.parse("2026-01-14T18:40:00+02:00");
const H = 3600e3;
const at = (ms) => new Date(NOW + ms).toISOString();
const atClock = (hh, mm) => new Date(Date.parse(`2026-01-14T${hh}:${mm}:00+02:00`)).toISOString();

// The schedule of the living room (and of the rooms like it).
const SCHED = {
  workday: [{ time: "00:00", preset: "sleep" }, { time: "06:00", preset: "home" }, { time: "08:30", preset: "eco" }, { time: "17:00", preset: "home" }, { time: "23:00", preset: "sleep" }],
  weekend: [{ time: "00:00", preset: "sleep" }, { time: "08:00", preset: "home" }, { time: "23:00", preset: "sleep" }],
};
const next = (preset, hh, mm = "00") => ({ next_change: atClock(hh, mm), next_preset: preset });
const LEVELS = { home: 21, eco: 18, away: 16, sleep: 18.5, comfort: 22, activity: 20 };

const ROOMS = [
  { id: "bath", name: "Bathroom", prefix: "bathroom", current: 21.2, target: 23, preset: "comfort", state: "manual_override", trend: 1, area: "bath",
    reasonKey: "override", reasonParams: {},
    override: { origin: "card", until: at(40 * 60e3), preset: "comfort", temperature: null, applied: true },
    attrs: { picture: "bathroom", ...next("comfort", "19", "30"), schedule: SCHED, levels: { home: 21.5, eco: 20, away: 17, sleep: 19, comfort: 23, activity: 22 } } },
  { id: "bedroom", name: "Bedroom", current: 18.2, target: 18, preset: "eco", trend: -1, demand: false, heating: false, area: "bed", humidity: 58, wall: 82,
    alerts: [{ code: "mold_risk", params: { surface: 82, humidity: 58 }, room: "bedroom", message: "m" }, { code: "no_effect", params: { hours: 3, rise: 0.1, expected: 1.2 }, room: "bedroom", message: "m" }],
    attrs: { picture: "bedroom", ...next("home", "21", "30"), schedule: SCHED } },
  { id: "guest", name: "Guest room", prefix: "guest_room", current: 15, target: 15, preset: "away", trend: -1, demand: false, heating: false, area: "guest",
    alerts: [{ code: "device_unavailable", params: { entity: "climate.guest_room_trv", minutes: 25 }, room: "guest", message: "m" }],
    attrs: { picture: "other", next_change: null, next_preset: null, schedule: SCHED } },
  { id: "kitchen", name: "Kitchen", current: 19.9, target: 20, preset: "home", trend: -1, demand: false, heating: false, area: "kitchen", attrs: { picture: "kitchen", ...next("sleep", "22"), schedule: SCHED, levels: { ...LEVELS, home: 20 } } },
  { id: "leo", name: "Leo's room", prefix: "leo_s_room", current: 21.7, target: 21.5, preset: "home", trend: -1, demand: false, heating: false, area: "leo", attrs: { picture: "kids", ...next("sleep", "21"), schedule: SCHED, levels: { ...LEVELS, home: 21.5 } } },
  { id: "living", name: "Living room", prefix: "living_room", current: 20.8, target: 21, preset: "home", trend: -1, demand: false, heating: false, area: "living", humidity: 47, wall: 63,
    climates: ["climate.living_room_trv_left", "climate.living_room_trv_right"],
    devices: [["climate.living_room_trv_left", "thermostat"], ["climate.living_room_trv_right", "thermostat"], ["sensor.living_room_temperature", "temperature"], ["sensor.living_room_humidity", "humidity"], ["binary_sensor.living_room_window", "window"]],
    attrs: { picture: "living", ...next("sleep", "23"), schedule: SCHED, levels: LEVELS, time_to_target: null } },
  { id: "office", name: "Office", current: 18.4, target: 7, preset: null, state: "window_open", reasonKey: "window_open", reasonParams: {}, window: true, trend: -1, demand: false, heating: false, area: "office",
    attrs: { picture: "office", ...next("sleep", "22"), schedule: SCHED, preset: null } },
];
const EXTRA = [
  ["climate.living_room_trv_left", "heat", { friendly_name: "Living room TRV left", current_temperature: 20.8, temperature: 21, hvac_action: "idle" }],
  ["climate.living_room_trv_right", "heat", { friendly_name: "Living room TRV right", current_temperature: 20.9, temperature: 21, hvac_action: "idle" }],
  ["sensor.living_room_temperature", "20.8", { friendly_name: "Living room Temperature", unit_of_measurement: "°C", device_class: "temperature" }],
  ["sensor.living_room_humidity", "47", { friendly_name: "Living room Humidity", unit_of_measurement: "%", device_class: "humidity" }],
  ["binary_sensor.living_room_window", "off", { friendly_name: "Living room Window", device_class: "window" }],
  ["person.mark", "home", { friendly_name: "Mark" }],
  ["person.anna", "nearby", { friendly_name: "Anna" }],
  ["person.leo", "home", { friendly_name: "Leo" }],
];
const AREAS = Object.fromEntries([["bath", "first"], ["bed", "first"], ["guest", "first"], ["leo", "first"], ["kitchen", "ground"], ["living", "ground"], ["office", "ground"]]
  .map(([a, f]) => [a, { area_id: a, floor_id: f }]));
const FLOORS = { ground: { floor_id: "ground", name: "Ground floor", level: 0 }, first: { floor_id: "first", name: "First floor", level: 1 } };
const HOUSE = { now: NOW, rooms: ROOMS, extra: EXTRA, areas: AREAS, floors: FLOORS, outdoor: 2.8, display: { room_light: true } };
// The states as Home Assistant shows them (the English names of the integration).
const EN = JSON.parse(fs.readFileSync(path.join(REPO, "custom_components", "advanced_climate", "translations", "en.json"), "utf8"));
const STATE_NAMES = {};
for (const platform of Object.values(EN.entity || {})) for (const ent of Object.values(platform)) Object.assign(STATE_NAMES, ent.state || {}, STATE_NAMES);

// The house as the pictures show it: three people, the heating time of the day.
function dress(hass, names) {
  hass.formatEntityState = (st, value) => { const v = value ?? st.state; return names[v] ?? v; };
  const pres = Object.values(hass.states).find((s) => s.attributes.advanced_climate_house);
  pres.attributes.persons = { "person.mark": "home", "person.anna": "nearby", "person.leo": "home" };
  // The bathroom has no child lock (its radiator has none).
  delete hass.states["switch.bathroom_child_lock"];
  const ws = hass.callWS;
  // The history of a room: its target by the schedule, the temperature following it
  // (warming 2°/h while it heats, cooling 0.4°/h), the heating, a mild winter outside.
  const level = { sleep: 18.5, home: 21, eco: 18 };
  const plan = [[0, "sleep"], [6, "home"], [8.5, "eco"], [17, "home"], [23, "sleep"]];
  const hourOf = (t) => { const d = new Date(t); return d.getHours() + d.getMinutes() / 60; };
  const targetAt = (t) => { const h = hourOf(t); let p = "sleep"; for (const [from, lv] of plan) if (h >= from) p = lv; return [level[p], p]; };
  const history = (start, end, ids) => {
    const step = 5 * 60e3, out = {};
    const temp = [], heat = [], target = [], outdoor = [];
    let cur = 19.2, on = false, last = null;
    for (let t = start - 24 * 3600e3; t <= end; t += step) {
      const [tg, preset] = targetAt(t);
      on = cur < tg - 0.2 ? true : cur > tg + 0.1 ? false : on;
      cur += (on ? 2 : -0.4) * step / 3600e3 * (on ? Math.max(0.3, (tg + 1 - cur) / 2) : 1);
      if (t < start) continue;
      temp.push({ s: cur.toFixed(1), lu: t / 1000 });
      heat.push({ s: on ? "on" : "off", a: { heating: on }, lu: t / 1000 });
      if (preset !== last) { target.push({ s: String(tg), a: { preset }, lu: t / 1000 }); last = preset; }
      outdoor.push({ s: "2.8", a: { latest: +(2.8 + 2.5 * Math.sin((hourOf(t) - 9) / 24 * 2 * Math.PI)).toFixed(1) }, lu: t / 1000 });
    }
    for (const id of ids) {
      if (id.endsWith("_room_temperature")) out[id] = temp;
      else if (id.endsWith("_target_temperature")) out[id] = target;
      else if (id.endsWith("_heat_demand")) out[id] = heat;
      else if (id.endsWith("_outdoor_average")) out[id] = outdoor;
    }
    return out;
  };
  hass.callWS = async (msg) => {
    if (msg.type === "recorder/statistic_during_period") return { change: msg.statistic_id.includes("home_") ? 8.25 : 2.08 };
    if (msg.type === "history/history_during_period") return history(Date.parse(msg.start_time), Date.parse(msg.end_time || new Date().toISOString()), msg.entity_ids);
    return ws(msg);
  };
  return hass;
}

const PICTURES = [
  // [name, width, dark, what: "card" | "panel", config, act]
  ["card-hero", 532, true, "card", { collapsed: true }, async (p) => { await click(p, '[data-action="fold"][data-key="room-living"]'); }],
  ["card-light", 532, false, "card", { show_house: false, rooms: ["sensor.bathroom_decision"] }, async (p) => { await click(p, '[data-key="quick-bath"]'); }],
  ["card-details", 532, true, "card", { show_house: false, rooms: ["sensor.living_room_decision"] }, async (p) => { await click(p, '[data-key="details-living"]'); }],
  ["phone-room", 390, true, "panel", { hash: "living", narrow: true, height: 844 }],
  ["panel-rooms", 1440, true, "panel", { hash: "living", group: "floor", height: 1000 }],
];

const click = (p, sel) => p.evaluate((s) => { const root = (window.card || window.panel).shadowRoot; const el = root.querySelector(s); if (!el) throw new Error("no " + s); el.click(); }, sel);

const DARK = { "--primary-background-color": "#111111", "--card-background-color": "#1c1c1c", "--primary-text-color": "#e1e1e1",
  "--secondary-text-color": "#9b9b9b", "--divider-color": "#333333", "--ha-card-background": "#111111",
  "--app-header-background-color": "#1c1c1c", "--app-header-text-color": "#e1e1e1" };

// Home Assistant's two elements: the icon (Material Design Icons) and the card.
const ELEMENTS = (icons) => {
  window.__iconNames = new Set();
  customElements.define("ha-icon", class extends HTMLElement {
    static get observedAttributes() { return ["icon"]; }
    connectedCallback() { this.style.cssText += ";display:inline-flex;width:var(--mdc-icon-size,24px);height:var(--mdc-icon-size,24px);vertical-align:middle"; this.draw(); }
    attributeChangedCallback() { this.draw(); }
    set icon(v) { this.setAttribute("icon", v); }
    get icon() { return this.getAttribute("icon"); }
    async draw() {
      const name = (this.getAttribute("icon") || "").replace(/^mdi:/, "");
      if (!name) return;
      window.__iconNames.add(name);
      let d = icons ? icons[name] : null;
      if (!icons) {
        window.__svg = window.__svg || {};
        window.__svg[name] = window.__svg[name] || fetch(`https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/${name}.svg`).then((r) => (r.ok ? r.text() : "")).catch(() => "");
        d = /<path[^>]* d="([^"]+)"/.exec(await window.__svg[name])?.[1];
      }
      this.innerHTML = d ? `<svg viewBox="0 0 24 24" width="100%" height="100%" aria-hidden="true"><path fill="currentColor" d="${d}"/></svg>` : "";
    }
  });
  customElements.define("ha-card", class extends HTMLElement {
    connectedCallback() { this.style.cssText += ";display:block;background:var(--ha-card-background,var(--card-background-color,#fff));border-radius:var(--ha-card-border-radius,12px)"; }
  });
};

module.exports = { NOW, HOUSE, STATE_NAMES, DARK, ELEMENTS, ICONS, dress };

if (require.main === module) (async () => {
  const srv = await start();
  const browser = await chromium.launch();
  const names = new Set();
  for (const [name, width, dark, what, config, act] of PICTURES) {
    if (only && !name.includes(only)) continue;
    const ctx = await browser.newContext({ viewport: { width, height: config.height || 900 }, deviceScaleFactor: 2, colorScheme: dark ? "dark" : "light",
      timezoneId: "Europe/Bucharest", locale: "en-GB", reducedMotion: "reduce" });
    await ctx.clock.setFixedTime(new Date(NOW));
    await ctx.addInitScript(ELEMENTS, ICONS);
    if (config.group) await ctx.addInitScript((g) => localStorage.setItem("shc-panel-group", g), config.group);
    const p = await ctx.newPage();
    await p.goto(srv.url + "/tests/card/page.html" + (config.hash ? `#${config.hash}` : ""));
    await p.evaluate(([vars, dark]) => {
      document.body.style.fontFamily = "Inter, Roboto, sans-serif";
      if (dark) { for (const [k, v] of Object.entries(vars)) document.body.style.setProperty(k, v); document.body.style.background = vars["--primary-background-color"]; }
    }, [DARK, dark]);
    await p.evaluate(([house, dress, what, config, dark, names]) => {
      const fn = new Function(`return (${dress})`)();
      const hass = fn(makeHass({ ...house, dark }), names);
      const host = document.getElementById("host");
      if (what === "panel") {
        host.innerHTML = ""; host.style.maxWidth = "none"; host.style.margin = "0";
        window.panel = document.createElement("shc-panel");
        panel.narrow = !!config.narrow; panel.hass = hass; host.appendChild(panel);
      } else {
        host.innerHTML = ""; host.style.margin = "20px";
        window.card = document.createElement("smart-heating-control-card");
        card.setConfig(config); host.appendChild(card); card.hass = hass;
      }
    }, [HOUSE, dress.toString(), what, config, dark, STATE_NAMES]);
    await p.waitForTimeout(400);
    if (act) await act(p);
    await p.waitForTimeout(800);
    for (const n of await p.evaluate(() => [...window.__iconNames])) names.add(n);
    if (!listIcons) {
      await p.screenshot({ path: path.join(OUT, `${name}.png`), fullPage: what === "card", animations: "disabled", caret: "hide" });
      console.log("wrote", name);
    }
    await ctx.close();
  }
  if (listIcons) console.log(JSON.stringify([...names].sort()));
  await browser.close();
  srv.close?.();
  process.exit(0);
})();
