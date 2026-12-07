const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };
const open = (p) => p.evaluate(() => card.shadowRoot.querySelector('[data-key="chart-r1"]').click());
test("leaving the dashboard with the chart open and coming back later: closed", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] }); await open(p); await p.waitForTimeout(250);
  const r = await p.evaluate(async () => {
    const host = document.getElementById("host"); host.removeChild(card); await sleep(1300);
    host.appendChild(card); card.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom" }], tick: 5 }); await sleep(150);
    return !!card.shadowRoot.querySelector("dialog.chartpop");
  });
  eq(r, false, "chart window popped up again");
});
test("a card moved to another column keeps the chart open and modal", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] }); await open(p); await p.waitForTimeout(250);
  const r = await p.evaluate(async () => {
    const host = document.getElementById("host"); const other = document.createElement("div"); document.body.appendChild(other);
    other.appendChild(card); await sleep(1300);
    const d = card.shadowRoot.querySelector("dialog.chartpop"); return d ? d.matches(":modal") : null;
  });
  eq(r, true, "chart kept and modal");
});

test("a pan let go outside the card ends once; a card taken off the page no longer listens", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  const r = await p.evaluate(async () => {
    let calls = 0;
    card._pointerUp = () => { calls += 1; card._pan = null; };
    const up = (target) => target.dispatchEvent(new PointerEvent("pointerup", { bubbles: true, composed: true }));
    // Outside the card: the window ends the pan.
    card._pan = {}; up(document.body); const outside = calls;
    // Inside the card: only the card's own listener, not a second time from the window.
    card._pan = {}; up(card.shadowRoot.querySelector("ha-card, div") || card.shadowRoot.firstElementChild); const inside = calls - outside;
    // Taken off the page: the window no longer reaches it.
    const host = card.parentNode; host.removeChild(card);
    card._pan = {}; up(document.body); const removed = calls - outside - inside;
    host.appendChild(card);
    card._pan = {}; up(document.body); const back = calls - outside - inside - removed;
    card._pan = null;
    return { outside, inside, removed, back };
  });
  eq(r, { outside: 1, inside: 1, removed: 0, back: 1 }, "pointerup handling");
});

// #89: the panel in a tab left in the background, its history read again just when the connection is down.
const R1 = [{ id: "r1", name: "Bedroom" }];
const histCalls = (p) => p.evaluate(() => (calls.ws || []).filter((m) => m.type === "history/history_during_period").length);
const failNow = (p, fails) => p.evaluate((f) => { card.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom" }], historyFails: f, tick: Date.now() % 1e6 }); }, fails);
const dueNow = (p, ago) => p.evaluate((ms) => { card._hist.r1.at = Date.now() - ms; card._lastKey = ""; card._render(); }, ago);

test("a failed refresh of the chart keeps what was drawn, without the warning (#89)", async (p) => {
  await mount(p, {}, { rooms: R1 }); await open(p); await p.waitForTimeout(400);
  const before = await p.evaluate(() => card._hist.r1.temp.length);
  ok(before > 0, "history read");
  await failNow(p, true);
  await dueNow(p, 6 * 60e3); await p.waitForTimeout(300);
  const r = await p.evaluate(() => ({ temp: card._hist.r1.temp.length, retry: !!card._hist.r1.retry, failed: !!card._hist.r1.failed,
    warn: !!card.shadowRoot.querySelector("dialog.chartpop .hint.warn") }));
  eq(r, { temp: before, retry: true, failed: false, warn: false }, "kept, asked again soon");
});

test("a failed read is asked again after 30 s, not after 5 minutes (#89)", async (p) => {
  await mount(p, {}, { rooms: R1, historyFails: true }); await open(p); await p.waitForTimeout(400);
  ok(await p.evaluate(() => !!card.shadowRoot.querySelector("dialog.chartpop .hint.warn")), "nothing read: the warning");
  const n0 = await histCalls(p);
  await dueNow(p, 20e3); await p.waitForTimeout(200);
  eq(await histCalls(p), n0, "not yet after 20 s");
  await failNow(p, false);
  await dueNow(p, 31e3); await p.waitForTimeout(400);
  ok((await histCalls(p)) > n0, "asked again after 30 s");
  ok(await p.evaluate(() => !card.shadowRoot.querySelector("dialog.chartpop .hint.warn") && card._hist.r1.temp.length > 0), "read, warning gone");
});

test("back on the tab: what failed is asked again at once (#89)", async (p) => {
  await mount(p, {}, { rooms: R1, historyFails: true }); await open(p); await p.waitForTimeout(400);
  const n0 = await histCalls(p);
  await failNow(p, false);
  await p.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await p.waitForTimeout(400);
  ok((await histCalls(p)) > n0, "asked again");
  ok(await p.evaluate(() => card._hist.r1.temp.length > 0 && !card.shadowRoot.querySelector("dialog.chartpop .hint.warn")), "drawn");
});

test("panel: a failed refresh of the statistics, the history and the next days keeps what was read (#89)", async (p) => {
  await p.evaluate((h) => mountPanel(h), { rooms: R1 }); await p.waitForTimeout(400);
  const r = await p.evaluate(async () => {
    const out = {};
    for (const [tab, name] of [["stats", "_historyLog"], ["week", "_weekLog"]]) {
      panel._tab = tab; panel._lastKey = ""; panel._render(); await sleep(400);
      const had = !!panel[name]?.data;
      panel.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom" }], historyFails: true, tick: Date.now() % 1e6 });
      if (panel[name]) panel[name].at = 0;
      panel._lastKey = ""; panel._render(); await sleep(400);
      out[name] = { had, kept: !!panel[name]?.data, retry: !!panel[name]?.retry };
      panel.hass = makeHass({ rooms: [{ id: "r1", name: "Bedroom" }], tick: Date.now() % 1e6 });
    }
    return out;
  });
  ok(Object.values(r).every((v) => v.had), "read first: " + JSON.stringify(r));
  for (const [name, v] of Object.entries(r)) eq(v, { had: true, kept: true, retry: true }, name);
});
