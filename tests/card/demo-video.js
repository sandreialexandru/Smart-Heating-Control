// The video of the card in use (docs/images/card-demo.mp4 and card-demo.gif), on
// the made-up house of pictures.js: the rooms, + / − on the living room, a level
// for a while, back to automatic, the details and the chart.
//
//   SHC_ICONS=<folder of the Material Design Icons> node demo-video.js
//
// Needs ffmpeg. Frames are taken as the card plays (in real time), then laid end
// to end with the time each one stayed on the screen.
const { chromium } = require("playwright");
const { execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { start, REPO } = require("./server");
const { NOW, HOUSE, STATE_NAMES, DARK, ELEMENTS, ICONS, dress } = require("./pictures");

const OUT = path.join(REPO, "docs", "images");
const W = 440;
const H = 760;

(async () => {
  const srv = await start();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 2, colorScheme: "dark",
    timezoneId: "Europe/Bucharest", locale: "en-GB" });
  await ctx.clock.setFixedTime(new Date(NOW));
  await ctx.addInitScript(ELEMENTS, ICONS);
  const p = await ctx.newPage();
  await p.goto(srv.url + "/tests/card/page.html");
  await p.evaluate(([vars, house, dressSrc, names]) => {
    document.body.style.fontFamily = "Inter, Roboto, sans-serif";
    for (const [k, v] of Object.entries(vars)) document.body.style.setProperty(k, v);
    document.body.style.background = vars["--primary-background-color"];
    // Where a finger touches: a soft circle.
    const dot = document.createElement("div");
    dot.id = "touch";
    dot.style.cssText = "position:fixed;z-index:99;width:34px;height:34px;margin:-17px 0 0 -17px;border-radius:50%;background:rgba(255,255,255,.35);border:2px solid rgba(255,255,255,.6);pointer-events:none;opacity:0;transition:opacity .25s, transform .25s;transform:scale(.6)";
    document.body.appendChild(dot);
    const dressFn = new Function(`return (${dressSrc})`)();
    window.__house = JSON.parse(JSON.stringify(house));
    const find = (id) => __house.rooms.find((r) => r.id === id);
    // What the card asks for changes the house, as Home Assistant would (a moment later).
    const answer = (service, data = {}) => {
      if (service === "set_override" && find(data.room)) {
        const r = find(data.room);
        const levels = r.attrs?.levels || {};
        r.override = { origin: "card", until: new Date(Date.now() + 2 * 3600e3).toISOString(), preset: data.preset ?? null, temperature: data.temperature ?? null, applied: true };
        r.state = "manual_override"; r.reasonKey = "override"; r.reasonParams = {};
        if (data.preset) { r.preset = data.preset; r.target = levels[data.preset] ?? r.target; }
        if (data.temperature) r.target = data.temperature;
      } else if (service === "clear_override" && find(data.room)) {
        const r = find(data.room);
        r.override = null; r.state = "schedule"; r.reasonKey = "schedule"; r.preset = "home"; r.reasonParams = { preset: "home" };
        r.target = r.attrs?.levels?.home ?? 21;
      }
    };
    window.__hass = () => {
      const hass = dressFn(makeHass({ ...__house, dark: true, tick: Date.now() % 100000 }), names);
      hass.callService = async (domain, service, data) => { answer(service, data); setTimeout(() => { card.hass = __hass(); }, 400); };
      return hass;
    };
    const host = document.getElementById("host");
    host.innerHTML = ""; host.style.margin = "12px";
    window.card = document.createElement("smart-heating-control-card");
    card.setConfig({ collapsed: true }); host.appendChild(card); card.hass = __hass();
  }, [DARK, HOUSE, dress.toString(), STATE_NAMES]);
  await p.waitForTimeout(800);

  // The frames, as fast as they can be taken, each with its time.
  const frames = [];
  let recording = true;
  const shoot = (async () => {
    while (recording) frames.push([Date.now(), await p.screenshot({ caret: "hide" })]);
  })();

  const wait = (ms) => p.waitForTimeout(ms);
  // A tap on an element of the card: the circle shows, then the click.
  const tap = async (sel, { scroll = true } = {}) => {
    const box = await p.evaluate(([s, scroll]) => {
      const el = card.shadowRoot.querySelector(s);
      if (!el) throw new Error("no " + s);
      if (scroll) el.scrollIntoView({ block: "center", behavior: "smooth" });
      return true;
    }, [sel, scroll]);
    if (scroll) await wait(700);
    const r = await p.evaluate((s) => { const b = card.shadowRoot.querySelector(s).getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; }, sel);
    await p.evaluate(([x, y]) => { const d = document.getElementById("touch"); d.style.left = x + "px"; d.style.top = y + "px"; d.style.opacity = 1; d.style.transform = "scale(1)"; }, r);
    await wait(250);
    await p.mouse.click(r[0], r[1]);
    await wait(150);
    await p.evaluate(() => { const d = document.getElementById("touch"); d.style.opacity = 0; d.style.transform = "scale(.6)"; });
    return box;
  };
  const scrollTo = async (y) => { await p.evaluate((y) => window.scrollTo({ top: y, behavior: "smooth" }), y); await wait(900); };

  await wait(1200);
  await tap('[data-action="fold"][data-key="room-living"]');
  await wait(1500);
  // + three times: the target moves at once and pulses, then it is sent.
  await tap('[data-action="nudge"][data-dir="up"][data-room="living"]');
  await wait(350);
  await tap('[data-action="nudge"][data-dir="up"][data-room="living"]', { scroll: false });
  await wait(350);
  await tap('[data-action="nudge"][data-dir="up"][data-room="living"]', { scroll: false });
  await wait(2900);
  // A level for a while, then back to automatic.
  await tap('[data-key="quick-living"]');
  await wait(1000);
  await tap('[data-action="quick-preset"][data-room="living"][data-preset="comfort"]');
  await wait(1600);
  await tap('[data-action="clear"][data-room="living"]');
  await wait(1800);
  // The details: what the room learned.
  await tap('[data-key="details-living"]');
  await wait(800);
  const y0 = await p.evaluate(() => window.scrollY);
  await scrollTo(y0 + 420);
  await wait(700);
  await scrollTo(y0 + 820);
  await wait(800);
  await tap('[data-key="details-living"]');
  await wait(800);
  // The chart, read with a finger.
  await tap('[data-key="chart-living"]');
  await wait(1500);
  const chart = await p.evaluate(() => { const b = card.shadowRoot.querySelector("dialog.chartpop .hchart").getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; });
  for (let i = 0; i <= 24; i++) {
    await p.mouse.move(chart[0] + chart[2] * (0.15 + 0.7 * (i / 24)), chart[1] + chart[3] * 0.4);
    await wait(60);
  }
  await wait(900);
  await p.keyboard.press("Escape");
  await wait(800);
  await scrollTo(0);
  await wait(1000);

  recording = false;
  await shoot;
  await browser.close();
  srv.close?.();

  // The frames end to end, each for as long as it stayed.
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "shc-video-"));
  const list = [];
  frames.forEach(([t, png], i) => {
    const f = path.join(dir, `f${String(i).padStart(5, "0")}.png`);
    fs.writeFileSync(f, png);
    const next = frames[i + 1]?.[0] ?? t + 100;
    list.push(`file '${f}'`, `duration ${((next - t) / 1000).toFixed(3)}`);
  });
  list.push(`file '${path.join(dir, `f${String(frames.length - 1).padStart(5, "0")}.png`)}'`);
  fs.writeFileSync(path.join(dir, "list.txt"), list.join("\n"));
  const total = (frames.at(-1)[0] - frames[0][0]) / 1000;
  console.log(`${frames.length} frames, ${total.toFixed(1)} s`);
  const mp4 = path.join(OUT, "card-demo.mp4");
  execFileSync("ffmpeg", ["-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", path.join(dir, "list.txt"),
    "-vf", "fps=30,scale=880:1520:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-movflags", "+faststart", mp4]);
  execFileSync("ffmpeg", ["-y", "-v", "error", "-i", mp4, "-vf",
    "fps=10,scale=440:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
    path.join(OUT, "card-demo.gif")]);
  console.log("wrote card-demo.mp4, card-demo.gif");
  process.exit(0);
})();
