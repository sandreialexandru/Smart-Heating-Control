// The chart window.
const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };
const openChart = async (p, room = "r1") => { await p.evaluate((r) => card.shadowRoot.querySelector(`[data-key="chart-${r}"]`).click(), room); await p.waitForTimeout(300); };
const dlg = (p) => p.evaluate(() => { const d = card.shadowRoot.querySelector("dialog.chartpop"); return d ? { open: d.open, modal: d.matches(":modal") } : null; });
const view = (p, r = "r1") => p.evaluate((room) => { const d = card._charts[room]; return { past: (d.now - d.v0) / 36e5, span: (d.v1 - d.v0) / 36e5, back: (d.now - d.t0) / 864e5 }; }, r);
const R1 = [{ id: "r1", name: "Bedroom" }, { id: "r2", name: "Office" }];

test("opens on the last 24 h and the next 12, 7 days kept", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const v = await view(p);
  ok(Math.abs(v.past - 24) < 0.01 && Math.abs(v.span - 36) < 0.01, JSON.stringify(v));
  ok(Math.abs(v.back - 7) < 0.01, "7 days back");
  eq(await dlg(p), { open: true, modal: true }, "modal");
});

test("only one chart window; opening another room switches it", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  await p.evaluate(() => card._closeChart()); await openChart(p, "r2");
  eq(await p.evaluate(() => [...card.shadowRoot.querySelectorAll("dialog.chartpop")].length), 1, "one window");
  ok(await p.evaluate(() => card.shadowRoot.querySelector("dialog.chartpop .pophead").innerText.includes("Office")), "Office chart");
});

test("updates keep the same modal window (10 updates)", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const same = await p.evaluate(async () => {
    const d1 = card.shadowRoot.querySelector("dialog.chartpop");
    for (let i = 1; i <= 10; i++) { card.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom", current: 20 + i / 10 }, { id: "r2", name: "Office" }], tick: i }); await sleep(30); }
    const d2 = card.shadowRoot.querySelector("dialog.chartpop");
    return d1 === d2 && d2.matches(":modal");
  });
  ok(same, "window replaced or not modal");
});

test("closes with ✕, Esc and outside click; not with a click on its margin", async (p) => {
  await mount(p, {}, { rooms: R1 });
  await openChart(p); await p.evaluate(() => card.shadowRoot.querySelector('[data-action="closechart"]').click()); await p.waitForTimeout(100);
  eq(await dlg(p), null, "✕");
  await openChart(p); await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  eq(await dlg(p), null, "Esc");
  await openChart(p);
  const r = await p.evaluate(() => { const b = card.shadowRoot.querySelector("dialog.chartpop").getBoundingClientRect(); return [b.left, b.top, b.width, b.height]; });
  await p.mouse.click(r[0] + 4, r[1] + r[3] - 4); await p.waitForTimeout(100);
  ok(await dlg(p), "closed on margin click");
  await p.mouse.click(3, 3); await p.waitForTimeout(100);
  eq(await dlg(p), null, "outside");
});

test("zoom buttons: 1h, 6h, +, −, ⤢", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const z = (k) => p.evaluate((key) => card.shadowRoot.querySelector(`[data-zoom="${key}"]`).click(), k);
  await z("1h"); ok(Math.abs((await view(p)).span - 1) < 0.01, "1h");
  await z("6h"); ok(Math.abs((await view(p)).span - 6) < 0.01, "6h");
  await z("in"); ok(Math.abs((await view(p)).span - 3) < 0.01, "+");
  for (let i = 0; i < 6; i++) await z("out");
  ok(Math.abs((await view(p)).span - 7.5 * 24) < 0.01, "− to 7.5 days");
  await z("reset"); const v = await view(p);
  ok(Math.abs(v.span - 36) < 0.01 && Math.abs(v.past - 24) < 0.01, "⤢");
  eq(await p.evaluate(() => !!card.shadowRoot.querySelector('[data-zoom="reset"]')), false, "reset hidden on default view");
});

test("#102: while the room had no target (turned off by SHC) the target line leaves a gap", async (p) => {
  await mount(p, {}, { rooms: R1, historyTargetOff: [5, 3] }); await openChart(p);
  const r = await p.evaluate(() => {
    const H = 3600e3, now = Date.now();
    const past = card._charts.r1.segs.filter((x) => !x.future);
    const inGap = past.filter((x) => x.s < now - 3 * H - 60e3 && x.e > now - 5 * H + 60e3).length;
    const endsAtGap = past.some((x) => Math.abs(x.e - (now - 5 * H)) < 120e3);
    const startsAfter = past.some((x) => Math.abs(x.s - (now - 3 * H)) < 120e3);
    return { inGap, endsAtGap, startsAfter };
  });
  eq(r, { inGap: 0, endsAtGap: true, startsAfter: true }, "no target drawn between 5 h and 3 h ago");
});

test("#102: a target history without gaps is drawn as one line, as before", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const n = await p.evaluate(() => card._charts.r1.segs.filter((x) => !x.future).length);
  eq(n, 1, "one past segment");
});

