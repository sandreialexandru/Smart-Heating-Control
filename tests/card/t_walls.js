// The walls of the learned model in the card: the same numbers as learning.py.
const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };
const near = (a, b, msg) => ok(Math.abs(a - b) < 0.0002, `${msg}: ${a} vs ${b}`);

test("walls: the model of the card gives the numbers of learning.py", async (p) => {
  const got = await p.evaluate(async () => {
    const { modelMinute, roomModel } = await import("/custom_components/advanced_climate/www/shc/chart/data.js");
    const run = (attributes, q, u, minutes) => {
      const m = roomModel({ h: 2, c: 0, k: 0.03, s: 0, tau: 30, constant_loss: false, ...attributes });
      let [t, wall] = [20, m.wall];
      for (let i = 0; i < minutes; i++) [t, q, wall] = modelMinute(m, t, q, u, 5, 0, wall);
      return t;
    };
    const walls = { g: 0.4, tau_wall: 720, wall: 18 };
    return {
      on: [1, 60, 180].map((n) => run(walls, 0, 1, n)),
      off: [60, 180].map((n) => run(walls, 1, 0, n)),
      // Without walls, whatever is told about them: as an older integration sends it.
      none: [{}, { g: 0, tau_wall: 720, wall: null }, { g: 0, wall: 18 }].map((w) => run(w, 0, 1, 180)),
    };
  });
  // Worked out by ThermalModel.simulate (h 2, k 0.03, g 0.4, tau 30; 20 °C, walls 18 °C, 5 °C outside).
  [19.9797, 19.9789, 21.1178].forEach((v, i) => near(got.on[i], v, "heating " + i));
  [19.6672, 18.3792].forEach((v, i) => near(got.off[i], v, "cooling " + i));
  ok(got.none.every((v) => v === got.none[0]) && got.none[0] > got.on[2] + 0.5, JSON.stringify(got.none));
});

test("walls: cold walls keep the prediction lower, and every curve is drawn", async (p) => {
  const run = async (walls) => {
    await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 19, target: 21, band: [0.3, 0.3], walls }] });
    await p.evaluate(() => card.shadowRoot.querySelector('[data-key="chart-r1"]').click());
    await p.waitForTimeout(400);
    return p.evaluate(() => {
      const d = card._charts.r1;
      return d.pred.map((x) => x[1]);
    });
  };
  const none = await run({});
  const cold = await run({ g: 0.5, tau_wall: 720, wall: 16 });
  ok(none.length > 50 && cold.length === none.length && cold.every(Number.isFinite), "drawn");
  ok(cold[12] < none[12] - 0.3, `after an hour ${cold[12]} vs ${none[12]}`);
});
