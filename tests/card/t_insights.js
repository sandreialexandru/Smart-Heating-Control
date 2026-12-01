// How the optimal start got to the level, in the room (early, late, reached late).
const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };
const H = 3600e3;
const now = () => Date.now();
const nowText = (p) => p.evaluate(() => card.shadowRoot.querySelector(".chip.line").innerText);

test("optimal start: early, with a tick, the time it got there and how early", async (p) => {
  const at = new Date(now() + 0.5 * H).toISOString();
  const reached = new Date(now() - 0.2 * H).toISOString();
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", state: "optimal_start", current: 21, target: 21, preheat: { state: "early", at, reached, preset: "home", target: 21 } }] });
  const r = await p.evaluate(() => {
    const el = card.shadowRoot.querySelector(".csub.preheat");
    return el ? { ok: el.classList.contains("ok"), tick: !!el.querySelector("ha-icon"), text: el.innerText } : null;
  });
  ok(r && r.ok && r.tick, JSON.stringify(r));
  ok(/21\.0° at .+, 42 min early/.test(r.text), r.text);
});

test("optimal start: late while it heats, beside the time to the target; then reached late, plain", async (p) => {
  const at = new Date(now() - 0.25 * H).toISOString();
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 20.2, target: 21, preheat: { state: "late", at, reached: null, preset: "home", target: 21 } }] });
  ok((await nowText(p)).includes("~35 min · late"), await nowText(p));
  ok(await p.evaluate(() => !card.shadowRoot.querySelector(".csub.preheat")), "no line yet");
  const reached = new Date(now() - 0.05 * H).toISOString();
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 21, target: 21, preheat: { state: "reached_late", at, reached, preset: "home", target: 21 } }] });
  const r = await p.evaluate(() => {
    const el = card.shadowRoot.querySelector(".csub.preheat");
    return { ok: el.classList.contains("ok"), tick: !!el.querySelector("ha-icon"), text: el.innerText };
  });
  ok(!r.ok && !r.tick, "plain: " + JSON.stringify(r));
  ok(/21\.0° at .+, 12 min late/.test(r.text), r.text);
});

test("optimal start: nothing without one", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  ok(await p.evaluate(() => !card.shadowRoot.querySelector(".csub.preheat")), "none");
  ok(!(await nowText(p)).includes("late"), await nowText(p));
});

test("the same cold: hours per degree between the targets and outside, the last whole period against the one before", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  const r = await p.evaluate(() => {
    const m = (pairs) => new Map(pairs.map(([t, mean]) => [t, { mean, min: null, max: null }]));
    const total = [[0, 10], [864e5, 12], [2 * 864e5, 5]]; // the last one: the day now, not whole
    const outdoor = m([[0, 4], [864e5, 3], [2 * 864e5, 2]]);
    const targets = [m([[0, 21], [864e5, 21]]), m([[0, 20], [864e5, 22]])];
    const div = document.createElement("div");
    div.innerHTML = card._statsWeather(total, outdoor, targets, "day", null);
    const p0 = div.firstElementChild;
    // 12 h / (21.5 − 3) = 0.65 h/° against 10 h / (20.5 − 4) = 0.61 h/°: +7 %.
    const chosenFirst = card._statsWeather(total, outdoor, targets, "day", 0);
    const warm = card._statsWeather(total, m([[0, 25], [864e5, 3]]), targets, "day", null);
    return { text: p0?.innerText, tip: p0?.title, less: p0?.classList.contains("less"), chosenFirst, warm };
  });
  ok(/: \+7% against /.test(r.text), r.text);
  ok(r.tip.includes("0.65 h/° against 0.61 h/°"), r.tip);
  eq(r.less, false, "more heating: not green");
  eq(r.chosenFirst, "", "the first period has none before it");
  eq(r.warm, "", "outside warmer than the targets: no comparison");
});

