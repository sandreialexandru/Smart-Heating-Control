// Details, buttons, quick set and the schedule editor.
const mount = async (p, config, hass) => { await p.evaluate(([c, h]) => mount(c, h), [config, hass]); await p.waitForTimeout(200); };
const click = (p, sel) => p.evaluate((s) => { const el = card.shadowRoot.querySelector(s); if (!el) throw new Error("no " + s); el.click(); }, sel);
const services = (p) => p.evaluate(() => calls.service);
const R = [{ id: "r1", name: "Bedroom", humidity: 62, wall: 84.4 }];

test("reset learning asks to confirm, then presses the button", async (p) => {
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="details-r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="confirm-press"][data-entity$="reset_learning"]'); await p.waitForTimeout(100);
  eq((await services(p)).length, 0, "no call on first click");
  ok(await p.evaluate(() => card.shadowRoot.querySelector('[data-action="confirm-press"][data-entity$="reset_learning"]').classList.contains("soft-warn")), "confirm shown");
  await click(p, '[data-action="confirm-press"][data-entity$="reset_learning"]'); await p.waitForTimeout(100);
  eq(await services(p), [{ domain: "button", service: "press", data: { entity_id: "button.bedroom_reset_learning" } }], "press");
});

test("reset confirmation expires after a few seconds", async (p) => {
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="details-r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="confirm-press"][data-entity$="reset_learning"]'); await p.waitForTimeout(4300);
  ok(!(await p.evaluate(() => card.shadowRoot.querySelector('[data-action="confirm-press"][data-entity$="reset_learning"]').classList.contains("soft-warn"))), "still confirming");
  await click(p, '[data-action="confirm-press"][data-entity$="reset_learning"]'); await p.waitForTimeout(100);
  eq((await services(p)).length, 0, "a single click after it expired must not reset");
});

test("learning rows open the sensor (more info)", async (p) => {
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="details-r1"]'); await p.waitForTimeout(100);
  const id = await p.evaluate(() => new Promise((res) => {
    card.addEventListener("hass-more-info", (e) => res(e.detail.entityId), { once: true });
    [...card.shadowRoot.querySelectorAll(".ltile")].find((x) => x.innerText.includes("Weather curve")).click();
  }));
  eq(id, "sensor.bedroom_heating_rate", "entity");
});

test("quick set: a level for 2 hours calls set_override", async (p) => {
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="quick-r1"]'); await p.waitForTimeout(100);
  await p.evaluate(() => { const h = card.shadowRoot.querySelector('input[data-quick="hours"][data-room="r1"]'); if (h) { h.value = "2"; h.dispatchEvent(new Event("change", { bubbles: true })); } });
  await click(p, '[data-action="quick-preset"][data-preset="eco"]'); await p.waitForTimeout(100);
  const s = (await services(p)).at(-1);
  ok(s && s.domain === "advanced_climate" && s.service === "set_override" && s.data.preset === "eco" && s.data.room === "r1", JSON.stringify(s));
});

test("a failing service does not break the card (Home Assistant shows its own error)", async (p) => {
  await mount(p, {}, { rooms: R, serviceFails: true }); await click(p, '[data-key="quick-r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="quick-preset"][data-preset="eco"]'); await p.waitForTimeout(150);
  ok((await p.evaluate(() => card.shadowRoot.querySelector("ha-card").innerText)).includes("Bedroom"), "card still there");
  await click(p, '[data-key="chart-r1"]'); await p.waitForTimeout(250);
  ok(await p.evaluate(() => !!card.shadowRoot.querySelector("dialog.chartpop")), "chart still opens");
});

test("schedule editor: edit, move nothing, save sends both profiles with their days", async (p) => {
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="sched-r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="edit"][data-room="r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="save"][data-room="r1"]'); await p.waitForTimeout(150);
  const s = (await services(p)).at(-1);
  ok(s.service === "set_schedule", "service");
  eq(Object.keys(s.data.profiles), ["workday", "weekend"], "profiles");
  eq(s.data.profile_days.workday, { days: "workday", enabled: true }, "days kept");
});

