// The dial of a room (the target across the arc, the ring of now, hot while heating, a room
// that may not heat) and the motion after a drawing.
const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };
const update = async (p, hass) => { await p.evaluate((h) => { card.hass = makeHass(h); }, hass); await p.waitForTimeout(50); };
const target = (p, sel = ".hero .gauge") =>
  p.evaluate((s) => [...card.shadowRoot.querySelector(s).querySelectorAll(".gtarget")].map((g) => ({
    cls: g.getAttribute("class"),
    color: g.querySelectorAll("line")[1].style.stroke,
    shown: getComputedStyle(g.querySelectorAll("line")[1]).stroke,
    title: g.querySelector("title")?.textContent || "",
  })), sel);

test("arc: only the target across it, in the colour of its level, and the ring of now", async (p) => {
  // Fixture: the target home 21, six levels.
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  const t = await target(p);
  eq(t.length, 1, "one line: the target, no other level");
  eq(t[0].shown, "rgb(242, 169, 0)", "home colour (#f2a900)");
  ok(t[0].title.includes("21"), t[0].title);
  ok(await p.evaluate(() => !!card.shadowRoot.querySelector(".hero .gauge .gring")), "the ring of now");
});

test("theme: a --shc-level-* variable of the theme colours the level", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  await p.evaluate(() => { card.style.setProperty("--shc-level-home", "rgb(1, 2, 3)"); card.style.setProperty("--shc-heat-color", "rgb(4, 5, 6)"); });
  eq((await target(p))[0].shown, "rgb(1, 2, 3)", "home from the theme");
  eq(await p.evaluate(() => getComputedStyle(card.shadowRoot.querySelector("ha-card") || card).getPropertyValue("--ac-hot").trim()), "rgb(4, 5, 6)", "heat from the theme");
});

test("arc: a manual target in the colour of the text", async (p) => {
  const override = { temperature: 23, until: null, origin: "card", preset: null, applied: true };
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", target: 23, override, state: "manual_override" }] });
  eq((await target(p))[0].color, "var(--primary-text-color)", "manual");
});

test("arc: a small dial has the target and the ring too", async (p) => {
  await mount(p, { collapsed: true }, { rooms: [{ id: "r1", name: "Bedroom" }] });
  eq((await target(p, ".gauge")).length, 1, "the target");
  ok(await p.evaluate(() => !!card.shadowRoot.querySelector(".gauge .gring")), "the ring");
});

test("arc: the ring in the colour of heat while the room heats, a halo only on the big dial", async (p) => {
  const ring = (p) => p.evaluate(() => {
    const g = card.shadowRoot.querySelector(".gauge");
    return { hot: g.querySelector(".gring").classList.contains("hot"), halo: !!g.querySelector(".ghalo") };
  });
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 19, heating: true }] });
  eq(await ring(p), { hot: true, halo: true }, "heating");
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 19, heating: false, demand: false }] });
  eq(await ring(p), { hot: false, halo: false }, "not heating");
  await mount(p, { collapsed: true }, { rooms: [{ id: "r1", name: "Bedroom", current: 19, heating: true }] });
  eq(await ring(p), { hot: true, halo: false }, "a small dial: no halo");
  await mount(p, {}, { rooms: [{ id: "r1", name: "Living", window: true, state: "window_open", reasonKey: "window_open", heating: true }] });
  eq(await ring(p), { hot: false, halo: false }, "a room that may not heat");
});

test("arc: grey with the reason while the room may not heat (a window open)", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Living", window: true, state: "window_open", reasonKey: "window_open", demand: false, heating: false }] });
  const r = await p.evaluate(() => {
    const g = card.shadowRoot.querySelector(".hero .gauge");
    return { blocked: g.classList.contains("blocked"), why: g.querySelector(".gsub.why")?.textContent || "", label: g.getAttribute("aria-label") };
  });
  ok(r.blocked, "grey");
  ok(r.why.length > 0, "a reason under the number");
  ok(r.label.endsWith(r.why), r.label);
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  ok(await p.evaluate(() => !card.shadowRoot.querySelector(".hero .gauge.blocked .gsub.why")), "a room that heats: the target");
});

test("arc: before a change (the optimal start) the target line of the coming level is open", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", state: "optimal_start", preset: "comfort", target: 22, current: 19 }] });
  const t = (await target(p))[0];
  ok(t.cls.includes("next"), t.cls);
  eq(t.shown, "rgb(194, 37, 92)", "comfort (#c2255c)");
});

