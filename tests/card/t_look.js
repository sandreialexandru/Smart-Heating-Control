// The look: the relief of the blocks, the glow of the arc, the values of the house
// lined up, and the house of the panel folded on a phone (More / Less).
const H = 3600e3;
const ROOMS = [
  { id: "r1", name: "Bedroom", heating: true, area: "bed" },
  { id: "r2", name: "Office", demand: false, heating: false, area: "bed" },
  { id: "r3", name: "Living", area: "living" },
];
const AREAS = { bed: { area_id: "bed", floor_id: "up" }, living: { area_id: "living", floor_id: "ground" } };
const FLOORS = { up: { floor_id: "up", name: "First floor", level: 1 }, ground: { floor_id: "ground", name: "Ground floor", level: 0 } };
const PHONE = { viewport: { width: 390, height: 844 } };
const open = async (p, opts, narrow = true) => {
  await p.evaluate(([o, n]) => mountPanel(o, { narrow: n }), [opts, narrow]);
  await p.waitForTimeout(200);
};
const inPanel = (p, fn, arg) => p.evaluate(([src, a]) => new Function("sr", "a", `return (${src})(sr, a)`)(panel.shadowRoot, a), [fn.toString(), arg]);
const tap = async (p, sel) => {
  await inPanel(p, (sr, s) => sr.querySelector(s).click(), sel);
  await p.waitForTimeout(100);
};
const house = (p) =>
  inPanel(p, (sr) => {
    const seen = (sel) => !!sr.querySelector(sel)?.checkVisibility();
    const more = sr.querySelector(".hmore");
    return more && { word: more.querySelector(".hword").innerText, open: more.getAttribute("aria-expanded"), line: more.querySelector(".hsum").innerText.trim(),
      modes: seen(".house .segmented"), values: seen(".house .stats"), buttons: seen(".house .hactions"), people: seen(".htitle-row .avatars") };
  });

test("phone: the house folded, with its mode and people; More shows the rest and is kept", async (p) => {
  await open(p, { rooms: ROOMS });
  const closed = await house(p);
  eq([closed.word, closed.open], ["More", "false"], "folded at first");
  eq([closed.modes, closed.people, closed.values, closed.buttons], [true, true, false, false], "the mode and the people, not the values and the buttons");
  eq(closed.line, "5.0° outside · heated 1 h 30 min today", "the values in a line");
  const top = await inPanel(p, (sr) => sr.querySelector(".pside .block.room").getBoundingClientRect().bottom);
  ok(top < 500, "the first room is high on the screen: " + top);
  await tap(p, ".hmore");
  const opened = await house(p);
  eq([opened.word, opened.open, opened.line], ["Less", "true", ""], "opened");
  eq([opened.values, opened.buttons, opened.people], [true, true, false], "everything, the people with their names");
  // Kept for the next time; Less folds it again.
  await open(p, { rooms: ROOMS });
  eq((await house(p)).word, "Less", "kept open");
  await tap(p, ".hmore");
  await open(p, { rooms: ROOMS });
  eq((await house(p)).word, "More", "kept folded");
}, PHONE);

test("phone: a pause, the guests and a set vacation are seen while the house is folded", async (p) => {
  const at = (ms) => new Date(Date.now() + ms).toISOString();
  await open(p, { rooms: ROOMS, pause: true, guest: true, extra: [["datetime.home_vacation_start", at(24 * H)], ["datetime.home_vacation_end", at(72 * H)]] });
  eq(await inPanel(p, (sr) => sr.querySelectorAll(".phouse .banner").length), 2, "the bands of the pause and the guests");
  eq(await inPanel(p, (sr) => !!sr.querySelector(".hmore .hvac")?.checkVisibility()), true, "the vacation in the line");
  // Its dates, opened, fold with the house.
  await tap(p, ".hmore"); await tap(p, '[data-key="vac-e1"]');
  eq(await inPanel(p, (sr) => !!sr.querySelector(".house .panel")), true, "the dates open");
  await tap(p, ".hmore");
  eq([(await house(p)).word, await inPanel(p, (sr) => !!sr.querySelector(".house .panel"))], ["More", false], "folded together");
}, PHONE);

