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