// Tap the bar of a profile at a fraction of the day (0 = 00:00, 1 = 24:00).
const tapBar = async (p, sel, f) => {
  const r = await p.evaluate((s) => { const el = card.shadowRoot.querySelector(s); el.scrollIntoView({ block: "center" });
    const b = el.getBoundingClientRect(); return { x: b.left, y: b.top, w: b.width, h: b.height }; }, sel);
  await p.mouse.click(r.x + r.w * f, r.y + r.h / 2); await p.waitForTimeout(120);
};
const openRows = (p) => p.evaluate(() => [...card.shadowRoot.querySelectorAll('.profile.edit:not(.closed) input[data-field="time"]')].map((i) => i.dataset.profile + " " + i.value));

test("schedule: a tap on the bar of a profile edits that profile, the others stay bars", async (p) => {
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="sched-r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="sched-pick"][data-profile="weekend"]'); await p.waitForTimeout(150);
  eq(await openRows(p), ["weekend 00:00", "weekend 08:00", "weekend 23:00"], "weekend open");
  eq(await p.evaluate(() => card.shadowRoot.querySelectorAll(".profile.edit.closed").length), 1, "workday a bar");
  await click(p, '.profile.edit.closed [data-action="sched-pick"][data-profile="workday"]'); await p.waitForTimeout(150);
  eq((await openRows(p))[1], "workday 06:00", "workday open now");
  // Saving still sends every profile.
  await click(p, '[data-action="save"][data-room="r1"]'); await p.waitForTimeout(150);
  eq(Object.keys((await services(p)).at(-1).data.profiles), ["workday", "weekend"], "both saved");
});

test("schedule: a tap on a part of the bar changes its level, adds a change there (5 minutes), removes one", async (p) => {
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="sched-r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="edit"][data-room="r1"]'); await p.waitForTimeout(120);
  const bar = '.profile.edit:not(.closed) .sbar[data-bar="workday"]';
  // 12:00 is in the home part (06:00 – 22:00): its level becomes eco.
  await tapBar(p, bar, 0.5);
  ok(await p.evaluate(() => !!card.shadowRoot.querySelector(".segpop")), "menu");
  await click(p, '.segpop [data-action="seg-level"][data-preset="eco"]'); await p.waitForTimeout(100);
  eq(await p.evaluate(() => card._draft.workday.map((x) => x.time + " " + x.preset)), ["00:00 sleep", "06:00 eco", "22:00 sleep"], "level");
  // A tap at 17:02 offers a new change at 17:00 (5 minutes), with the level of that part.
  await tapBar(p, bar, (17 * 60 + 2) / 1440);
  ok((await p.evaluate(() => card.shadowRoot.querySelector('.segpop [data-action="seg-split"]').innerText)).includes("17:00"), "17:00");
  await click(p, '.segpop [data-action="seg-split"]'); await p.waitForTimeout(100);
  eq(await p.evaluate(() => card._draft.workday.map((x) => x.time + " " + x.preset).sort()), ["00:00 sleep", "06:00 eco", "17:00 eco", "22:00 sleep"], "split");
  // Removing the change at 06:00: the part goes back to the level before it.
  await tapBar(p, bar, 9 / 24);
  await click(p, '.segpop [data-action="seg-del"]'); await p.waitForTimeout(100);
  eq(await p.evaluate(() => card._draft.workday.map((x) => x.time).sort()), ["00:00", "17:00", "22:00"], "removed");
});

test("schedule: about when the optimal start begins, before a warmer level only, from the learned model", async (p) => {
  const marks = async (room) => {
    await mount(p, {}, { rooms: [{ ...R[0], ...room }] }); await click(p, '[data-key="sched-r1"]'); await p.waitForTimeout(100);
    return p.evaluate(() => [...card.shadowRoot.querySelectorAll('.sbar.ro[data-profile="workday"] .pmark')].map((m) => m.getAttribute("title")));
  };
  const on = await marks({});
  // Workday: sleep 18.5° until 06:00, then home 21° (warmer): one mark, before 06:00; 22:00 is colder.
  eq(on.length, 1, JSON.stringify(on));
  const time = /about (\d\d):(\d\d)/.exec(on[0]);
  const at = Number(time[1]) * 60 + Number(time[2]);
  ok(at < 360 && at >= 360 - 180, on[0]);
  eq((await marks({ optimalMax: null })).length, 0, "optimal start off");
  eq((await marks({ learned: false })).length, 0, "not learned");
  // With the optimal stop: also before the cooler level, striped the other way.
  const both = await marks({ optimalStop: 30 });
  eq(both.length, 2, JSON.stringify(both));
  const stop = both.find((t) => /goes down about/.test(t));
  const st = /about (\d\d):(\d\d)/.exec(stop || "");
  const sat = st ? Number(st[1]) * 60 + Number(st[2]) : -1;
  ok(sat < 22 * 60 && sat >= 22 * 60 - 30, stop);
  // The today bar shows them too.
  ok((await p.evaluate(() => card.shadowRoot.querySelectorAll(".tbar .pmark").length)) >= 1, "on the today bar");
});

