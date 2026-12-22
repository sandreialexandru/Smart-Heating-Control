// The light in the corner of an open room (option show_room_light): cold or warm after its temperature.
const ON = { show_room_light: true };
const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };
const light = (p) => p.evaluate(() => {
  const l = card.shadowRoot.querySelector(".light");
  return l && Object.fromEntries([...l.children].map((x) => [x.className, Number(x.style.opacity)]));
});
// Fixture: the levels go from away 16 to comfort 22, so the middle is 19.
const room = (current, more = {}) => ({ rooms: [{ id: "r1", name: "Bedroom", current, ...more }] });

test("light: off unless turned on", async (p) => {
  await mount(p, {}, room(16));
  eq(await light(p), null, "a card without the option");
  await mount(p, { show_room_light: false }, room(16));
  eq(await light(p), null, "turned off");
});

test("light: cold at the coldest level, none halfway, warm at the warmest, no more past them", async (p) => {
  for (const [t, cold, warm] of [[7, 1, 0], [16, 1, 0], [17.5, 0.5, 0], [19, 0, 0], [20.5, 0, 0.5], [22, 0, 1], [27, 0, 1]]) {
    await mount(p, ON, room(t));
    eq(await light(p), { cold, warm }, `${t}°`);
  }
});

test("light: by the levels of the room, the same in °F", async (p) => {
  await mount(p, ON, room(20, { attrs: { levels: { away: 17, comfort: 24 } } }));
  eq(await light(p), { cold: 0.143, warm: 0 }, "20° is cool where comfort is 24°");
  await mount(p, ON, room(20, { attrs: { levels: { away: 15, comfort: 20 } } }));
  eq(await light(p), { cold: 0, warm: 1 }, "and warm where it is 20°");
  await mount(p, ON, { ...room(22), unit: "°F" });
  ok((await light(p)).warm > 0.98, "22 °C in °F");
});

test("light: the target does not change it", async (p) => {
  await mount(p, ON, room(16, { target: 22, preset: "comfort" }));
  eq(await light(p), { cold: 1, warm: 0 }, "a cold room on its way to comfort");
});

test("light: none without a temperature, without levels or with equal ones", async (p) => {
  await mount(p, ON, room(null));
  eq(await light(p), null, "no temperature");
  for (const levels of [undefined, {}, { home: 21 }, { home: 21, away: 21 }]) {
    await mount(p, ON, room(20, { attrs: { levels } }));
    eq(await light(p), null, JSON.stringify(levels) || "no levels");
  }
});

test("light: only on an open room, not folded, compact or on the house", async (p) => {
  await mount(p, { ...ON, collapsed: true }, room(16));
  eq(await light(p), null, "folded");
  await mount(p, { ...ON, compact: true }, room(16));
  eq(await light(p), null, "compact");
  await mount(p, { ...ON, show_rooms: false }, room(16));
  eq(await light(p), null, "the house alone");
});

test("light: behind the content, takes no room and no taps", async (p) => {
  const height = () => p.evaluate(() => card.shadowRoot.querySelector(".block.room.open").getBoundingClientRect().height);
  await mount(p, {}, room(16));
  const before = await height();
  await mount(p, ON, room(16));
  eq(await height(), before, "the same height");
  const hit = await p.evaluate(() => {
    const pill = card.shadowRoot.querySelector(".room-head .pill");
    const r = pill.getBoundingClientRect();
    return pill.contains(card.shadowRoot.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
  });
  ok(hit, "the pill in the corner gets its taps");
});

test("light: goes to its new strength when the temperature changes, not with reduced motion", async (p) => {
  const moving = () => p.evaluate(() => {
    card.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom", current: 21 }], tick: 1 });
    return new Promise((done) => setTimeout(() => done([...card.shadowRoot.querySelectorAll(".light i")].reduce((n, x) => n + x.getAnimations().length, 0)), 60));
  });
  await mount(p, ON, room(20));
  eq(await moving(), 1, "the warm light grows");
  await p.emulateMedia({ reducedMotion: "reduce" });
  await mount(p, ON, room(20));
  eq(await moving(), 0, "at once");
});

test("light: its colours from the theme", async (p) => {
  await mount(p, ON, room(16));
  const bg = () => p.evaluate(() => getComputedStyle(card.shadowRoot.querySelector(".light .cold")).backgroundImage);
  const before = await bg();
  ok(before.includes("gradient"), before);
  await p.evaluate(() => card.style.setProperty("--shc-light-cold", "rgb(1, 2, 3)"));
  ok((await bg()) !== before, "changed by --shc-light-cold");
});