test("#98: 7 days of a temperature every 3 s (200 000 points) are drawn and zoomed without an error", async (p) => {
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 21, target: 21 }], historyStepMin: 0.05 });
  await openChart(p); await p.waitForTimeout(1000);
  const points = await p.evaluate(() => Math.max(...Object.values(card._hist || {}).map((h) => h.temp?.length || 0)));
  ok(points > 200000, `points loaded: ${points}`);
  const span0 = (await view(p)).span;
  await p.evaluate(() => card.shadowRoot.querySelector('[data-zoom="in"]').click()); await p.waitForTimeout(200);
  await p.evaluate(() => card.shadowRoot.querySelector('[data-zoom="out"]').click()); await p.waitForTimeout(200);
  await p.evaluate(() => card.shadowRoot.querySelector('[data-zoom="6h"]').click()); await p.waitForTimeout(200);
  ok((await view(p)).span < span0, "zoomed to 6 h");
  eq(errors, [], "no error");
  ok(await p.evaluate(() => card.shadowRoot.querySelectorAll(".hchart svg path, .hchart svg polyline").length > 0), "the chart is drawn");
});

test("#95: + stays in place after the first zoom, a second click at the same spot zooms in again", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const box = () => p.evaluate(() => { const b = card.shadowRoot.querySelector('[data-zoom="in"]').getBoundingClientRect(); return [b.left, b.top, b.width, b.height]; });
  const [x, y, w, h] = await box();
  const span0 = (await view(p)).span;
  await p.mouse.click(x + w / 2, y + h / 2); await p.waitForTimeout(100);
  const span1 = (await view(p)).span;
  ok(span1 < span0, `first click zooms in: ${span0} -> ${span1}`);
  ok(await p.evaluate(() => !!card.shadowRoot.querySelector('[data-zoom="reset"]')), "reset shown once zoomed");
  const [x2, y2] = await box();
  ok(Math.abs(x2 - x) < 0.5 && Math.abs(y2 - y) < 0.5, `+ did not move: ${x},${y} -> ${x2},${y2}`);
  await p.mouse.click(x + w / 2, y + h / 2); await p.waitForTimeout(100);
  const span2 = (await view(p)).span;
  ok(span2 < span1, `second click zooms in again: ${span1} -> ${span2}`);
  eq(await p.evaluate(() => card.shadowRoot.querySelector(".zbtns button").dataset.zoom), "reset", "reset is first in the row");
});

test("double click zooms in around the pointer", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const r = await p.evaluate(() => { const b = card.shadowRoot.querySelector(".hchart").getBoundingClientRect(); return [b.left + b.width / 2, b.top + 30]; });
  await p.mouse.dblclick(r[0], r[1]); await p.waitForTimeout(150);
  ok((await view(p)).span < 20, "zoomed: " + JSON.stringify(await view(p)));
});

test("navigation bar: drag the window back in time with the mouse", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const box = await p.evaluate(() => { const n = card.shadowRoot.querySelector(".navbar"), w = n.querySelector(".navwin"); const a = n.getBoundingClientRect(), b = w.getBoundingClientRect(); return { y: a.top + a.height / 2, x: b.left + b.width / 2, w: a.width }; });
  await p.mouse.move(box.x, box.y); await p.mouse.down(); await p.mouse.move(box.x - box.w * 0.4, box.y, { steps: 5 }); await p.mouse.up(); await p.waitForTimeout(150);
  const v = await view(p);
  ok(v.past > 24 * 2, "moved back: " + JSON.stringify(v));
  ok(Math.abs(v.span - 36) < 0.01, "span kept");
});

test("navigation bar hidden until the mouse is over the chart", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const op = () => p.evaluate(() => +getComputedStyle(card.shadowRoot.querySelector(".navbar")).opacity);
  await p.mouse.move(2, 2); await p.waitForTimeout(400); eq(await op(), 0, "hidden");
  const r = await p.evaluate(() => { const b = card.shadowRoot.querySelector(".hchart").getBoundingClientRect(); return [b.left + 50, b.top + 50]; });
  await p.mouse.move(r[0], r[1]); await p.waitForTimeout(400); eq(await op(), 1, "shown");
});

test("sideways scroll moves through the history and stops at 7 days", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const res = await p.evaluate(async () => {
    const ch = () => card.shadowRoot.querySelector(".hchart");
    for (let i = 0; i < 60; i++) ch().dispatchEvent(new WheelEvent("wheel", { deltaX: -1500, bubbles: true, composed: true, cancelable: true }));
    const d = card._charts.r1; return { atStart: Math.abs(d.v0 - d.t0) < 1000, span: (d.v1 - d.v0) / 36e5 };
  });
  ok(res.atStart && Math.abs(res.span - 36) < 0.01, JSON.stringify(res));
});

test("tooltip: past shows the measured temperature, future the prediction", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const at = (f) => p.evaluate((frac) => { const b = card.shadowRoot.querySelector(".hchart").getBoundingClientRect(); return [b.left + b.width * frac, b.top + 30]; }, f);
  let r = await at(0.3); await p.mouse.move(r[0], r[1]); await p.waitForTimeout(120);
  const past = await p.evaluate(() => card.shadowRoot.querySelector(".tip").innerText);
  ok(/\d+\.\d°/.test(past) && !past.includes("predicted"), "past: " + past);
  r = await at(0.85); await p.mouse.move(r[0], r[1]); await p.waitForTimeout(120);
  const fut = await p.evaluate(() => card.shadowRoot.querySelector(".tip").innerText);
  ok(fut.includes("predicted"), "future: " + fut);
});