test("schedule editor while a chart was open and closed again", async (p) => {
  await mount(p, {}, { rooms: R });
  await click(p, '[data-key="chart-r1"]'); await p.waitForTimeout(250);
  await p.keyboard.press("Escape"); await p.waitForTimeout(100);
  await click(p, '[data-key="sched-r1"]'); await click(p, '[data-action="edit"][data-room="r1"]'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => !!card.shadowRoot.querySelector('[data-action="save"][data-room="r1"]')), "editor open");
});

test("level number change sends number.set_value", async (p) => {
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="levels-r1"]').catch(() => {}); await p.waitForTimeout(100);
  const done = await p.evaluate(() => {
    const inp = card.shadowRoot.querySelector('input[data-entity^="number."]');
    if (!inp) return false;
    inp.value = "20.5"; inp.dispatchEvent(new Event("change", { bubbles: true })); return inp.dataset.entity;
  });
  ok(done, "level input found");
  await p.waitForTimeout(100);
  const s = (await services(p)).at(-1);
  ok(s && s.domain === "number" && s.service === "set_value" && s.data.value === 20.5, JSON.stringify(s));
});

test("mold badge on the open room shows the alert text", async (p) => {
  await mount(p, {}, { rooms: [{ ...R[0], alerts: [{ code: "mold_risk", params: { surface: 84, humidity: 62 }, room: "r1", message: "m" }] }] });
  const t = await p.evaluate(() => { const i = card.shadowRoot.querySelector('.pill ha-icon[icon="mdi:water-alert-outline"]'); return i ? i.parentElement.title : null; });
  ok(t && t.includes("84"), "badge: " + t);
});

test("open room: the header pill shows only the level; the device chip only when it reads otherwise", async (p) => {
  const room = { ...R[0], climates: ["climate.trv"], source: "climate" };
  const chip = async (temp) => {
    await mount(p, {}, { rooms: [room], extra: [["climate.trv", "heat", { current_temperature: temp }]] });
    return p.evaluate(() => ({
      pill: card.shadowRoot.querySelector(".room-head .pill.rule")?.innerText.trim(),
      device: [...card.shadowRoot.querySelectorAll(".chips .chip")].map((c) => c.innerText.trim()).filter((t) => /Device/.test(t)),
    }));
  };
  const same = await chip(20.2);
  eq(same.pill, "Home", "only the level");
  eq(same.device.length, 0, "the same as the room: no chip");
  const other = await chip(21.7);
  eq(other.device.length, 1, "otherwise: the chip " + JSON.stringify(other.device));
});

test("a band asks for a reload when the integration serves another version than the page runs", async (p) => {
  await mount(p, {}, { rooms: [{ ...R[0], integrationVersion: "9.9.9" }] });
  const r = await p.evaluate(() => [card._reloadBanner("9.9.8"), card._reloadBanner("9.9.9"), card._reloadBanner(null)]);
  ok(/reload the page/.test(r[0]) && /data-action="reload-page"/.test(r[0]), r[0]);
  eq([r[1], r[2]], ["", ""], "same version, or the version of the page unknown: nothing");
  await mount(p, {}, { rooms: R });
  eq(await p.evaluate(() => card._reloadBanner("9.9.8")), "", "an older integration (no version): nothing");
});