// ---------------------------------------------------------------- another device heats the room
test("other heat: Now says it, a chip under it names the device with its mode and target, the arc grey, the device listed", async (p) => {
  await mount(p, {}, {
    rooms: [{ id: "r1", name: "Bedroom", state: "other_heat", reasonKey: "other_heat", reasonParams: { entity: "climate.split" }, heating: false, demand: false, target: 7, devices: [["climate.split", "other_heat"]] }],
    extra: [["climate.split", "heat", { friendly_name: "Haier Office", hvac_action: "heating", temperature: 22 }]],
  });
  const r = await p.evaluate(() => {
    const sr = card.shadowRoot;
    const g = sr.querySelector(".hero .gauge");
    const chip = sr.querySelector(".chip.soft.heat");
    return {
      now: sr.querySelector(".chip.line .cval")?.innerText || "",
      chip: chip?.innerText || "",
      icon: chip?.querySelector("ha-icon")?.getAttribute("icon"),
      opens: chip?.getAttribute("data-action") === "more" && chip?.getAttribute("data-entity") === "climate.split",
      blocked: g.classList.contains("blocked"),
    };
  });
  eq(r.now, "Heated by another device", "Now without the name");
  ok(/^Haier Office · heat · 22\.0°$/.test(r.chip), r.chip);
  eq(r.icon, "mdi:heat-wave", "a neutral heat icon");
  ok(r.opens && r.blocked, JSON.stringify(r));
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="details-r1"]').click());
  await p.waitForTimeout(150);
  const rows = await p.evaluate(() => [...card.shadowRoot.querySelectorAll(".details.devices .dev")].map((el) => [el.innerText.replace(/\s+/g, " ").trim(), el.querySelector("ha-icon").getAttribute("icon")]));
  ok(rows.length === 1 && /^Haier Office Other heat \S/.test(rows[0][0]) && rows[0][1] === "mdi:heat-wave", JSON.stringify(rows));
});

test("other heat: its own icon when one was set on it, in Now and Details", async (p) => {
  await mount(p, {}, {
    rooms: [{ id: "r1", name: "Bedroom", state: "other_heat", reasonKey: "other_heat", reasonParams: { entity: "climate.stove" }, heating: false, demand: false, target: 7, devices: [["climate.stove", "other_heat"]] }],
    extra: [["climate.stove", "heat", { friendly_name: "Pellet stove", icon: "mdi:fireplace" }]],
  });
  eq(await p.evaluate(() => card.shadowRoot.querySelector(".chip.soft.heat ha-icon").getAttribute("icon")), "mdi:fireplace", "Now");
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="details-r1"]').click());
  await p.waitForTimeout(150);
  eq(await p.evaluate(() => card.shadowRoot.querySelector(".details.devices .dev ha-icon").getAttribute("icon")), "mdi:fireplace", "Details");
});

test("other heat: no chip for another rule", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  eq(await p.evaluate(() => card.shadowRoot.querySelectorAll(".chip.soft.heat").length), 0, "none");
});

test("levels: only the ones the room can get, and the nearby temperature", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", attrs: { used_levels: ["home", "sleep", "eco", "away"] } }] });
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="levels-r1"]').click());
  await p.waitForTimeout(150);
  const shown = await p.evaluate(() => [...card.shadowRoot.querySelectorAll(".numfield.level input")].map((i) => i.dataset.entity.replace(/^.*_level_/, "")));
  eq(shown.join(","), "home,eco,away,sleep,nearby", "comfort and activity hidden");
});

test("levels: all of them without the list (an older integration)", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="levels-r1"]').click());
  await p.waitForTimeout(150);
  eq(await p.evaluate(() => card.shadowRoot.querySelectorAll(".numfield.level input").length), 7, "all seven");
});

test("other heat: its icon on the folded room and on the compact tile", async (p) => {
  const rooms = [{ id: "r1", name: "Bedroom", state: "other_heat", reasonKey: "other_heat", reasonParams: { entity: "climate.split" }, heating: false, demand: false, target: 7, devices: [["climate.split", "other_heat"]] }];
  const extra = [["climate.split", "heat", { friendly_name: "Haier Office", hvac_action: "heating", temperature: 22 }]];
  await mount(p, { collapsed: true }, { rooms, extra });
  const folded = await p.evaluate(() => { const i = card.shadowRoot.querySelector(".cicon.hot"); return i && [i.title, i.querySelector("ha-icon").getAttribute("icon")]; });
  ok(folded && /Haier Office/.test(folded[0]) && folded[1] === "mdi:heat-wave", JSON.stringify(folded));
  await mount(p, { compact: true }, { rooms, extra });
  const tile = await p.evaluate(() => { const i = card.shadowRoot.querySelector(".tile .tstat.hot"); return i && i.querySelector("ha-icon").getAttribute("icon"); });
  eq(tile, "mdi:heat-wave", "tile");
  await mount(p, { compact: true }, { rooms: [{ id: "r1", name: "Bedroom" }] });
  eq(await p.evaluate(() => card.shadowRoot.querySelectorAll(".tstat.hot").length), 0, "not for another rule");
});

test("British English: holiday for vacation, the rest in English", async (p) => {
  await mount(p, {}, { lang: "en-GB" });
  const text = await p.evaluate(() => card.shadowRoot.innerHTML);
  ok(/Holiday/.test(text) && !/Vacation/.test(text), "holiday");
  ok(/Bedroom/.test(text) && /Heating|heating/.test(text), "English otherwise");
  await mount(p, {}, { lang: "en-US" });
  ok(/Vacation/.test(await p.evaluate(() => card.shadowRoot.innerHTML)), "American English keeps vacation");
});

