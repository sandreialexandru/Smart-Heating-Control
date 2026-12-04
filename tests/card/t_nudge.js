// + / − beside the big dial of a room: when they show, what they send and when.
const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };
const services = (p) => p.evaluate(() => calls.service);
const R = [{ id: "r1", name: "Bedroom" }];
const count = (p) => p.evaluate(() => card.shadowRoot.querySelectorAll('[data-action="nudge"]').length);
const press = (p, dir) => p.evaluate((d) => card.shadowRoot.querySelector(`[data-action="nudge"][data-dir="${d}"]`).click(), dir);
const shown = (p) => p.evaluate(() => {
  const g = card.shadowRoot.querySelector(".hero .gauge");
  return { text: g.querySelector(".gsub").textContent.trim(), pulsing: g.classList.contains("nudging") };
});
const disabled = (p) => p.evaluate(() => Object.fromEntries([...card.shadowRoot.querySelectorAll('[data-action="nudge"]')].map((b) => [b.dataset.dir, b.disabled])));

test("+ / − beside the big dial of an open room only, not on compact rows or folded rooms", async (p) => {
  await mount(p, {}, { rooms: R });
  eq(await count(p), 2, "open room");
  await mount(p, { compact: true }, { rooms: R });
  eq(await count(p), 0, "compact");
  await mount(p, { collapsed: true }, { rooms: R });
  eq(await count(p), 0, "folded");
});

test("+ / − turned off in the card settings: the dial as before", async (p) => {
  await mount(p, { show_target_buttons: false }, { rooms: R });
  eq(await count(p), 0, "off");
  ok(await p.evaluate(() => !card.shadowRoot.querySelector(".gwrap")), "no box around the dial");
});

test("+ / − not shown while a rule holds the room (no heat, frost protection), shown otherwise", async (p) => {
  for (const state of ["window_open", "other_heat", "pause", "mode_off", "summer", "out_of_season", "outdoor_cutoff", "frost_protection"]) {
    await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", state }] });
    eq(await count(p), 0, state);
  }
  for (const state of ["schedule", "optimal_start", "optimal_stop", "manual_override", "house_away", "maximum_temperature"]) {
    await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", state }] });
    eq(await count(p), 2, state);
  }
});

test("presses move the target at once by 0.1; one manual change 2 s after the last press", async (p) => {
  await mount(p, {}, { rooms: R });
  for (let i = 0; i < 3; i++) await press(p, "up");
  await p.waitForTimeout(100);
  const s = await shown(p);
  ok(s.text.includes("21.3") && s.pulsing, JSON.stringify(s));
  await p.waitForTimeout(1500);
  await press(p, "up"); // the wait starts again
  await p.waitForTimeout(1500);
  eq((await services(p)).length, 0, "nothing sent while pressing");
  await p.waitForTimeout(800);
  eq(await services(p), [{ domain: "advanced_climate", service: "set_override", data: { room: "r1", temperature: 21.4 } }], "one call");
});

test("− lowers; + then − back to the target sends nothing", async (p) => {
  await mount(p, {}, { rooms: R });
  await press(p, "down"); await p.waitForTimeout(50);
  ok((await shown(p)).text.includes("20.9"), "lowered");
  await press(p, "up"); await p.waitForTimeout(2300);
  eq((await services(p)).length, 0, "no call");
  const s = await shown(p);
  ok(s.text.includes("21.0") && !s.pulsing, JSON.stringify(s));
});

test("at a limit of the room its button is dimmed, the other one works", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", target: 25 }] });
  eq(await disabled(p), { down: false, up: true }, "at the maximum");
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", target: 7 }] });
  eq(await disabled(p), { down: true, up: false }, "at the frost protection");
  // One step under the maximum: + reaches it and dims.
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", target: 24.9 }] });
  await press(p, "up"); await p.waitForTimeout(50);
  eq(await disabled(p), { down: false, up: true }, "reached");
});