test("buttons have one height, with or without an icon", async (p) => {
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="sched-r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="edit"][data-room="r1"]'); await p.waitForTimeout(150);
  const h = await p.evaluate(() => ({
    cancel: card.shadowRoot.querySelector('[data-action="cancel"]').getBoundingClientRect().height,
    save: card.shadowRoot.querySelector('[data-action="save"]').getBoundingClientRect().height,
  }));
  eq(Math.round(h.cancel), Math.round(h.save), "Cancel as tall as Save");
  // The name of a new profile and Add profile on one line.
  const al = await p.evaluate(() => {
    const i = card.shadowRoot.querySelector("input.newprofile").getBoundingClientRect();
    const b = card.shadowRoot.querySelector('[data-action="add-profile"]').getBoundingClientRect();
    return [Math.round(i.bottom), Math.round(b.bottom)];
  });
  eq(al[0], al[1], "Add profile on the line of the name field");
  // The mouse over a bar in edit mode: the time there, in 5-minute steps, in a bubble.
  const bar = await p.evaluateHandle(() => card.shadowRoot.querySelector(".profile.edit:not(.closed) .sbar"));
  await bar.scrollIntoViewIfNeeded();
  const r = await bar.boundingBox();
  await p.mouse.move(r.x + r.width * (8.93 / 24), r.y + r.height / 2); await p.waitForTimeout(100);
  const t = await p.evaluate(() => {
    const m = card.shadowRoot.querySelector(".shover");
    return m ? [m.dataset.t, getComputedStyle(m, "::after").content] : null;
  });
  eq(t, ["08:55", '"08:55"'], "the time under the mouse");
});

test("level fields fit their value next to the arrows", async (p) => {
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="levels-r1"]'); await p.waitForTimeout(100);
  const free = await p.evaluate(() => {
    const ctx = document.createElement("canvas").getContext("2d");
    return [...card.shadowRoot.querySelectorAll(".numfield.level input")].map((inp) => {
      const cs = getComputedStyle(inp);
      ctx.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
      // The arrows of a number field take up to about 1.5em in Firefox.
      return inp.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - 1.5 * parseFloat(cs.fontSize) - ctx.measureText("19.5").width;
    });
  });
  ok(free.length > 0 && free.every((f) => f >= 0), "room left: " + free.map((f) => f.toFixed(1)).join(", "));
});

test("set for a while on a narrow card: the values fit their fields, Set is a plain button", async (p) => {
  await p.evaluate(() => { document.getElementById("host").style.maxWidth = "300px"; });
  await mount(p, {}, { rooms: R }); await click(p, '[data-key="quick-r1"]'); await p.waitForTimeout(100);
  const r = await p.evaluate(() => {
    const ctx = document.createElement("canvas").getContext("2d");
    const room = (inp, text) => {
      const cs = getComputedStyle(inp);
      ctx.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
      const free = inp.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
      return free - ctx.measureText(text).width;
    };
    const q = (k) => card.shadowRoot.querySelector(`input[data-quick="${k}"][data-room="r1"]`);
    const arrows = [q("temp"), q("hours")].map((i) => getComputedStyle(i).appearance).join();
    return { arrows, temp: room(q("temp"), "100.5"), hours: room(q("hours"), q("hours").placeholder),
      btn: card.shadowRoot.querySelector('[data-action="quick-temp"]').className.trim() };
  });
  eq(r.arrows, "textfield,textfield", "no arrows over the value");
  ok(r.temp >= 0, "temperature cut: " + r.temp);
  ok(r.hours >= 0, "hours cut: " + r.hours);
  eq(r.btn, "btn", "Set like the other buttons");
  // Read left to right: the temperature, the hours, then Set.
  const order = await p.evaluate(() =>
    [...card.shadowRoot.querySelector(".quickset").children].map((n) => n.dataset.action || n.querySelector("input")?.dataset.quick)
  );
  eq(order, ["temp", "hours", "quick-temp"], "Set last");
});

// Set for a while with only the hours: the current manual change lasts that long from now.
const quickSet = async (p, temp, hours) => {
  await click(p, '[data-key="quick-r1"]'); await p.waitForTimeout(100);
  await p.evaluate(([t, h]) => {
    const q = (k) => card.shadowRoot.querySelector(`input[data-quick="${k}"][data-room="r1"]`);
    q("temp").value = t; q("hours").value = h;
  }, [temp, hours]);
  await click(p, '[data-action="quick-temp"][data-room="r1"]'); await p.waitForTimeout(120);
};
const note = (p) => p.evaluate(() => card.shadowRoot.querySelector(".qnote")?.textContent || null);

test("set for a while: only the hours keep the level of the manual change", async (p) => {
  await mount(p, {}, { rooms: [{ ...R[0], state: "manual_override", override: { origin: "card", until: null, preset: "comfort", temperature: 22 } }] });
  await quickSet(p, "", "2");
  eq(await services(p), [{ domain: "advanced_climate", service: "set_override", data: { room: "r1", preset: "comfort", duration_hours: 2 } }], "call");
  eq(await note(p), null, "no note");
});