test("a line at every midnight, under the weekday labels", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  for (let i = 0; i < 6; i++) await p.evaluate(() => card.shadowRoot.querySelector('[data-zoom="out"]').click());
  const r = await p.evaluate(() => {
    const sr = card.shadowRoot, svg = sr.querySelector(".hchart svg").getBoundingClientRect();
    const lines = [...sr.querySelectorAll(".daysep")].map((l) => svg.left + (+l.getAttribute("x1") / 1000) * svg.width);
    const labels = [...sr.querySelectorAll(".ticks span")].map((s) => { const b = s.getBoundingClientRect(); return { x: b.left + b.width / 2, t: s.textContent }; });
    return { lines, labels };
  });
  ok(r.lines.length >= 7, "lines: " + r.lines.length);
  for (const lab of r.labels) ok(r.lines.some((x) => Math.abs(x - lab.x) < 3), `label ${lab.t} not on a midnight line`);
});

test("history fails: the chart still opens, no JS error, retried later", async (p) => {
  await mount(p, {}, { rooms: R1, historyFails: true }); await openChart(p);
  ok(await dlg(p), "window");
  const n1 = await p.evaluate(() => calls.ws.length);
  await p.evaluate(async () => { card._hist.r1.at -= 6 * 60e3; card.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom" }, { id: "r2", name: "Office" }], historyFails: true, tick: 1 }); await sleep(150); });
  ok((await p.evaluate(() => calls.ws.length)) > n1, "retried");
});

test("empty history: the plan and the prediction are drawn", async (p) => {
  await mount(p, {}, { rooms: R1, emptyHistory: true }); await openChart(p);
  const r = await p.evaluate(() => ({ segs: card._charts.r1.segs.length, pred: card._charts.r1.pred.length, line: !!card.shadowRoot.querySelector(".predline") }));
  ok(r.segs > 0 && r.pred > 0 && r.line, JSON.stringify(r));
});

test("later fetches ask only for the last hour and keep 7 days sorted", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const r = await p.evaluate(async () => {
    const before = card._hist.r1.temp.length;
    card._hist.r1.at -= 6 * 60e3; card.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom" }, { id: "r2", name: "Office" }], tick: 2 }); await sleep(200);
    const m = calls.ws.filter((c) => c.type === "history/history_during_period").at(-1);
    const h = card._hist.r1; const t = h.temp.map((x) => x[0]);
    return { hours: (Date.parse(m.end_time) - Date.parse(m.start_time)) / 36e5, sorted: t.every((v, i) => !i || v >= t[i - 1]), before, after: t.length,
      span: (t.at(-1) - t[0]) / 864e5 };
  });
  ok(r.hours < 1.1, "hours " + r.hours); ok(r.sorted, "sorted"); ok(r.span > 6.9 && r.span < 7.1, "span " + r.span);
  ok(Math.abs(r.after - r.before) < 10, "no duplicates: " + r.before + " -> " + r.after);
});

test("dense history (one point a minute for 7 days) draws and pans fast", async (p) => {
  await mount(p, {}, { rooms: R1, historyStepMin: 1 }); await openChart(p); await p.waitForTimeout(500);
  const r = await p.evaluate(() => {
    const t0 = performance.now(); card._render(); const full = performance.now() - t0;
    const t1 = performance.now(); for (let i = 0; i < 20; i++) card._setView("r1", card._charts.r1.v0 - 3600e3, card._charts.r1.v1 - 3600e3); const pan = (performance.now() - t1) / 20;
    return { points: card._hist.r1.temp.length, full, pan };
  });
  ok(r.points > 9000, "points " + r.points);
  ok(r.pan < 60, "pan ms " + r.pan.toFixed(1));
  ok(r.full < 400, "render ms " + r.full.toFixed(1));
  console.log("   dense:", JSON.stringify({ points: r.points, render_ms: +r.full.toFixed(1), pan_ms: +r.pan.toFixed(1) }));
});

test("touch: the bar shows while touching, line and values hide after", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const r = await p.evaluate(async () => {
    const sr = card.shadowRoot, ch = sr.querySelector(".hchart"), b = ch.getBoundingClientRect();
    const op = () => +getComputedStyle(sr.querySelector(".navbar")).opacity;
    const o = { bubbles: true, composed: true, pointerType: "touch", pointerId: 3, clientX: b.left + 100, clientY: b.top + 40 };
    ch.dispatchEvent(new PointerEvent("pointerdown", o)); ch.dispatchEvent(new PointerEvent("pointermove", { ...o, clientX: o.clientX + 30 }));
    await sleep(350); const during = op(); ch.dispatchEvent(new PointerEvent("pointerup", o));
    // Hidden a moment after the finger is lifted (waited for up to 6 s, a slow machine included).
    for (let i = 0; i < 60 && op() > 0; i++) await sleep(100);
    return { during, after: op(), cross: !sr.querySelector(".cross").hidden };
  });
  eq(r, { during: 1, after: 0, cross: false }, "touch");
}, { touch: true, viewport: { width: 400, height: 800 } });