test("the child lock (for the devices) does not stop + / − (the card changes the room as For a while does)", async (p) => {
  await mount(p, {}, { rooms: R, extra: [["switch.bedroom_child_lock", "on"]] });
  eq(await disabled(p), { down: false, up: false }, "both work");
});

test("a held press repeats the step; letting go stops it, and its click adds nothing", async (p) => {
  await mount(p, {}, { rooms: R });
  const box = await p.evaluate(() => { const r = card.shadowRoot.querySelector('[data-action="nudge"][data-dir="up"]').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; });
  await p.mouse.move(box[0], box[1]);
  await p.mouse.down();
  await p.waitForTimeout(1000);
  await p.mouse.up();
  const after = Number((await shown(p)).text.match(/\d+(\.\d+)?/)[0]);
  ok(after >= 21.3, `held for 1 s: ${after}`);
  await p.waitForTimeout(400);
  eq(Number((await shown(p)).text.match(/\d+(\.\d+)?/)[0]), after, "stopped, the click added nothing");
  await p.waitForTimeout(2000);
  eq((await services(p)).map((s) => s.data.temperature), [after], "one call with the value held to");
});

test("a held press that turns into a scroll (pointercancel) changes nothing", async (p) => {
  await mount(p, {}, { rooms: R });
  await p.evaluate(() => {
    const b = card.shadowRoot.querySelector('[data-action="nudge"][data-dir="up"]');
    b.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true, composed: true, pointerType: "touch" }));
    b.dispatchEvent(new PointerEvent("pointercancel", { bubbles: true, composed: true, pointerType: "touch" }));
  });
  await p.waitForTimeout(900);
  const s = await shown(p);
  ok(s.text.includes("21.0") && !s.pulsing, JSON.stringify(s));
});

test("the value pulses while Home Assistant updates the card, and stops when the target comes back", async (p) => {
  await mount(p, {}, { rooms: R });
  await press(p, "up"); await p.waitForTimeout(50);
  await p.evaluate(() => { card.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom", current: 20.3 }], tick: 1 }); });
  await p.waitForTimeout(100);
  let s = await shown(p);
  ok(s.text.includes("21.1") && s.pulsing, "kept over an update: " + JSON.stringify(s));
  await p.waitForTimeout(2200);
  eq((await services(p)).length, 1, "sent");
  ok((await shown(p)).pulsing, "still waiting for it to come back");
  await p.evaluate(() => { card.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom", target: 21.1, state: "manual_override" }], tick: 2 }); });
  await p.waitForTimeout(100);
  s = await shown(p);
  ok(s.text.includes("21.1") && !s.pulsing, "applied: " + JSON.stringify(s));
});

test("a call that fails: the target goes back and the error shows under the dial", async (p) => {
  await mount(p, {}, { rooms: R, serviceFails: true });
  await press(p, "up"); await p.waitForTimeout(2300);
  const s = await shown(p);
  ok(s.text.includes("21.0") && !s.pulsing, JSON.stringify(s));
  ok(await p.evaluate(() => !!card.shadowRoot.querySelector(".hero + .error")), "error shown");
  await press(p, "up"); await p.waitForTimeout(50);
  ok(await p.evaluate(() => !card.shadowRoot.querySelector(".hero + .error")), "a new press clears it");
});

test("the buttons have a 44 px place to press and labels for screen readers", async (p) => {
  await mount(p, {}, { rooms: R });
  const b = await p.evaluate(() => [...card.shadowRoot.querySelectorAll('[data-action="nudge"]')].map((x) => {
    const r = x.getBoundingClientRect(); return [x.dataset.dir, Math.round(r.width), Math.round(r.height), x.getAttribute("aria-label")];
  }));
  eq(b, [["down", 44, 44, "Lower the target"], ["up", 44, 44, "Raise the target"]], "size and labels");
});

test("panel: the open room has + / − too", async (p) => {
  await p.evaluate((h) => mountPanel(h), { rooms: R }); await p.waitForTimeout(300);
  const n = await p.evaluate(() => panel.shadowRoot.querySelectorAll('[data-action="nudge"]').length);
  eq(n, 2, "in the panel");
});