test("set for a while: only the hours keep the temperature of a manual change without a level", async (p) => {
  await mount(p, {}, { rooms: [{ ...R[0], state: "manual_override", override: { origin: "device", until: null, preset: null, temperature: 23.5 } }] });
  await quickSet(p, "", "1.5");
  eq(await services(p), [{ domain: "advanced_climate", service: "set_override", data: { room: "r1", temperature: 23.5, duration_hours: 1.5 } }], "call");
});

test("set for a while: only the hours without a manual change say so instead of doing nothing", async (p) => {
  await mount(p, {}, { rooms: R });
  await quickSet(p, "", "2");
  eq((await services(p)).length, 0, "no call");
  eq(await note(p), "No manual change to extend: type a temperature or pick a level.", "note");
  ok(await p.evaluate(() => card.shadowRoot.querySelector('input[data-quick="hours"][data-room="r1"]').value === "2"), "the hours stay typed");
});

test("set for a while: nothing typed asks for a temperature", async (p) => {
  await mount(p, {}, { rooms: [{ ...R[0], state: "manual_override", override: { origin: "card", until: null, preset: "comfort", temperature: 22 } }] });
  await quickSet(p, "", "");
  eq((await services(p)).length, 0, "no call");
  eq(await note(p), "Type a temperature or pick a level.", "note");
});

test("set for a while: a temperature with hours is sent as before", async (p) => {
  await mount(p, {}, { rooms: R });
  await quickSet(p, "22.5", "3");
  eq(await services(p), [{ domain: "advanced_climate", service: "set_override", data: { room: "r1", temperature: 22.5, duration_hours: 3 } }], "call");
});

test("alerts: a silent sensor says whether it is left out or still controls the room", async (p) => {
  await mount(p, {}, { rooms: [R[0]] });
  const texts = await p.evaluate(() =>
    [true, false].map((left_out) =>
      card._alertText({ code: "sensor_silent", params: { entity: "sensor.room_temp", hours: "12", left_out }, message: "m" })
    )
  );
  ok(texts[0].includes("sensor.room_temp has sent no temperature for more than 12 h; it is left out until it reports again."), "left out: " + texts[0]);
  ok(texts[1].includes("sensor.room_temp has sent no temperature for more than 12 h; the room is controlled by an old value."), "still controls: " + texts[1]);
});

test("the schedule copied to other rooms of the house: only the rooms whose schedule can be written; each one replaced", async (p) => {
  const rooms = [
    { id: "r1", name: "Bedroom" },
    { id: "r2", name: "Kid" },
    { id: "r3", name: "Living", scheduleEditable: false },
  ];
  await mount(p, {}, { rooms });
  await click(p, '[data-key="sched-r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="copy-open"][data-room="r1"]'); await p.waitForTimeout(100);
  const box = await p.evaluate(() => ({
    rooms: [...card.shadowRoot.querySelectorAll("[data-copyto]")].map((c) => c.dataset.copyto),
    disabled: card.shadowRoot.querySelector('[data-action="copy-run"]').disabled,
  }));
  eq(box, { rooms: ["r2"], disabled: true }, "the other rooms that can take it; nothing chosen yet");
  await click(p, '[data-copyto="r2"]'); await p.waitForTimeout(100);
  await p.evaluate(() => { window.calls.service = []; });
  await click(p, '[data-action="copy-run"]'); await p.waitForTimeout(200);
  const sent = await p.evaluate(() => window.calls.service);
  eq(sent.length, 1, "one call");
  eq([sent[0].service, sent[0].data.room, Object.keys(sent[0].data.profiles), sent[0].data.profile_days.weekend],
    ["set_schedule", "r2", ["workday", "weekend"], { days: "weekend", enabled: true }], "the profiles and their days of the room");
  const after = await p.evaluate(() => ({
    box: !!card.shadowRoot.querySelector(".copybox"),
    done: card.shadowRoot.querySelector('[data-section="sched-r1"] .hint.ok:last-of-type')?.innerText || [...card.shadowRoot.querySelectorAll('[data-section="sched-r1"] .hint.ok')].map((h) => h.innerText).join("|"),
  }));
  ok(!after.box && /Copied to: Kid/.test(after.done), "said so: " + after.done);
  // Closing the schedule ends the message.
  await click(p, '[data-key="sched-r1"]'); await p.waitForTimeout(80);
  await click(p, '[data-key="sched-r1"]'); await p.waitForTimeout(80);
  eq(await p.evaluate(() => /Copied to/.test(card.shadowRoot.querySelector('[data-section="sched-r1"]').innerText)), false, "gone after closing the schedule");
});

