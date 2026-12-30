// The live demo of the website (docs/demo.html): the real card and panel on a made-up
// house. Here the card, the panel and the fake Home Assistant come from the repository.

const open = async (p, view = "card") => {
  await p.goto(p.url().replace(/\/tests\/card\/page\.html.*$/, `/docs/demo.html?view=${view}`));
  await p.waitForFunction(() => window.demo && window.demo.shadowRoot && window.demo.shadowRoot.innerHTML.length > 1000, null, { timeout: 15000 });
  await p.waitForTimeout(300);
};

test("site demo: the card shows the five rooms of the made-up house", async (p) => {
  await open(p);
  const names = await p.evaluate(() => [...demo.shadowRoot.querySelectorAll(".room .name")].map((x) => x.innerText));
  eq(names.length, 5, JSON.stringify(names));
  ok(names.includes("Living") && names.includes("Bathroom"), JSON.stringify(names));
});

test("site demo: a tap changes the house (pause on, then the manual change cleared)", async (p) => {
  await open(p);
  const pressed = () => p.evaluate(() => demo.shadowRoot.querySelector('.abtn[data-entity$="_pause"]').getAttribute("aria-checked"));
  eq(await pressed(), "false", "pause off");
  await p.evaluate(() => demo.shadowRoot.querySelector('.abtn[data-entity$="_pause"]').click());
  await p.waitForTimeout(700);
  eq(await pressed(), "true", "pause on");
  const manual = () => p.evaluate(() => demoHass.states["sensor.office_decision"].state);
  eq(await manual(), "manual_override", "office changed by hand");
  const auto = '[data-action="confirm-press"][data-entity$="_clear_overrides"]';
  await p.evaluate((s) => demo.shadowRoot.querySelector(s).click(), auto); await p.waitForTimeout(100);
  await p.evaluate((s) => demo.shadowRoot.querySelector(s).click(), auto); await p.waitForTimeout(700);
  eq(await manual(), "schedule", "back to the schedule");
});

test("site demo: the panel", async (p) => {
  await open(p, "panel");
  eq(await p.evaluate(() => demo.tagName), "SHC-PANEL", "panel");
  const rooms = await p.evaluate(() => demo.shadowRoot.textContent);
  ok(rooms.includes("Kids") && rooms.includes("Office"), "rooms");
}, { viewport: { width: 1400, height: 900 } });

test("site demo: no gear in the panel (there is no settings page to open)", async (p) => {
  await open(p, "panel");
  eq(await p.evaluate(() => demo.shadowRoot.querySelector(".psettings").hidden), true, "hidden");
});