test("motion: a new temperature moves the arc, the ring and the number; nothing the first time", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 19 }] });
  const first = await p.evaluate(() => card.shadowRoot.querySelector(".hero .gvalue").getAnimations().length);
  eq(first, 0, "drawn, not moved");
  await update(p, { rooms: [{ id: "r1", name: "Bedroom", current: 20 }] });
  const r = await p.evaluate(() => {
    const g = card.shadowRoot.querySelector(".hero .gauge");
    return { arc: g.querySelector(".gvalue").getAnimations().length, ring: g.querySelector(".gnow").getAnimations().length };
  });
  ok(r.arc === 1 && r.ring === 1, JSON.stringify(r));
  await p.waitForTimeout(800);
  ok((await p.evaluate(() => card.shadowRoot.querySelector(".hero .gnum").textContent)).startsWith("20"), "the number ends on its value");
});

test("motion: none with reduced motion", async (p) => {
  await p.emulateMedia({ reducedMotion: "reduce" });
  try {
    await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 19 }] });
    await update(p, { rooms: [{ id: "r1", name: "Bedroom", current: 20 }] });
    eq(await p.evaluate(() => card.shadowRoot.querySelector(".hero .gvalue").getAnimations().length), 0, "still");
  } finally {
    await p.emulateMedia({ reducedMotion: "no-preference" });
  }
});

test("motion: a chart draws itself from the left when it opens, once", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="chart-r1"]').click());
  await p.waitForTimeout(150);
  const n = await p.evaluate(() => card.shadowRoot.querySelector(".hchart svg").getAnimations().length);
  eq(n, 1, "drawn in");
  await p.waitForTimeout(800);
  await update(p, { rooms: [{ id: "r1", name: "Bedroom", current: 20.4 }] });
  eq(await p.evaluate(() => card.shadowRoot.querySelector(".hchart svg").getAnimations().length), 0, "not again on an update");
});

// Buttons whose temporary state is on move their icon while it lasts; off, they are still.
const actAnims = (p) => p.evaluate(() => {
  const sr = card.shadowRoot;
  const anim = (sel) => { const i = sr.querySelector(sel + " ha-icon"); return i ? getComputedStyle(i).animationName : "missing"; };
  return {
    pause: anim('[data-entity="switch.home_pause"]'),
    guests: anim('[data-entity="switch.home_guest_mode"]'),
    vacation: anim('.abtn.blue'),
    back: anim('.sbtn.back'),
    next: anim('[data-action="advance"]'),
    lock: anim('[data-entity="switch.bedroom_child_lock"]'),
    automatic: anim('[data-entity="button.home_clear_overrides"]'),
  };
});

test("motion: the icons of Pause, Guests, Vacation, Next and Automatic move while their state is on", async (p) => {
  const at = new Date(Date.now() + 3 * 3600e3).toISOString();
  await mount(p, {}, {
    pause: true, guest: true,
    rooms: [{ id: "r1", name: "Bedroom", override: { until: at }, attrs: { can_advance: false, advance: { until: at, preset: "sleep" } } }],
    extra: [["datetime.home_vacation_start", at], ["switch.bedroom_child_lock", "on"]],
  });
  eq(await actAnims(p), { pause: "shc-breathe", guests: "shc-bob", vacation: "shc-drift", back: "shc-turn", next: "shc-forward", lock: "none", automatic: "none" }, "moving while on; the lock and Automatic of the house stay still");
});

test("motion: the same buttons are still while their state is off", async (p) => {
  const at = new Date(Date.now() + 3 * 3600e3).toISOString();
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", attrs: { can_advance: true, next_change: at, next_preset: "sleep" } }] });
  const r = await actAnims(p);
  eq([r.pause, r.guests, r.vacation, r.next, r.automatic], ["none", "none", "none", "none", "none"], "still");
  eq(r.back, "missing", "no Automatic button without a manual change");
});

test("motion: the active buttons are still with reduced motion", async (p) => {
  await p.emulateMedia({ reducedMotion: "reduce" });
  try {
    const at = new Date(Date.now() + 3 * 3600e3).toISOString();
    await mount(p, {}, { pause: true, guest: true, rooms: [{ id: "r1", name: "Bedroom", override: { until: at } }], extra: [["datetime.home_vacation_start", at]] });
    const r = await actAnims(p);
    eq([r.pause, r.guests, r.vacation, r.back], ["none", "none", "none", "none"], "still");
  } finally {
    await p.emulateMedia({ reducedMotion: "no-preference" });
  }
});
