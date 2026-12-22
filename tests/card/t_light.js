// The light in the corner of an open room (options of the house, Display): cold, white or warm after its temperature.
const OFF = { modes: [], people: true, values: true, buttons: [], room_light: false };
const ON = {}; // shown by default, with the default configuration of the card
const mount = async (p, config, hass) => {
  await p.evaluate(([c, h]) => mount(c, h), [config, hass]);
  await p.waitForTimeout(200);
};
const light = (p) => p.evaluate(() => {
  const l = card.shadowRoot.querySelector(".light");
  return l && Object.fromEntries([...l.children].map((x) => [x.className, Number(x.style.opacity)]));
});
// Fixture: without away, the levels go from eco 18 to comfort 22, so the middle is 20.
const room = (current, more = {}) => ({ rooms: [{ id: "r1", name: "Bedroom", current, ...more }] });

test("light: shown unless turned off in the house", async (p) => {
  await mount(p, {}, room(16));
  eq(await light(p), { cold: 1, warm: 0 }, "by default");
  await mount(p, {}, { ...room(16), display: { ...OFF, room_light: undefined } });
  eq(await light(p), { cold: 1, warm: 0 }, "the other options of the house do not hide it");
  await mount(p, {}, { ...room(16), display: OFF });
  eq(await light(p), null, "turned off");
});

test("light: cold at the coldest level, none halfway, warm at the warmest, no more past them", async (p) => {
  for (const [t, cold, warm] of [[7, 1, 0], [16, 1, 0], [17.5, 1, 0], [19, 0.5, 0], [20.5, 0, 0.25], [22, 0, 1], [27, 0, 1]]) {
    await mount(p, ON, room(t));
    eq(await light(p), { cold, warm }, `${t}°`);
  }
});

test("light: by the levels of the room, the same in °F", async (p) => {
  await mount(p, ON, room(20, { attrs: { levels: { away: 17, comfort: 24 } } }));
  eq(await light(p), null, "away is not counted: comfort alone is no scale");
  await mount(p, ON, room(20, { attrs: { levels: { away: 15, comfort: 20 } } }));
  eq(await light(p), null, "the same");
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
  await mount(p, {}, { ...room(16), display: OFF });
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

test("light: on the background of the room, also without the container query that isolates it", async (p) => {
  await mount(p, ON, room(16));
  const top = await p.evaluate(() => {
    const sr = card.shadowRoot;
    const s = document.createElement("style");
    s.textContent = ".light, .light i { pointer-events: auto !important; } .block.room.open { container-type: normal !important; }";
    sr.append(s);
    const r = sr.querySelector(".block.room.open").getBoundingClientRect();
    return sr.elementFromPoint(r.right - 6, r.top + 40)?.closest(".light") !== null;
  });
  ok(top, "the light is seen in the corner");
});

test("light: back after it was gone, it does not start from its old strength", async (p) => {
  const set = (current, tick) => p.evaluate(([current, tick]) => {
    card.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom", current }], tick });
    return new Promise((done) => setTimeout(() => done([...card.shadowRoot.querySelectorAll(".light i")].reduce((n, x) => n + x.getAnimations().length, 0)), 60));
  }, [current, tick]);
  await mount(p, ON, room(16));
  await set(null, 1);
  eq(await light(p), null, "gone");
  eq(await set(22, 2), 0, "back at once");
});

// The default levels of the integration (const.py), with a schedule on home, sleep and comfort.
const REAL = { away: 12, eco: 17, sleep: 18, activity: 20, home: 21, comfort: 22 };
const real = (current, used = ["home", "sleep", "eco", "away", "comfort"]) => room(current, { attrs: { levels: REAL, used_levels: used } });
const mix = (p) => p.evaluate(() => {
  const l = card.shadowRoot.querySelector(".light");
  if (!l) return null;
  const [cold, warm] = [...l.children].map((x) => Number(getComputedStyle(x).opacity));
  return { cold, white: Number(getComputedStyle(l, "::before").opacity), warm };
});

test("light: white halfway, going to blue or to orange on each side, at the default levels", async (p) => {
  for (const [t, cold, white, warm] of [
    [12, 1, 0, 0], [17, 1, 0, 0], [18, 0.6, 0.4, 0], [19.5, 0, 1, 0], [20, 0, 0.8, 0.2], [21, 0, 0.4, 0.6], [22, 0, 0, 1], [25, 0, 0, 1],
  ]) {
    await mount(p, ON, real(t));
    eq(await mix(p), { cold, white, warm }, `${t}°`);
  }
});

test("light: away is not on the scale, whatever its temperature", async (p) => {
  for (const away of [5, 12, 19, 30]) {
    await mount(p, ON, room(20, { attrs: { levels: { ...REAL, away }, used_levels: ["home", "sleep", "eco", "away", "comfort"] } }));
    eq(await mix(p), { cold: 0, white: 0.8, warm: 0.2 }, `away ${away}°`);
  }
});

test("light: only the levels the room uses count; without them, every level but away", async (p) => {
  await mount(p, ON, real(19, ["home", "sleep", "eco", "away"]));
  eq(await mix(p), { cold: 0, white: 1, warm: 0 }, "home, sleep, eco: 17 to 21");
  await mount(p, ON, real(21, ["home", "sleep", "eco", "away"]));
  eq(await mix(p), { cold: 0, white: 0, warm: 1 }, "home is the warmest used");
  await mount(p, ON, real(20, ["home", "away"]));
  eq(await mix(p), null, "one level used");
  await mount(p, ON, real(20, null));
  eq(await mix(p), { cold: 0, white: 0.8, warm: 0.2 }, "no used_levels: 17 to 22");
});

test("light: the white from the theme (--shc-light-home)", async (p) => {
  await mount(p, ON, real(19.5));
  const bg = () => p.evaluate(() => getComputedStyle(card.shadowRoot.querySelector(".light"), "::before").backgroundImage);
  const before = await bg();
  ok(before.includes("gradient"), before);
  await p.evaluate(() => card.style.setProperty("--shc-light-home", "rgb(1, 2, 3)"));
  ok((await bg()) !== before, "changed by --shc-light-home");
});

test("light: turned off in the house, an open card hides it at once", async (p) => {
  await mount(p, {}, room(17));
  eq(await light(p), { cold: 1, warm: 0 }, "on");
  await p.evaluate((display) => { card.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom", current: 17 }], display, tick: 1 }); }, OFF);
  await p.waitForTimeout(100);
  eq(await light(p), null, "off");
});

test("light: in the panel too, wide and on a phone, unless the house turns it off", async (p) => {
  const lights = () => p.evaluate(() => [...panel.shadowRoot.querySelectorAll(".light")].map((l) => l.parentElement.className.includes("room open")));
  for (const width of [1200, 400]) {
    await p.setViewportSize({ width, height: 900 });
    for (const on of [true, false]) {
      await p.evaluate(([h, o]) => mountPanel(h, o), [{ ...room(17), ...(on ? {} : { display: OFF }) }, { narrow: width < 800 }]);
      await p.waitForTimeout(250);
      await p.evaluate(() => { if (!panel.shadowRoot.querySelector(".block.room.open")) panel.shadowRoot.querySelector('.pside [data-action="fold"]').click(); });
      await p.waitForTimeout(250);
      eq(await lights(), on ? [true] : [], `${width}px, ${on ? "on" : "off"}`);
    }
  }
});