test("optimal start ahead: shaded, prediction heats from its start", async (p) => {
  const now = Date.now();
  const est = { kind: "optimal_start", at: new Date(now + 5 * 3600e3).toISOString(), preset: "comfort", minutes: 90,
    starts_at: new Date(now + 3.5 * 3600e3).toISOString(), started_at: null, outdoor: 5, outdoor_source: "now", learned: true, sent_as: "temperature", temperature: 22 };
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", estimate: est, current: 18.5 }] }); await openChart(p);
  const r = await p.evaluate((startsAt) => {
    const d = card._charts.r1; const s = Date.parse(startsAt);
    const heatAfter = d.predHeat.some(([a, b]) => b > s && a < s + 3600e3);
    return { band: !!card.shadowRoot.querySelector(".optband"), heatAfter, opt: d.segs.some((x) => x.opt) };
  }, est.starts_at);
  ok(r.band && r.opt && r.heatAfter, JSON.stringify(r));
  // The line and the band start at the level (22°), not at the top of the chart;
  // the label sits right above the top of the line.
  const g = await p.evaluate(() => {
    const sr = card.shadowRoot, line = sr.querySelector(".optline"), band = sr.querySelector(".optband");
    const lab = sr.querySelector(".optlab"), svg = sr.querySelector(".hchart svg").getBoundingClientRect();
    const level = [...sr.querySelectorAll(".tline.future")].map((l) => +l.getAttribute("y1")).reduce((a, b) => Math.min(a, b));
    const lineTop = +line.getAttribute("y1");
    const lb = lab.getBoundingClientRect(), topPx = svg.top + (lineTop / 100) * svg.height;
    return { lineTop, bandTop: +band.getAttribute("y"), level, labBottom: lb.bottom, topPx };
  });
  ok(Math.abs(g.lineTop - g.level) < 0.01 && Math.abs(g.bandTop - g.level) < 0.01 && g.lineTop > 6, "line top " + JSON.stringify(g));
  ok(g.labBottom <= g.topPx + 0.5 && g.labBottom > g.topPx - 12, "label above the line " + JSON.stringify(g));
});

test("time zone of New York: midnight lines follow the card clock", async (p) => {
  await mount(p, {}, { rooms: R1, tz: "America/New_York" }); await openChart(p);
  const r = await p.evaluate(() => {
    const sr = card.shadowRoot; const d = card._charts.r1;
    return [...sr.querySelectorAll(".daysep")].map((l) => d.v0 + (+l.getAttribute("x1") / 1000) * (d.v1 - d.v0))
      .map((t) => new Date(t).toLocaleString("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hour12: false }));
  });
  ok(r.length && r.every((s) => s === "00:00" || s === "24:00"), JSON.stringify(r));
}, { tz: "America/New_York", locale: "en-US" });

test("learned sun: the prediction is warmer and Details show the sun", async (p) => {
  const pred = async (sunGain) => {
    await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 21, sunGain }], sun: 0.4 }); await openChart(p);
    return p.evaluate(() => card._charts.r1.pred.map((x) => x[1]));
  };
  const none = await pred(0), sunny = await pred(2);
  const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;
  ok(mean(sunny) > mean(none) + 0.2, `${mean(sunny)} vs ${mean(none)}`);
});

test("prediction follows the band of the device; self-regulating holds the target", async (p) => {
  const run = async (room) => {
    await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 21, target: 21, ...room }] }); await openChart(p);
    return p.evaluate(() => { const d = card._charts.r1; const v = d.pred.filter(([t]) => t < d.now + 2.5 * 3600e3).map((x) => x[1]);
      return { min: Math.min(...v), max: Math.max(...v), heat: d.predHeat.filter(([a]) => a < d.now + 2.5 * 3600e3).length }; });
  };
  const hold = await run({});
  const gt = await run({ band: [0.3, 0.3], tau: 60 });
  const inertia = await run({ band: [0.3, 0.3], tau: 60, inertia: true });
  ok(hold.max - hold.min < 0.1 && hold.heat <= 2, "hold: " + JSON.stringify(hold));
  ok(gt.max - gt.min > 0.4 && gt.heat >= 1, "band: " + JSON.stringify(gt));
  ok(gt.max > 21.3 && inertia.max < gt.max - 0.1 && inertia.max <= 21.36, "inertia " + JSON.stringify([gt, inertia]));
});

test("prediction: the inertia stops the heating below the band too, not without the frost value", async (p) => {
  const run = async (room) => {
    await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 19.5, target: 21, band: [0.3, 0.3], tau: 90, inertia: true, walls: { h: 6 }, ...room }] }); await openChart(p);
    return p.evaluate(() => { const d = card._charts.r1; return Math.max(...d.pred.filter(([t]) => t < d.now + 5 * 3600e3).map((x) => x[1])); });
  };
  const before = await run({}); // an older integration: the band decides below it
  const now = await run({ frost: 7 });
  ok(before > 21.6 && now < before - 0.2 && now > 20.7, `${now} vs ${before}`);
});

test("prediction: a cold room does not wait for the sun, below the band it heats at once", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 19.5, target: 21, band: [0.3, 0.3], tau: 10, inertia: true, frost: 7, sunGain: 3, heating: false, walls: { q: 0 } }], sun: 0.6 }); await openChart(p);
  const first = await p.evaluate(() => { const d = card._charts.r1; return d.predHeat.length ? (d.predHeat[0][0] - d.now) / 60000 : null; });
  ok(first !== null && first <= 5, `heats after ${first} min`);
});

test("prediction: heat that fades slower keeps the room warm longer after the heating stops", async (p) => {
  const run = async (room) => {
    await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 21, target: 21, band: [0.3, 0.3], ...room }] }); await openChart(p);
    return p.evaluate(() => { const d = card._charts.r1; const v = d.pred.filter(([t]) => t < d.now + 2.5 * 3600e3).map((x) => x[1]);
      return Math.max(...v); });
  };
  const same = await run({ tau: 15 });
  const fades = await run({ tau: 15, tauOff: 45 });
  ok(fades > same + 0.05, `max ${fades} vs ${same}`);
});