test("phone: the source and the scenarios stay; nothing to fold, no More; a wide panel and the card have none", async (p) => {
  await open(p, { rooms: ROOMS, scenarios: ["Holidays"], source: { state: "primary", options: ["primary", "secondary"], active: "primary" } });
  eq(await inPanel(p, (sr) => [...sr.querySelectorAll(".house .scenarios")].filter((s) => s.checkVisibility()).length), 2, "both shown");
  await open(p, { rooms: ROOMS, display: { modes: [], people: false, values: false, buttons: [] } });
  eq(await inPanel(p, (sr) => !!sr.querySelector(".hmore")), false, "only the mode: nothing behind More");
  await open(p, { rooms: ROOMS }, false);
  eq(await inPanel(p, (sr) => !!sr.querySelector(".hmore")), false, "wide");
  await p.evaluate((o) => mount({}, o), { rooms: ROOMS });
  eq(await p.evaluate(() => [!!card.shadowRoot.querySelector(".hmore"), card.shadowRoot.querySelector(".hactions").checkVisibility()]), [false, true], "the card as before");
}, PHONE);

test("phone: the grouping in the title of the list; on the other tabs next to the tabs", async (p) => {
  await p.evaluate(() => localStorage.removeItem("shc-panel-group"));
  await open(p, { rooms: ROOMS, areas: AREAS, floors: FLOORS });
  const where = () => inPanel(p, (sr) => [sr.querySelectorAll(".pside .pgroup").length, sr.querySelectorAll(".ptabs .pgroup").length]);
  eq(await where(), [1, 0], "in the list");
  await inPanel(p, (sr) => { const s = sr.querySelector(".pgroup"); s.value = "floor"; s.dispatchEvent(new Event("change", { bubbles: true, composed: true })); });
  await p.waitForTimeout(100);
  eq(await inPanel(p, (sr) => [...sr.querySelectorAll(".pside .gname")].map((g) => g.textContent)), ["Ground floor", "First floor"], "grouped");
  await tap(p, '[data-action="panel-tab"][data-option="week"]');
  eq(await inPanel(p, (sr) => [...sr.querySelectorAll(".ptabs .pgroup")].length), 1, "by the tabs");
  await p.evaluate(() => { localStorage.removeItem("shc-panel-group"); localStorage.removeItem("shc-panel-tab"); });
}, PHONE);

test("the house folded in every language: no wider than the phone, no text missing", async (p) => {
  for (const lang of await p.evaluate(() => Object.keys(TEXT))) {
    await open(p, { rooms: ROOMS, lang });
    const r = await inPanel(p, (sr) => ({ over: document.documentElement.scrollWidth - innerWidth, line: sr.querySelector(".hmore").innerText }));
    ok(r.over <= 0, `${lang}: ${r.over}px wider`);
    ok(!/[{}]|house_/.test(r.line), `${lang}: ${r.line}`);
  }
}, { viewport: { width: 340, height: 740 } });

test("the values of the house line up two by two", async (p) => {
  await p.evaluate((o) => mount({}, o), { rooms: ROOMS });
  const r = await p.evaluate(() => {
    const s = [...card.shadowRoot.querySelectorAll(".stats > *")];
    const at = (n, sel) => { const b = n.querySelector(sel).getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top)]; };
    return { left: [at(s[1], ".v")[0], at(s[3], ".v")[0]], top: [at(s[2], ".v")[1], at(s[3], ".v")[1]] };
  });
  ok(Math.abs(r.left[0] - r.left[1]) <= 1, "the heating time under the season: " + r.left);
  ok(Math.abs(r.top[0] - r.top[1]) <= 1, "beside the heat demand: " + r.top);
}, { viewport: { width: 375, height: 740 } });