test("display: the card house follows the options of the house", async (p) => {
  await mount(p, {}, { mode: "off", pause: true, display: { modes: [], people: false, values: false, buttons: [] } });
  const got = await p.evaluate(() => {
    const sr = card.shadowRoot;
    return {
      modes: [...sr.querySelectorAll(".house .seg")].map((b) => b.dataset.option).join(","),
      hidden: sr.querySelectorAll(".house .stats, .house .who").length,
      buttons: [...sr.querySelectorAll(".house .abtn span")].map((s) => s.textContent).join(","),
    };
  });
  eq(got.modes, "auto,off", "Auto and the active mode");
  eq(got.hidden, 0, "no values, no people");
  eq(got.buttons, "Pause", "only the pause that is on");
});

test("next now: the button while the room follows its schedule, back to it after", async (p) => {
  const at = new Date(Date.now() + 3600e3).toISOString();
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", attrs: { can_advance: true, next_change: at, next_preset: "sleep" } }] });
  const btn = await p.evaluate(() => { const b = card.shadowRoot.querySelector('[data-action="advance"]'); return b && [b.dataset.cancel || "", b.title]; });
  ok(btn && btn[0] === "" && /Next now: Sleep/i.test(btn[1]), JSON.stringify(btn));
  await p.evaluate(() => card.shadowRoot.querySelector('[data-action="advance"]').click());
  await p.waitForTimeout(100);
  const call = await p.evaluate(() => (window.calls?.service || []).find((c) => c.service === "advance_schedule"));
  ok(call && call.data.room === "r1" && call.data.cancel === false, JSON.stringify(call));

  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", attrs: { can_advance: false, advance: { until: at, preset: "sleep" } } }] });
  const back = await p.evaluate(() => { const b = card.shadowRoot.querySelector('[data-action="advance"][data-cancel="1"]'); return b && [b.textContent.trim(), b.classList.contains("on"), b.title]; });
  eq(JSON.stringify(back.slice(0, 2)), JSON.stringify(["Next", true]), "the same button, on");
  ok(/press to go back to the schedule/.test(back[2]), back[2]);
  const labels = await p.evaluate(() => [...card.shadowRoot.querySelectorAll(".sbtn span")].map((s) => s.textContent));
  eq(labels.filter((l) => l === "Schedule").length, 1, "one Schedule button (the editor)");
  ok(/moved on from/.test(await p.evaluate(() => card.shadowRoot.innerHTML)), "the reason says it");

  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  eq(await p.evaluate(() => card.shadowRoot.querySelectorAll('[data-action="advance"]').length), 0, "not without it");
});

test("used by: the reason and the people in the details", async (p) => {
  const rooms = [{ id: "r1", name: "Office", state: "room_users", reasonKey: "room_users_away", target: 12, devices: [["person.ioana", "user"]] }];
  const extra = [["person.ioana", "not_home", { friendly_name: "Ioana" }]];
  await mount(p, {}, { rooms, extra });
  ok(/Nobody who uses the room is home/.test(await p.evaluate(() => card.shadowRoot.innerHTML)), "reason");
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="details-r1"]').click());
  await p.waitForTimeout(150);
  const row = await p.evaluate(() => { const r = [...card.shadowRoot.querySelectorAll(".dev")].find((x) => /Ioana/.test(x.textContent)); return r && [r.querySelector("ha-icon").getAttribute("icon"), r.querySelector("small").textContent]; });
  eq(JSON.stringify(row), JSON.stringify(["mdi:account", "Uses the room"]), "details row");
});

test("schedule gap: the alert names the coming dates", async (p) => {
  const alerts = [{ code: "schedule_gap", category: "warning", params: { days: ["mon"], dates: ["2026-12-14"] }, message: "x" }];
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", attrs: { alerts } }] });
  const text = await p.evaluate(() => card._alertText({ code: "schedule_gap", params: { days: ["mon"], dates: ["2026-12-14"] } }));
  ok(/Monday, December 14/.test(text), text);
});

test("plain radiators: a relay room without a relay shows and opens its details", async (p) => {
  const rooms = [{ id: "r1", name: "Living", heating: true, demand: false, devices: [["sensor.living", "temperature"]], attrs: { source: "switch" } }];
  await mount(p, {}, { rooms });
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="details-r1"]').click());
  await p.waitForTimeout(150);
  const html = await p.evaluate(() => card.shadowRoot.innerHTML);
  ok(/Living/.test(html) && !/undefined|NaN/.test(html), "renders");
});