test("legend hides and shows a series, remembered", async (p) => {
  await p.evaluate(() => { try { localStorage.removeItem("shc-hidden-series"); } catch (e) {} });
  await p.evaluate(([c, h]) => mount(c, h), [{}, { rooms: [{ id: "r1", name: "Bedroom" }] }]); await p.waitForTimeout(250);
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="chart-r1"]').click()); await p.waitForTimeout(400);
  const n = (sel) => p.evaluate((s) => card.shadowRoot.querySelectorAll(s).length, sel);
  ok((await n(".templine")) === 1 && (await n(".oline")) > 0, "drawn");
  await p.evaluate(() => card.shadowRoot.querySelector('[data-action="series"][data-series="temp"]').click()); await p.waitForTimeout(150);
  eq(await n(".templine"), 0, "temperature hidden");
  ok(await p.evaluate(() => card.shadowRoot.querySelector('[data-series="temp"]').classList.contains("off")), "legend off");
  await p.evaluate(() => card.shadowRoot.querySelector('[data-action="series"][data-series="out"]').click()); await p.waitForTimeout(150);
  eq(await n(".oline"), 0, "outdoor hidden");
  eq(await p.evaluate(() => JSON.parse(localStorage.getItem("shc-hidden-series")).sort()), ["out", "temp"], "kept");
  await p.evaluate(() => card.shadowRoot.querySelector('[data-action="series"][data-series="temp"]').click()); await p.waitForTimeout(150);
  eq(await n(".templine"), 1, "shown again");
  await p.evaluate(() => { localStorage.removeItem("shc-hidden-series"); });
});

test("expected sun: a faint area in the outdoor band, only with a learned gain", async (p) => {
  await p.evaluate(([c, h]) => mount(c, h), [{}, { rooms: [{ id: "r1", name: "Bedroom", sunGain: 1.5 }], sun: 0.4 }]); await p.waitForTimeout(250);
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="chart-r1"]').click()); await p.waitForTimeout(400);
  eq(await p.evaluate(() => card.shadowRoot.querySelectorAll(".sunarea").length), 1, "sun area");
  eq(await p.evaluate(() => card.shadowRoot.querySelectorAll('[data-series="sun"]').length), 1, "sun legend");
  await p.evaluate(([c, h]) => mount(c, h), [{}, { rooms: [{ id: "r1", name: "Bedroom" }], sun: 0.4 }]); await p.waitForTimeout(250);
  await p.evaluate(() => card.shadowRoot.querySelector('[data-key="chart-r1"]').click()); await p.waitForTimeout(400);
  eq(await p.evaluate(() => card.shadowRoot.querySelectorAll(".sunarea").length), 0, "no sun area without a gain");
});

test("a week of a sensor that reports every 30 s is drawn with far fewer points, keeping its peaks", async (p) => {
  const r = await p.evaluate(() => {
    const t0 = Date.UTC(2026, 10, 1), pts = [];
    for (let i = 0; i < 7 * 24 * 120; i++) pts.push([t0 + i * 30000, 20 + Math.sin(i / 50) + (i === 12345 ? 3 : 0)]);
    const span = pts.at(-1)[0] - t0;
    const thin = thinPoints(pts, (t) => ((t - t0) / span) * 1000);
    return { n: thin.length, max: Math.max(...thin.map((q) => q[1])), min: Math.min(...thin.map((q) => q[1])),
      first: thin[0] === pts[0], last: thin.at(-1) === pts.at(-1), sorted: thin.every((q, i) => !i || q[0] > thin[i - 1][0]) };
  });
  ok(r.n <= 4004 && r.n < 20160 / 4, "points: " + r.n);
  ok(Math.abs(r.max - 23 - Math.sin(12345 / 50)) < 1e-9, "the spike is kept: " + r.max);
  ok(r.min < 19.0001, "the lowest is kept: " + r.min);
  ok(r.first && r.last && r.sorted, "first, last, in order");
});

test("time format of the user profile: 24 h, 12 h, and the one of the language", async (p) => {
  const next = async (timeFormat, lang) => {
    await mount(p, {}, { rooms: R1, timeFormat, lang });
    return p.evaluate(() => card._fmt(Date.UTC(2026, 0, 5, 15, 30), { hour: "2-digit", minute: "2-digit" }));
  };
  eq(await next("24", "en"), "17:30", "24 h with English");
  ok(/5:30\s?PM/i.test(await next("12", "en")), "12 h");
  ok(/5:30\s?PM/i.test(await next("language", "en")), "English language: 12 h");
  eq(await next("language", "ro"), "17:30", "Romanian language: 24 h");
});

