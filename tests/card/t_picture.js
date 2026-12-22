// The picture chosen for a room (settings of the room), under the light of the open room.
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "..", "..", "custom_components", "advanced_climate");
const LIT = { room_light: true };
const room = (current, picture = "bedroom", more = {}) => ({ rooms: [{ id: "r1", name: "Bedroom", current, attrs: { picture } }], display: LIT, ...more });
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
  return { src: box.querySelector("img")?.src.split("/shc/")[1], seen: getComputedStyle(box).visibility === "visible", side: box.classList.contains("cold") ? "cold" : "warm", tint: o(".tint"), glow: o(".glow") };
});
const light = (p) => p.evaluate(() => !!card.shadowRoot.querySelector(".light"));

test("picture: the one chosen, under the light", async (p) => {
  const src = "pictures/bedroom.jpg";
  await show(p, room(16));
  eq(await read(p), { src, seen: true, side: "cold", tint: 0.35, glow: 0.25 }, "cold");
  ok(await light(p), "with the light");
  await show(p, room(22));
  eq(await read(p), { src, seen: true, side: "warm", tint: 0.35, glow: 0.25 }, "warm");
  await show(p, room(20));
  eq((({ tint, glow }) => [tint, glow])(await read(p)), [0, 0], "halfway: its own colours");
});

test("picture: every choice of the room settings has its picture, small enough for a phone", async (p) => {
  const names = [.../ROOM_PICTURES: Final = \(([^)]*)\)/.exec(fs.readFileSync(path.join(ROOT, "const.py"), "utf8"))[1].matchAll(/"(\w+)"/g)].map((m) => m[1]);
  ok(names.length >= 11, String(names));
  const files = fs.readdirSync(path.join(ROOT, "www", "shc", "pictures")).sort();
  eq(files, names.map((n) => `${n}.jpg`).sort(), "the files");
  for (const n of names) {
    ok(fs.statSync(path.join(ROOT, "www", "shc", "pictures", `${n}.jpg`)).size < 80000, `${n}: under 80 KB`);
    await show(p, room(16, n));
    const got = await read(p);
    eq([got?.src, got?.seen], [`pictures/${n}.jpg`, true], n);
  }
});

test("picture: none when none is chosen; the light stays", async (p) => {
  for (const none of [null, undefined, "", "../card", 'x"><b id="bad"></b>']) {
    await show(p, room(16, none === undefined ? undefined : none, none === undefined ? { rooms: [{ id: "r1", name: "Bedroom", current: 16 }] } : {}));
    eq(await read(p), null, String(none));
    ok(await light(p), `${none}: the light`);
    eq(await p.evaluate(() => card.shadowRoot.querySelectorAll("#bad").length), 0);
  }
});

test("picture: without the light (the default), in its own colours", async (p) => {
  await show(p, room(16, "bedroom", { display: undefined }));
  const got = await read(p);
  eq([got.seen, got.tint, got.glow], [true, 0, 0]);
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
  }, room(17.8, "bedroom", { tick: 1 }));
  eq(same, [true, true, true], "drawn again at once, with its image");
});

test("picture: another one chosen, an open card follows it", async (p) => {
  await show(p, room(16));
  await update(p, room(16, "office", { tick: 1 }));
  eq((await read(p)).src, "pictures/office.jpg", "changed");
  await update(p, room(16, null, { tick: 2 }));
  eq(await read(p), null, "none");
});

test("picture: one that does not load leaves only the light", async (p) => {
  await p.route("**/pictures/*.jpg", (r) => r.fulfill({ contentType: "image/jpeg", body: "no" }));
  await show(p, room(16));
  eq((await read(p)).seen, false, "not seen");
  ok(await light(p), "the light");
  await p.unroute("**/pictures/*.jpg");
});

const MEDIA = "media-source://media_source/local/rooms/my room.jpg";
const answer = (p, fail) => p.evaluate((fail) => {
  const real = window.makeHass;
  window.asked = [];
  window.withMedia = (h) => {
    const hass = real(h);
    const ws = hass.callWS;
    hass.connected = true;
    hass.callWS = async (msg) => {
      if (msg.type !== "media_source/resolve_media") return ws(msg);
      window.asked.push(msg.media_content_id);
      if (fail && window.asked.length === 1) throw new Error("not found");
      return { url: "/custom_components/advanced_climate/www/shc/pictures/hall.jpg?authSig=x", mime_type: "image/jpeg" };
    };
    return hass;
  };
}, fail);
const set = async (p, hass, connected = true) => {
  await p.evaluate(([h, connected]) => { const x = withMedia(h); x.connected = connected; card.hass = x; }, [hass, connected]);
  await p.waitForTimeout(250);
};

test("picture: one from the media, its address asked once from Home Assistant", async (p) => {
  await show(p, room(16, null));
  await answer(p, false);
  await set(p, room(16, MEDIA, { tick: 1 }));
  const got = await read(p);
  eq([got.src, got.seen], ["pictures/hall.jpg?authSig=x", true], "the signed address");
  await set(p, room(17, MEDIA, { tick: 2 }));
  eq(await p.evaluate(() => window.asked), [MEDIA], "not asked again when the room is drawn again");
});

test("picture: one gone from the media leaves the room without it, tried again after a reconnect", async (p) => {
  await show(p, room(16, null));
  await answer(p, true);
  await set(p, room(16, MEDIA, { tick: 1 }));
  eq((await read(p)).seen, false, "not seen");
  ok(await light(p), "the light");
  await set(p, room(17, MEDIA, { tick: 2 }));
  eq(await p.evaluate(() => window.asked.length), 1, "not asked at every change");
  await set(p, room(17, MEDIA, { tick: 3 }), false);
  await set(p, room(17, MEDIA, { tick: 4 }));
  eq([await p.evaluate(() => window.asked.length), (await read(p)).seen], [2, true], "back");
});

test("picture: behind the content, takes no room and no taps, the level readable on it", async (p) => {
  const height = () => p.evaluate(() => card.shadowRoot.querySelector(".block.room.open").getBoundingClientRect().height);
  await show(p, room(16, null));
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
