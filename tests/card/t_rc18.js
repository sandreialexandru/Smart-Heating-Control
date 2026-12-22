// 2.7.3rc18: the heating time never shows "60 min", and a month of the statistics ends with the month.
const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };

test("heating time: the minutes are rounded before the hours", async (p) => {
  await mount(p, {}, {});
  const texts = await p.evaluate(() => {
    const out = {};
    for (const v of [1.995, 0.999, 2.5, 0.25, 0]) {
      card._runtimeValue = () => v;
      out[v] = card._runtimeText("x");
    }
    return out;
  });
  eq(texts["1.995"], "2 h 00 min", "1.995 h");
  eq(texts["0.999"], "1 h 00 min", "0.999 h");
  eq(texts["2.5"], "2 h 30 min", "2.5 h");
  eq(texts["0.25"], "15 min", "0.25 h");
  eq(texts["0"], "0 min", "0 h");
});

test("statistics: a month ends where the next one starts", async (p) => {
  await p.evaluate((h) => mountPanel(h, {}), {});
  await p.waitForTimeout(250);
  const r = await p.evaluate(() => {
    const nov = new Date(2026, 10, 1).getTime();
    const dec = new Date(2026, 11, 1).getTime();
    const feb = new Date(2027, 1, 1).getTime();
    const mar = new Date(2027, 2, 1).getTime();
    const day = new Date(2026, 10, 30).getTime();
    return {
      shown: panel._statsPeriodEnd(nov, "month", [nov, dec]),
      last: panel._statsPeriodEnd(feb, "month", [feb]),
      day: panel._statsPeriodEnd(day, "day", [day]),
      dec, mar, dayEnd: day + 864e5,
    };
  });
  eq(r.shown, r.dec, "November ends on 1 December (the next bar)");
  eq(r.last, r.mar, "February, the last bar: 28 days");
  eq(r.day, r.dayEnd, "a day");
});