test("a window that is not a time never breaks the chart or the tooltip", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const at = (f) => p.evaluate((frac) => { const b = card.shadowRoot.querySelector(".hchart").getBoundingClientRect(); return [b.left + b.width * frac, b.top + 30]; }, f);
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  // A gesture from values that are not times: the window stays as it was.
  const before = await view(p);
  await p.evaluate(() => { card._setView("r1", NaN, NaN); card._setView("r1", undefined, card._charts.r1.v1, true); });
  await p.waitForTimeout(100);
  eq(await view(p), before, "the window kept");
  // The copy of the window spoilt (as on a phone after a pinch and the bar): the tooltip
  // takes the window drawn, a real time, not "Invalid Date" and the outdoor now.
  await p.evaluate(() => { card._charts.r1.v0 = NaN; card._charts.r1.v1 = undefined; });
  let r = await at(0.3); await p.mouse.move(r[0], r[1]); await p.waitForTimeout(120);
  const tip = await p.evaluate(() => { const t = card.shadowRoot.querySelector(".tip"); return { hidden: t.hidden, text: t.innerText }; });
  ok(!tip.hidden && !/invalid/i.test(tip.text) && /\d\d:\d\d/.test(tip.text) && /\d+\.\d°/.test(tip.text), "a real time: " + tip.text);
  // A saved window that is not a time: the chart opens on the default one again and draws.
  await p.evaluate(() => { card._view = { r1: { v0: NaN, v1: NaN } }; card._closeChart(); });
  await openChart(p);
  const v = await view(p);
  ok(Math.abs(v.past - 24) < 0.01 && Math.abs(v.span - 36) < 0.01, "the default window: " + JSON.stringify(v));
  ok(await p.evaluate(() => !!card.shadowRoot.querySelector("dialog.chartpop[open] .hchart svg")), "drawn");
  eq(errors, [], "no error");
});

test("tooltip far ahead without a forecast: no outdoor value (not the one of now)", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const r = await p.evaluate(() => {
    card._charts.r1.forecast = [];
    const b = card.shadowRoot.querySelector(".hchart").getBoundingClientRect();
    return [b.right - 2, b.top + 30];
  });
  await p.mouse.move(r[0], r[1]); await p.waitForTimeout(120);
  const text = await p.evaluate(() => card.shadowRoot.querySelector(".tip").innerText);
  ok(!/outdoor/i.test(text), "no outdoor 11 h ahead: " + text);
});

const ENERGY = { price: { entity: "sensor.price", high: 0.8, low: 0.3 }, pv: { entity: "sensor.pv_export", threshold: 1000 } };
const ENERGY_STATES = [["sensor.price", "0.2", { unit_of_measurement: "€/kWh" }], ["sensor.pv_export", "200", { unit_of_measurement: "W" }]];

test("energy: the high and low price and the PV surplus in a lane at the top, from the sensor history", async (p) => {
  await p.evaluate(() => { try { localStorage.removeItem("shc-hidden-series"); } catch (e) {} });
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }], energy: ENERGY, extra: ENERGY_STATES }); await openChart(p);
  const r = await p.evaluate(() => {
    const q = (s) => card.shadowRoot.querySelectorAll(s).length;
    const d = card._charts.r1;
    // Each period ends where the next value starts, and none goes past now.
    const kinds = new Set(d.energy.periods.map((x) => x[2]));
    const asked = window.calls.ws.filter((c) => c.type === "history/history_during_period").at(-1).entity_ids;
    return { lanes: q(".elane"), high: q(".ebar.high"), low: q(".ebar.low"), pv: q(".ebar.pv"), kinds: [...kinds].sort(),
      past: d.energy.periods.every(([s, e]) => s < e && e <= d.now), legend: q('[data-series="energy"]'), asked };
  });
  eq(r.lanes, 2, "a row for the price and one for the PV");
  ok(r.high > 0 && r.low > 0 && r.pv > 0, JSON.stringify(r));
  eq(r.kinds, ["high", "low", "pv"], "kinds");
  ok(r.past, "only the past");
  eq(r.legend, 1, "legend");
  ok(r.asked.includes("sensor.price") && r.asked.includes("sensor.pv_export"), "history of both sensors");
  // The legend hides the lane, and the plot takes its place again.
  await p.evaluate(() => card.shadowRoot.querySelector('[data-action="series"][data-series="energy"]').click()); await p.waitForTimeout(150);
  eq(await p.evaluate(() => card.shadowRoot.querySelectorAll(".elane, .ebar").length), 0, "hidden");
  await p.evaluate(() => card.shadowRoot.querySelector('[data-action="series"][data-series="energy"]').click()); await p.waitForTimeout(150);
  await p.evaluate(() => { localStorage.removeItem("shc-hidden-series"); });
});

test("energy: the tooltip gives the price and the surplus with their units, nothing ahead", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }], energy: ENERGY, extra: ENERGY_STATES }); await openChart(p);
  // ``t``: a time, or null for 3 hours ahead.
  const tipAt = async (t) => {
    const xy = await p.evaluate((when) => {
      const d = card._charts.r1; const b = card.shadowRoot.querySelector(".hchart").getBoundingClientRect();
      return [b.left + (b.width * ((when ?? d.now + 3 * 3600e3) - d.v0)) / (d.v1 - d.v0), b.top + 30];
    }, t);
    await p.mouse.move(xy[0], xy[1]); await p.waitForTimeout(120);
    return p.evaluate(() => card.shadowRoot.querySelector(".tip").innerText);
  };
  // In the middle of the first high price period.
  const high = await p.evaluate(() => { const [s, e] = card._charts.r1.energy.periods.find((x) => x[2] === "high" && x[0] > card._charts.r1.v0); return (s + e) / 2; });
  const past = await tipAt(high);
  ok(past.includes("Price 0.9 €/kWh · high tariff"), past);
  ok(/Solar surplus (1500|200) W/.test(past), past);
  const ahead = await tipAt(null);
  ok(!ahead.includes("Price") && !ahead.includes("Solar surplus"), ahead);
});