test("the arc glows only while the room heats", async (p) => {
  await p.evaluate((o) => mount({}, o), { rooms: [ROOMS[0], ROOMS[1], { id: "r4", name: "Kid", heating: true, window: true, state: "window_open", reasonKey: "window_open" }] });
  const glow = await p.evaluate(() => [...card.shadowRoot.querySelectorAll(".gvalue")].map((g) => getComputedStyle(g).filter !== "none"));
  eq(glow, [true, false, false], "heating; not heating; a window open");
});

test("the relief follows the theme: light or dark", async (p) => {
  const shade = () => p.evaluate(() => [card.hasAttribute("light"), getComputedStyle(card.shadowRoot.querySelector(".block.room")).boxShadow !== "none"]);
  await p.evaluate((o) => mount({}, o), { rooms: ROOMS });
  eq(await shade(), [true, true], "light");
  await p.evaluate(() => { document.body.style.setProperty("--primary-background-color", "#111"); document.body.style.setProperty("--card-background-color", "#1c1c1c"); document.body.style.setProperty("--primary-text-color", "#e1e1e1"); });
  await p.evaluate((o) => mount({}, o), { rooms: ROOMS, dark: true });
  eq(await shade(), [false, true], "dark");
});

test("no card around the house, the rooms, an open room and the other tabs, on a phone and wide", async (p) => {
  const frames = () => inPanel(p, (sr) => [".phouse", ".pside", ".pmain"].map((q) => sr.querySelector(q)).filter((c) => c.checkVisibility()).map((c) => {
    const s = getComputedStyle(c);
    return [c.classList[0], s.paddingLeft, s.backgroundColor === "rgba(0, 0, 0, 0)", s.boxShadow];
  }));
  await open(p, { rooms: ROOMS });
  eq(await frames(), [["phouse", "0px", true, "none"], ["pside", "0px", true, "none"]], "the list");
  const at = await inPanel(p, (sr) => [...sr.querySelectorAll(".phouse > .block, .pside > .block")].map((b) => {
    const r = b.getBoundingClientRect();
    return [Math.round(r.left), Math.round(innerWidth - r.right), getComputedStyle(b).backgroundColor !== "rgba(0, 0, 0, 0)"];
  }));
  ok(at.length === 4 && at.every((x) => x[0] === 8 && x[1] === 8 && x[2]), "the house and the rooms line up, 8 px from the edges, on their own colour: " + JSON.stringify(at));
  await tap(p, '.pside .frow[data-key="room-r1"]');
  eq(await frames(), [["pmain", "0px", true, "none"]], "an open room");
  await p.evaluate(() => { location.hash = ""; });
  await open(p, { rooms: ROOMS }, false);
  // The list keeps room inside for the glow of its rooms, taken back by its margin.
  eq(await frames(), [["phouse", "0px", true, "none"], ["pside", "14px", true, "none"], ["pmain", "0px", true, "none"]], "wide");
  const left = await inPanel(p, (sr) => [".phouse > .block", ".pside > .block"].map((q) => Math.round(sr.querySelector(q).getBoundingClientRect().left)));
  eq(left[0], left[1], "the house and the list line up");
  for (const narrow of [true, false]) {
    await open(p, { rooms: ROOMS }, narrow);
    for (const tab of ["week", "stats", "history", "devices"]) {
      await tap(p, `[data-action="panel-tab"][data-option="${tab}"]`);
      const r = await inPanel(p, (sr) => { const s = getComputedStyle(sr.querySelector(".pextra")); return [s.paddingLeft, s.backgroundColor, s.boxShadow, sr.querySelectorAll(".pextra > .block").length > 0]; });
      eq(r, ["0px", "rgba(0, 0, 0, 0)", "none", true], `${tab}, narrow ${narrow}`);
    }
    await tap(p, '[data-action="panel-tab"][data-option="rooms"]');
  }
}, PHONE);

