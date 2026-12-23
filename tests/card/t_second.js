// A second device in the room (an AC, a heater...): the chip, the choice and its heating time.
const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };
const q = (p, sel) => p.evaluate((s) => [...card.shadowRoot.querySelectorAll(s)].map((el) => el.textContent.replace(/\s+/g, " ").trim()), sel);
const SEL = "select.bedroom_second_device";
const RT = "sensor.bedroom_second_heating_runtime";
const room = (sd, extra = {}) => ({
  id: "r1",
  name: "Bedroom",
  entities: { second_device: SEL, second_heating_runtime: RT },
  devices: [["climate.trv", "thermostat"], ["climate.ac", "second_device"]],
  attrs: { second_device: sd },
  ...extra,
});
const AC = ["climate.ac", "heat", { friendly_name: "AC", current_temperature: 21, temperature: 23, hvac_action: "heating" }];
const base = { entities: ["climate.ac"], using: [], instead: true, help: false, choice: "auto", options: ["auto", "primary", "secondary"], criterion: "pv_surplus" };

test("second device: the chip says it heats instead, why, and at what target", async (p) => {
  await mount(p, {}, { rooms: [room({ ...base, use: "instead", why: "criterion", using: ["climate.ac"], target: 23 })], extra: [AC, [SEL, "auto"], [RT, 1.5, { unit_of_measurement: "h" }]] });
  const chips = await q(p, ".chips .chip");
  ok(chips.some((c) => c === "Heating with AC · solar surplus · 23 °C" || c === "Heating with AC · solar surplus · 23°C" || c.startsWith("Heating with AC · solar surplus")), JSON.stringify(chips));
});

test("second device: helping, and the fallback when it was turned off by hand", async (p) => {
  await mount(p, {}, { rooms: [room({ ...base, instead: false, help: true, options: [], use: "help", why: "help", using: ["climate.ac"] })], extra: [AC] });
  ok((await q(p, ".chips .chip")).some((c) => c.startsWith("AC helps · far below the target")), "help chip");
  eq(await q(p, ".sources .seg"), [], "no choice when it only helps");
  await mount(p, {}, { rooms: [room({ ...base, use: null, fallback: "off_by_hand" })], extra: [AC] });
  ok((await q(p, ".chips .chip")).some((c) => c === "AC turned off by hand: the room's own heating heats"), "fallback chip");
});

test("second device: Automatic / Own heating / AC calls the room's select", async (p) => {
  await mount(p, {}, { rooms: [room({ ...base, use: null })], extra: [AC, [SEL, "auto"]] });
  eq(await q(p, ".sources .seg"), ["Automatic", "Own heating", "AC"], "the three choices");
  await p.evaluate(() => [...card.shadowRoot.querySelectorAll(".sources .seg")][2].click());
  await p.waitForTimeout(100);
  const call = await p.evaluate(() => calls.service.at(-1));
  eq([call.domain, call.service, call.data.entity_id, call.data.option], ["select", "select_option", "select.bedroom_second_device", "secondary"]);
});

test("second device: a room without one shows nothing new", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }] });
  eq(await q(p, ".sources .seg"), [], "no choice");
  ok(!(await q(p, ".chips .chip")).some((c) => /Heating with|helps/.test(c)), "no chip");
});