test("energy: only the sensors chosen; none, no lane and no legend", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }], energy: { price: null, pv: ENERGY.pv }, extra: ENERGY_STATES }); await openChart(p);
  const one = await p.evaluate(() => ({ lanes: card.shadowRoot.querySelectorAll(".elane").length, price: card.shadowRoot.querySelectorAll(".ebar.high, .ebar.low").length,
    y: [...card.shadowRoot.querySelectorAll(".ebar.pv")].every((r) => r.getAttribute("y") === "0") }));
  eq(one, { lanes: 1, price: 0, y: true }, "PV only, on the first row");
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] }); await openChart(p);
  const none = await p.evaluate(() => ({ lanes: card.shadowRoot.querySelectorAll(".elane, .ebar").length, legend: card.shadowRoot.querySelectorAll('[data-series="energy"]').length,
    asked: window.calls.ws.filter((c) => c.type === "history/history_during_period").at(-1).entity_ids.length }));
  eq(none, { lanes: 0, legend: 0, asked: 4 }, "no energy sensors");
});

test("the day on one line: its profile and the next change on the bar of the day, none under the chart", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] }); await openChart(p);
  const r = await p.evaluate(() => {
    const sr = card.shadowRoot;
    const line = sr.querySelector(".today .tlabel");
    return { meta: sr.querySelectorAll(".chart-card .meta").length, text: line && line.innerText.replace(/\s+/g, " "), bar: !!sr.querySelector(".today .tbar") };
  });
  eq(r.meta, 0, "no row under the chart");
  // After midnight (the fixture puts the change 2 h ahead) the day is said too.
  ok(r.bar && /Today · workday/.test(r.text) && /Next (\w+ )?\d\d:\d\d → Sleep/.test(r.text), JSON.stringify(r));
});

test("no profile today: the day says frost protection, with the next change, without a bar", async (p) => {
  const off = { workday: { days: "workday", enabled: false }, weekend: { days: "weekend", enabled: false } };
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", profileDays: off, attrs: { profile: null } }] });
  const r = await p.evaluate(() => {
    const sr = card.shadowRoot;
    const line = sr.querySelector(".today .tlabel");
    return { text: line && line.innerText.replace(/\s+/g, " "), bar: !!sr.querySelector(".today .tbar") };
  });
  ok(!r.bar && /Today · Frost protection/i.test(r.text), JSON.stringify(r));
});

// Each level label against the temperature line drawn under it: the points of the line inside the label.
const labelsOverLine = (p, inPopup) => p.evaluate((pop) => {
  const root = pop ? card.shadowRoot.querySelector("dialog.chartpop") : card.shadowRoot;
  const chart = root.querySelector(".hchart");
  const line = chart.querySelector(".templine");
  const m = line.getScreenCTM();
  const pts = [];
  for (let l = 0, n = line.getTotalLength(); l <= n; l += 2) {
    const q = line.getPointAtLength(l);
    pts.push([m.a * q.x + m.c * q.y + m.e, m.b * q.x + m.d * q.y + m.f]);
  }
  return [...chart.querySelectorAll(".overlay .lvl")].map((el) => {
    const r = el.getBoundingClientRect();
    return { text: el.textContent.trim(), below: el.classList.contains("below"), see: el.classList.contains("see"),
      over: pts.filter(([x, y]) => x >= r.left && x <= r.right && y >= r.top && y <= r.bottom).length };
  });
}, inPopup);

test("level labels: under their line when the temperature runs just above it, so they do not hide it (#88)", async (p) => {
  for (const temp of [21.3, 21.5, 21.8]) {
    await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: temp, target: 21 }], historyTemp: temp });
    await openChart(p);
    const labels = await labelsOverLine(p, true);
    ok(labels.length > 0, "labels shown");
    for (const l of labels) eq(l.over, 0, `${temp}: ${l.text} over the line`);
    // Just above the target the line runs where the label would be: it moves under.
    if (temp === 21.3) ok(labels.some((l) => l.below), `${temp}: a label moved under its line`);
  }
});

test("level labels: above their line as before when the temperature runs under it", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 20.5, target: 21 }], historyTemp: 20.5 });
  await openChart(p);
  const labels = await labelsOverLine(p, true);
  ok(labels.length > 0, "labels shown");
  for (const l of labels) {
    eq(l.over, 0, `${l.text} over the line`);
    // The level of the past (the expected line ahead may move the later ones).
    if (l.text.startsWith("Home")) { eq(l.below, false, `${l.text} stays above`); eq(l.see, false, `${l.text} not see-through`); }
  }
});

test("level labels: with the room going up and down around its target, a label hides at most a little of the line (#88)", async (p) => {
  for (const wave of [{ mid: 21, amp: 0.3, minutes: 50 }, { mid: 21.2, amp: 0.3, minutes: 90 }, { mid: 20.9, amp: 0.4, minutes: 70 }]) {
    await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: wave.mid, target: 21 }], historyWave: wave, historyStepMin: 5 });
    await openChart(p);
    const labels = await labelsOverLine(p, true);
    ok(labels.length > 0, "labels shown");
    // Over the line only where no place is free of it, and then the line shows through.
    for (const l of labels) if (l.over > 0) ok(l.see, `${JSON.stringify(wave)}: ${l.text} hides the line (${l.over} points)`);
  }
});