test("a folded room names its alert under its line: the most serious first, not the ones of the house", async (p) => {
  const al = (code, params = {}) => ({ code, params, message: `text of ${code}` });
  await p.evaluate((o) => mount({ collapsed: true }, o), { rooms: [
    { id: "r1", name: "A", alerts: [al("mold_risk", { surface: 82, humidity: 58 }), al("device_unavailable", { entity: "climate.a", minutes: 25 })] },
    { id: "r2", name: "B", alerts: [al("no_effect", { hours: 3, rise: 0.1, expected: 1.2 }), al("source_unavailable", { entity: "switch.boiler", minutes: 5 })] },
    { id: "r3", name: "C", alerts: [al("outdoor_unavailable", { entities: ["sensor.out"], minutes: 60 })] },
    { id: "r4", name: "D" },
    { id: "r5", name: "E", alerts: [al("something_new")] },
  ] });
  const rows = await p.evaluate(() => [...card.shadowRoot.querySelectorAll(".block.room.folded")].map((b) => {
    const f = b.querySelector(".falert");
    return [f && f.innerText.replace(/\s+/g, " ").trim(), !!f?.classList.contains("error"), !!b.querySelector(".freason").innerText.trim(), b.scrollWidth <= b.clientWidth];
  }));
  eq(rows, [["Device unavailable +1", true, true, true], ["Heating without effect", false, true, true], [null, false, true, true], [null, false, true, true], ["text of something_new", false, true, true]], "the lines");
}, PHONE);

test("a folded room says why it does not heat: its window, another device; else its level", async (p) => {
  const lines = () => p.evaluate(() => [...card.shadowRoot.querySelectorAll(".freason")].map((x) => x.innerText.trim()));
  await p.evaluate((o) => mount({ collapsed: true }, o), { rooms: [
    { id: "r1", name: "Office", target: 7, window: true, state: "window_open", reasonKey: "window_open", demand: false, heating: false, attrs: { preset: null } },
    { id: "r2", name: "Living", target: 7, state: "other_heat", reasonKey: "other_heat", demand: false, heating: false, attrs: { preset: null } },
    { id: "r3", name: "Bedroom", demand: false, heating: false },
  ] });
  const [plain, other, window] = await lines(); // by name
  ok(/^window.open · 7\.0°$/i.test(window), window);
  ok(/^other.heat · 7\.0°$/i.test(other), other);
  ok(/^Home 21\.0° · Sleep at /.test(plain), plain);
});

test("optimal start: a folded room says when it is ready, with a bar; later when the model says so", async (p) => {
  const row = async (r) => {
    await p.evaluate(([o, h]) => {
      const iso = (m) => new Date(Date.now() + m * 60000).toISOString();
      const est = { kind: "optimal_start", at: iso(60), preset: "home", sent_as: "temperature", temperature: 21, minutes: 90, starts_at: iso(-30), started_at: iso(-30), learned: true };
      mount({ collapsed: true }, { rooms: [{ id: "r1", name: "Bedroom", current: 19, state: "optimal_start", reasonKey: "optimal_start", ...o, attrs: { next_estimate: est, ...h } }] });
    }, [r, r.attrs || {}]);
    return p.evaluate(() => {
      const hm = (m) => new Date(Date.now() + m * 60000).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
      const bar = card.shadowRoot.querySelector(".rbar > span");
      const text = card.shadowRoot.querySelector(".freason").innerText.trim();
      const min = (s) => { const [h, m] = s.split(":").map(Number); return h * 60 + m; };
      const at = /ready at (?:\w+ )?(\d\d:\d\d)/.exec(text)?.[1];
      return { text, bar: bar && parseInt(bar.style.width, 10), after: at ? (min(at) - min(hm(0)) + 1440) % 1440 : null };
    });
  };
  let r = await row({ attrs: { time_to_target: 40 } });
  ok(r.after >= 59 && r.after <= 61, "the time of the change, also when it gets there sooner: " + r.text);
  ok(r.bar >= 32 && r.bar <= 34, "30 of the 90 minutes passed: " + r.bar);
  r = await row({ attrs: { time_to_target: 100 } });
  ok(r.after >= 100 && r.after <= 106, "later than the change: " + r.text);
  r = await row({ learned: false, attrs: { time_to_target: 40, rate_learned: false } });
  ok(!/ready/.test(r.text) && r.bar === null, "not learned yet: " + r.text);
  r = await row({ state: "schedule", reasonKey: "schedule", attrs: { time_to_target: 40 } });
  ok(/~40 min/.test(r.text) && r.bar === null, "heating by the schedule, as before: " + r.text);
});

