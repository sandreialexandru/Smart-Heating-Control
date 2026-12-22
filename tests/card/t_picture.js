// The picture of the area of an open room, under its light (options of the house, Display).
const pic = (color) => "data:image/svg+xml," + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="60" height="40"><rect width="60" height="40" fill="${color}"/></svg>`);
const A = pic("green");
const B = pic("gray");
const OFF = { modes: [], people: true, values: true, buttons: [], room_picture: false };
const areas = (picture) => ({ bed: { area_id: "bed", name: "Bedroom", picture } });
const room = (current, more = {}) => ({ areas: areas(A), rooms: [{ id: "r1", name: "Bedroom", area: "bed", current }], ...more });
const show = async (p, hass, config = {}) => {
  await p.evaluate(([c, h]) => mount(c, h), [config, hass]);
  await p.waitForTimeout(250);
};
const update = async (p, hass) => {
  await p.evaluate((h) => { card.hass = makeHass(h); }, hass);
  await p.waitForTimeout(150);
};
const read = (p) => p.evaluate(() => {
  const root = (window.card?.isConnected ? card : panel).shadowRoot;
  const box = root.querySelector(".rpic");
  if (!box) return null;
  const o = (s) => Number(box.querySelector(s).style.opacity);
  return { src: box.querySelector("img")?.getAttribute("src"), seen: getComputedStyle(box).visibility === "visible", side: box.classList.contains("cold") ? "cold" : "warm", tint: o(".tint"), glow: o(".glow") };
});
const light = (p) => p.evaluate(() => !!card.shadowRoot.querySelector(".light"));

test("picture: the one of the area, under the light", async (p) => {
  await show(p, room(16));
  eq(await read(p), { src: A, seen: true, side: "cold", tint: 0.35, glow: 0.25 }, "cold");
  ok(await light(p), "with the light");
  await show(p, room(22));
  eq(await read(p), { src: A, seen: true, side: "warm", tint: 0.35, glow: 0.25 }, "warm");
  await show(p, room(20));
  eq((({ tint, glow }) => [tint, glow])(await read(p)), [0, 0], "halfway: its own colours");
});

test("picture: none without an area, without a picture or for an unknown area; the light stays", async (p) => {
  for (const [what, hass] of [
    ["no area", { areas: areas(A), rooms: [{ id: "r1", name: "Bedroom", current: 16 }] }],
    ["no picture", room(16, { areas: areas(null) })],
    ["an area gone", room(16, { areas: {} })],
  ]) {
    await show(p, hass);
    eq(await read(p), null, what);
    ok(await light(p), `${what}: the light`);
  }
});

test("picture: the light and the picture are turned off each on its own", async (p) => {
  await show(p, room(16, { display: OFF }));
  eq(await read(p), null, "the picture off");
  ok(await light(p), "the light stays");
  await show(p, room(16, { display: { ...OFF, room_picture: undefined, room_light: false } }));
  const got = await read(p);
  eq([got.seen, got.tint, got.glow], [true, 0, 0], "the light off: the picture in its own colours");
  ok(!(await light(p)), "no light");
});

test("picture: only on an open room", async (p) => {
  await show(p, room(16), { collapsed: true });
  eq(await read(p), null, "folded");
  await show(p, room(16), { compact: true });
  eq(await read(p), null, "compact");
});

test("picture: a room drawn again keeps the same loaded image", async (p) => {
  await show(p, room(16));
  await p.evaluate(() => { window.img = card.shadowRoot.querySelector(".rpic img"); window.box = img.parentElement; });
  const same = await p.evaluate((h) => {
    card.hass = makeHass(h);
    const b = card.shadowRoot.querySelector(".rpic");
    return [b !== window.box, b.querySelector("img") === window.img, b.classList.contains("on")];
  }, room(17.8, { tick: 1 }));
  eq(same, [true, true, true], "drawn again at once, with its image");
});

test("picture: changed or removed in Home Assistant, an open card follows it at once", async (p) => {
  await show(p, room(16));
  await update(p, room(16, { areas: areas(B) }));
  eq((await read(p)).src, B, "changed");
  await update(p, room(16, { areas: areas(null) }));
  eq(await read(p), null, "removed");
});

test("picture: one that does not load leaves only the light", async (p) => {
  await show(p, room(16, { areas: areas("data:image/png;base64,AAAA") }));
  eq((await read(p)).seen, false, "not seen");
  ok(await light(p), "the light");
});

test("picture: its address is only text, it cannot add to the page", async (p) => {
  await show(p, room(16, { areas: areas('data:,x"><b id="bad"></b>') }));
  eq(await p.evaluate(() => card.shadowRoot.querySelectorAll("#bad").length), 0);
});

test("picture: behind the content, takes no room and no taps, the level readable on it", async (p) => {
  const height = () => p.evaluate(() => card.shadowRoot.querySelector(".block.room.open").getBoundingClientRect().height);
  await show(p, room(16, { display: OFF }));
  const before = await height();
  await show(p, room(16));
  eq(await height(), before, "the same height");
  const [hit, z] = await p.evaluate(() => {
    const pill = card.shadowRoot.querySelector(".room-head .pill");
    const r = pill.getBoundingClientRect();
    return [pill.contains(card.shadowRoot.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)), getComputedStyle(pill).backgroundColor];
  });
  ok(hit, "the pill gets its taps");
  const alpha = Number(/[\/,]\s*([\d.]+)\)$/.exec(z)?.[1] ?? 1);
  ok(alpha > 0.8, `a background of its own: ${z}`);
});

test("picture: in the panel too, wide and on a phone", async (p) => {
  for (const width of [1200, 400]) {
    await p.setViewportSize({ width, height: 900 });
    await p.evaluate(([h, o]) => mountPanel(h, o), [room(16), { narrow: width < 800 }]);
    await p.waitForTimeout(250);
    await p.evaluate(() => { if (!panel.shadowRoot.querySelector(".block.room.open")) panel.shadowRoot.querySelector('.pside [data-action="fold"]').click(); });
    await p.waitForTimeout(250);
    eq((await read(p))?.seen, true, `${width}px`);
  }
});