// #90: the tooltip tells how long the heating under the cursor lasted.
const tipAtBar = (p, which) => p.evaluate(async (w) => {
  const bars = [...card.shadowRoot.querySelectorAll("dialog.chartpop .heatbar:not(.future)")];
  const bar = w === "last" ? bars.at(-1) : bars.find((b) => b.getBoundingClientRect().width > 20);
  const r = bar.getBoundingClientRect();
  const chart = card.shadowRoot.querySelector("dialog.chartpop .hchart").getBoundingClientRect();
  const x = w === "last" ? r.right - 3 : r.left + r.width / 2;
  bar.ownerSVGElement.dispatchEvent(new PointerEvent("pointermove", { bubbles: true, composed: true, clientX: x, clientY: chart.top + 40, pointerType: "mouse" }));
  await sleep(150);
  const tip = card.shadowRoot.querySelector("dialog.chartpop .tip") || card.shadowRoot.querySelector(".tip");
  return tip.innerText;
}, which);

test("chart tooltip: how long the heating under the cursor lasted (#90)", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const text = await tipAtBar(p, "first");
  ok(/Heating · (1 h|5\d min|6\d min)\b/.test(text) && !/so far/.test(text), "an hour on in every three: " + text);
});

test("chart tooltip: heating still going says how long so far (#90)", async (p) => {
  await mount(p, {}, { rooms: R1, heatingFor: 40 }); await openChart(p);
  const text = await tipAtBar(p, "last");
  ok(/Heating · (3\d|4\d) min so far/.test(text), "on for the last 40 min: " + text);
});

test("chart tooltip: the heating expected ahead says how long it is expected to last (#90)", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", current: 17, target: 21 }] }); await openChart(p);
  const text = await p.evaluate(async () => {
    const bar = card.shadowRoot.querySelector("dialog.chartpop .heatbar.future");
    if (!bar) return "no expected heating";
    const r = bar.getBoundingClientRect();
    const chart = card.shadowRoot.querySelector("dialog.chartpop .hchart").getBoundingClientRect();
    bar.ownerSVGElement.dispatchEvent(new PointerEvent("pointermove", { bubbles: true, composed: true, clientX: r.left + r.width / 2, clientY: chart.top + 40, pointerType: "mouse" }));
    await sleep(150);
    const tip = card.shadowRoot.querySelector("dialog.chartpop .tip");
    return tip.innerText.replace(/\n/g, " / ");
  });
  ok(/Heating · predicted · (\d+ h( \d+ min)?|\d+ min)/.test(text), text);
});

// The tooltip stays on the screen and in the chart box wherever the pointer is.
const tipSweep = (p) => p.evaluate(async () => {
  const sr = card.shadowRoot;
  const hc = sr.querySelector("dialog.chartpop .hchart");
  const svg = hc.querySelector("svg");
  const r = hc.getBoundingClientRect();
  const box = hc.parentElement.getBoundingClientRect();
  const screen = document.documentElement.clientWidth;
  const out = [];
  let shown = 0;
  for (let i = 0; i <= 50; i++) {
    const x = r.left + (r.width * i) / 50;
    svg.dispatchEvent(new PointerEvent("pointermove", { bubbles: true, composed: true, clientX: x, clientY: r.top + 40, pointerType: "touch" }));
    await new Promise((res) => setTimeout(res, 15));
    const tip = sr.querySelector("dialog.chartpop .tip");
    if (tip.hidden) continue;
    shown++;
    const t = tip.getBoundingClientRect();
    if (t.left < Math.max(0, box.left) - 0.5 || t.right > Math.min(screen, box.right) + 0.5)
      out.push(`${i * 2}%: ${Math.round(t.left)}–${Math.round(t.right)} outside ${Math.round(Math.max(0, box.left))}–${Math.round(Math.min(screen, box.right))}`);
  }
  return { shown, out };
});

for (const width of [360, 400]) {
  test(`chart tooltip stays on the screen of a ${width} px phone, with a long heating line`, async (p) => {
    await mount(p, {}, { rooms: R1, heatingFor: 185 }); await openChart(p);
    const { shown, out } = await tipSweep(p);
    ok(shown > 40, `tooltip shown at ${shown} of 51 places`);
    eq(out, [], "never outside");
  }, { touch: true, viewport: { width, height: 800 } });
}

test("chart tooltip on a wide screen: right of the pointer in the first 60 %, left after", async (p) => {
  await mount(p, {}, { rooms: R1 }); await openChart(p);
  const { out } = await tipSweep(p);
  eq(out, [], "never outside");
  const sides = await p.evaluate(async () => {
    const sr = card.shadowRoot;
    const hc = sr.querySelector("dialog.chartpop .hchart");
    const r = hc.getBoundingClientRect();
    const at = async (f) => {
      const x = r.left + r.width * f;
      hc.querySelector("svg").dispatchEvent(new PointerEvent("pointermove", { bubbles: true, composed: true, clientX: x, clientY: r.top + 40, pointerType: "mouse" }));
      await new Promise((res) => setTimeout(res, 30));
      const t = sr.querySelector("dialog.chartpop .tip").getBoundingClientRect();
      return t.left >= x ? "right" : t.right <= x ? "left" : "over";
    };
    return [await at(0.3), await at(0.55), await at(0.7)];
  });
  eq(sides, ["right", "right", "left"], "as before on a wide screen");
});