test("a copy that a room refuses: the error, and that room stays chosen", async (p) => {
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom" }, { id: "r2", name: "Kid" }, { id: "r3", name: "Office" }], serviceFailsFor: "r3" });
  await click(p, '[data-key="sched-r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="copy-open"][data-room="r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-copyto="r2"]'); await p.waitForTimeout(50);
  await click(p, '[data-copyto="r3"]'); await p.waitForTimeout(50);
  await click(p, '[data-action="copy-run"]'); await p.waitForTimeout(200);
  const r = await p.evaluate(() => ({
    error: card.shadowRoot.querySelector('[data-section="sched-r1"] .error')?.innerText || "",
    chosen: [...card.shadowRoot.querySelectorAll("[data-copyto]")].filter((c) => c.checked).map((c) => c.dataset.copyto),
    text: card.shadowRoot.querySelector('[data-section="sched-r1"]').innerText,
  }));
  ok(/boom/.test(r.error) || /boom/.test(r.text), "the error: " + r.error);
  eq(r.chosen, ["r3"], "the room that refused stays chosen");
  ok(/Copied to: Kid/.test(r.text), "the one that took it");
});

test("details: since when the room asks for heat and heats; the house: since when and its heat source (#30)", async (p) => {
  // At noon: 90 minutes earlier is still today (after midnight the time would carry the day).
  const noon = new Date(); noon.setHours(12, 0, 0, 0);
  await p.context().clock.setFixedTime(noon);
  const now = await p.evaluate(() => Date.now());
  const iso = (m) => new Date(now + m * 60000).toISOString();
  const waiting = { id: "r1", name: "Bedroom", demand: true, heating: false, attrs: { demand_since: iso(-25), heating_since: iso(-90) } };
  const house = {
    houseDemandSince: iso(-25),
    houseDemandAttrs: { heat_source: { entity_id: "switch.boiler", on: false, since: iso(-4), waiting: "min_off", until: iso(3) } },
    extra: [["switch.boiler", "off", { friendly_name: "Boiler" }]],
  };
  await mount(p, {}, { rooms: [waiting], ...house }); await click(p, '[data-key="details-r1"]'); await p.waitForTimeout(100);
  const all = await p.evaluate(() => [...card.shadowRoot.children].map((c) => c.innerText || "").join("\n"));
  ok(/Asks for heat\s*Yes · since \d\d:\d\d \(25 min\)/.test(all), "asks since");
  ok(/Heating\s*No · since \d\d:\d\d \(1 h 30 min\)/.test(all), "stopped since");
  ok(!/Heat source\s*Off/.test(all), "the heat source is not in the room details");
  // The house: the heat demand since when, and its heat source held by its minimum off time.
  const cell = await p.evaluate(() => [...card.shadowRoot.querySelectorAll(".stat")].find((s) => s.innerText.includes("Heat demand"))?.innerText);
  ok(/On\s*since \d\d:\d\d \(25 min\)\s*Boiler: kept off 3 min more \(minimum off time\)/.test(cell), "house cell: " + cell);
  const id = await p.evaluate(() => new Promise((res) => {
    card.addEventListener("hass-more-info", (e) => res(e.detail.entityId), { once: true });
    [...card.shadowRoot.querySelectorAll(".stat .sub.link")][0].click();
  }));
  eq(id, "switch.boiler", "a tap on the source opens it");
  // Running: on since when.
  await mount(p, {}, { rooms: [waiting], ...house, houseDemandAttrs: { heat_source: { entity_id: "switch.boiler", on: true, since: iso(-12), waiting: null, until: null } } });
  const running = await p.evaluate(() => [...card.shadowRoot.querySelectorAll(".stat")].find((s) => s.innerText.includes("Heat demand"))?.innerText);
  ok(/Boiler: On · since \d\d:\d\d \(12 min\)/.test(running), "running: " + running);
  // The flame: grey while it only asks, the colour of heat with a glow while it heats.
  const cls = await p.evaluate(() => [...card.shadowRoot.querySelectorAll(".flame")].map((f) => f.className));
  ok(cls.some((c) => !/\bon\b/.test(c)), "asking: not on " + JSON.stringify(cls));
  await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", demand: true, heating: true }] });
  const hot = await p.evaluate(() => [...card.shadowRoot.querySelectorAll(".flame")].map((f) => f.className));
  ok(hot.some((c) => /\bon\b/.test(c) && c.includes("glow")), "heating: on with a glow " + JSON.stringify(hot));
});

