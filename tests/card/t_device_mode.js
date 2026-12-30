// A thermostat set by hand to cool (dry, fan only) is left alone, and the room says so.
const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };

test("reason: a split set to cool by hand, by its name and mode", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Living", reasonKey: "device_mode" }] });
  const t = await p.evaluate(() => {
    card._hass.states["climate.split"] = { entity_id: "climate.split", state: "cool", attributes: { friendly_name: "Split" } };
    card._hass.formatEntityState = (s, v) => ({ cool: "Cool", dry: "Dry" })[v ?? s.state] || v;
    return card._reasonText({ reason_key: "device_mode", reason_params: { entity: "climate.split", mode: "cool" }, preset_names: {}, offsets: [] });
  });
  eq(t, "Split is on Cool, set by hand: SHC leaves it alone", t);
});