test("the number of the big dial follows its size on a phone", async (p) => {
  await p.evaluate((o) => mount({}, o), { rooms: [ROOMS[0]] });
  const [dial, size] = await p.evaluate(() => { const g = card.shadowRoot.querySelector(".hero .gauge"); return [g.getBoundingClientRect().width, parseFloat(getComputedStyle(g.querySelector(".gnum")).fontSize)]; });
  eq(Math.round(dial), 136, "the small one");
  ok(Math.abs(size - 136 * 0.26) < 0.2, "its number: " + size);
}, PHONE);

test("Details on a phone: a time or a unit never breaks from its number", async (p) => {
  await p.evaluate((o) => mount({}, o), { rooms: [ROOMS[0]] });
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="details-r1"]').click());
  await p.waitForTimeout(150);
  const r = await p.evaluate(() => ({ steps: [...card.shadowRoot.querySelectorAll(".lcurve-legend .step")].map((s) => s.getClientRects().length),
    state: card.shadowRoot.querySelector(".details .wide dd").textContent }));
  ok(r.steps.length === 3 && r.steps.every((n) => n === 1), "each step on one line: " + r.steps);
  ok(/0\.12\u00a0°C/.test(r.state), r.state);
}, PHONE);

test("chart: the outdoor band has its name, gone with its line", async (p) => {
  await p.evaluate((o) => mountPanel(o, { hash: "r1" }), { rooms: ROOMS });
  await p.waitForTimeout(400);
  const name = () => inPanel(p, (sr) => sr.querySelector(".hchart .oname, .oname")?.textContent ?? null);
  eq(await name(), "Outdoor", "named");
  await inPanel(p, (sr) => [...sr.querySelectorAll(".chart-card button, .prw-chart button")].find((b) => /Outdoor/.test(b.textContent)).click());
  await p.waitForTimeout(150);
  eq(await name(), null, "hidden from the legend");
}, { viewport: { width: 1300, height: 900 } });

test("details: how much the room warmed since it began to heat, only while it heats", async (p) => {
  const line = async (attrs, room = {}) => {
    await p.evaluate(([a, r]) => mount({}, { rooms: [{ id: "r1", name: "A", heating: true, demand: true, ...r, attrs: a }] }), [attrs, room]);
    await p.evaluate(() => { const f = card.shadowRoot.querySelector('[data-key="details-r1"]'); if (f) f.click(); });
    await p.waitForTimeout(150);
    return p.evaluate(() => {
      const row = [...card.shadowRoot.querySelectorAll("dt")].find((d) => d.innerText.trim() === "Heating");
      return row.parentElement.querySelector("dd small.sub")?.innerText ?? null;
    });
  };
  eq(await line({ current_temperature: 22.44, heating_from: 22.16 }), "+0.2° · from 22.2°", "warmer, of the values shown");
  eq(await line({ current_temperature: 20.0, heating_from: 20.0 }), "+0.0° · from 20.0°", "just started");
  eq(await line({ current_temperature: 19.8, heating_from: 20.0 }), "−0.2° · from 20.0°", "still falling");
  eq(await line({ current_temperature: 22.4 }), null, "not known (an older integration, no temperature at the start)");
  eq(await line({ current_temperature: 22.4, heating_from: 22.2 }, { heating: false }), null, "not heating");
}, PHONE);