test("a button is busy until its service answers: a double click calls once", async (p) => {
  await mount(p, {}, { rooms: R, serviceDelay: 400 }); await click(p, '[data-key="quick-r1"]'); await p.waitForTimeout(100);
  await click(p, '[data-action="quick-preset"][data-preset="eco"]');
  await p.waitForTimeout(50);
  ok(await p.evaluate(() => card.shadowRoot.querySelector('[data-action="quick-preset"][data-preset="eco"]').getAttribute("aria-busy") === "true"), "busy");
  await click(p, '[data-action="quick-preset"][data-preset="eco"]');
  await p.waitForTimeout(600);
  eq((await services(p)).filter((s) => s.service === "set_override").length, 1, "one call");
  ok(await p.evaluate(() => !card.shadowRoot.querySelector('[aria-busy="true"]')), "not busy after the answer");
  await click(p, '[data-action="quick-preset"][data-preset="eco"]'); await p.waitForTimeout(500);
  eq((await services(p)).filter((s) => s.service === "set_override").length, 2, "a later click calls again");
});

test("HTML in names (room, person, level, profile from the calendar) is shown as text", async (p) => {
  const bad = (id) => `<img id="${id}" src="x" onerror="window.pwned=1">`;
  await mount(p, {}, {
    rooms: [{ id: "r1", name: `Bed${bad("n1")}`, prefix: "bedroom",
      attrs: { preset_names: { home: `Home${bad("n2")}` }, profile: `party${bad("n3")}`,
        alerts: [{ key: "k", code: "battery_low", params: { entity: `sensor.x${bad("n4")}`, level: 10 }, room: "r1" }] } }],
    extra: [["person.andrei", "home", { friendly_name: `Andrei${bad("n5")}` }]],
  });
  for (const key of ["quick-r1", "details-r1", "sched-r1"]) { await click(p, `[data-key="${key}"]`); await p.waitForTimeout(100); }
  await p.waitForTimeout(200);
  const found = await p.evaluate(() => ["n1", "n2", "n3", "n4", "n5"].filter((id) => card.shadowRoot.getElementById(id) || document.getElementById(id)));
  eq(found, [], "no element made from a name");
  ok(await p.evaluate(() => window.pwned === undefined), "no script ran");
  ok(await p.evaluate(() => card.shadowRoot.querySelector("ha-card").innerText.includes('<img id="n1"')), "the room name shown as text");
});

test("the buttons of a room: no name breaks inside a word, at any width of the card", async (p) => {
  const OV = { temperature: 23, until: new Date(Date.now() + 7200e3).toISOString(), origin: "card", preset: null, applied: true };
  for (const width of [340, 420, 470, 492, 520, 560, 640, 900]) {
    await p.setViewportSize({ width: width + 16, height: 900 });
    for (const lang of ["en", "de", "hu", "ro"]) {
      await mount(p, {}, { rooms: [{ id: "r1", name: "Bedroom", override: OV, state: "manual_override" }], lang });
      const broken = await p.evaluate(() => {
        const out = [];
        const buttons = [...card.shadowRoot.querySelectorAll(".sbtn")];
        if (buttons.length !== 7) out.push(`${buttons.length} buttons, not 7`);
        for (const b of buttons) if (b.scrollWidth > b.clientWidth + 1) out.push(`cut: ${b.innerText}`);
        for (const span of card.shadowRoot.querySelectorAll(".sbtn span")) {
          const text = span.firstChild;
          let i = 0;
          for (const word of span.textContent.split(/(\s+)/)) {
            if (word.trim()) {
              const r = document.createRange(); r.setStart(text, i); r.setEnd(text, i + word.length);
              const lines = new Set([...r.getClientRects()].map((x) => Math.round(x.top)));
              if (lines.size > 1) out.push(word);
            }
            i += word.length;
          }
        }
        return out;
      });
      eq(broken, [], `width ${width}, ${lang}`);
    }
  }
});
