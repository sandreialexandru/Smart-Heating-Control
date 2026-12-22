// The motion after a drawing: only what changed moves, and nothing with reduced motion
// or while the element is not on the screen.

const EASE = "cubic-bezier(.2,.7,.2,1)";
const CHART_MS = 700;
const BARS_MS = 600;
const LIGHT_MS = 900;

export const MotionMixin = (Base) =>
  class extends Base {
    /** Whether things may move now. */
    _mayMove() {
      if (this.hasAttribute("offscreen")) return false;
      try {
        return !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      } catch (_err) {
        return true;
      }
    }

    /**
     * After a drawing: a dial and the light of a room go from where they were to where they are now;
     * a chart shown for the first time draws itself from the left.
     */
    _afterDraw() {
      const root = this.shadowRoot;
      this._drawPictures();
      if (!root || typeof Element === "undefined" || !Element.prototype.animate) return;
      const move = this._mayMove();
      this._gaugeWas ||= {};
      for (const g of root.querySelectorAll(".gauge[data-g]")) {
        if (g.__drawn) continue;
        g.__drawn = true;
        const key = g.dataset.g;
        const was = this._gaugeWas[key];
        const now = { len: Number(g.dataset.len), deg: Number(g.dataset.deg), cur: g.dataset.cur === "" ? null : Number(g.dataset.cur) };
        this._gaugeWas[key] = now;
        if (!move || !was || (was.len === now.len && was.cur === now.cur)) continue;
        this._moveGauge(g, was, now);
      }
      this._lightWas ||= {};
      const lights = new Set();
      for (const l of root.querySelectorAll(".light[data-light]")) {
        lights.add(l.dataset.light);
        if (l.__drawn) continue;
        l.__drawn = true;
        const layers = [...l.children];
        const was = this._lightWas[l.dataset.light];
        const now = [...layers.map((x) => x.style.opacity), l.style.getPropertyValue("--white")];
        this._lightWas[l.dataset.light] = now;
        if (!move || !was) continue;
        const opts = { duration: LIGHT_MS, easing: EASE };
        layers.forEach((x, i) => {
          if (was[i] !== now[i]) x.animate([{ opacity: was[i] }, { opacity: now[i] }], opts);
        });
        // The white is the ::before of the light.
        const k = layers.length;
        if (was[k] !== now[k]) l.animate([{ opacity: was[k] }, { opacity: now[k] }], { ...opts, pseudoElement: "::before" });
      }
      // A light gone (no temperature, the room folded): it does not start from its old strength when it is back.
      for (const room of Object.keys(this._lightWas)) if (!lights.has(room)) delete this._lightWas[room];
      // The colour of the light on the picture of a room, while it stays on the same side (cold or warm).
      this._tintWas ||= {};
      const tints = new Set();
      for (const box of root.querySelectorAll(".rpic[data-rpic]")) {
        const room = box.dataset.rpic;
        tints.add(room);
        if (box.__moved) continue;
        box.__moved = true;
        const layers = [...box.querySelectorAll("i")];
        const was = this._tintWas[room];
        const now = [box.classList.contains("cold"), ...layers.map((x) => x.style.opacity)];
        this._tintWas[room] = now;
        if (!move || !was || was[0] !== now[0]) continue;
        layers.forEach((x, i) => {
          if (was[i + 1] !== now[i + 1]) x.animate([{ opacity: was[i + 1] }, { opacity: now[i + 1] }], { duration: LIGHT_MS, easing: EASE });
        });
      }
      for (const room of Object.keys(this._tintWas)) if (!tints.has(room)) delete this._tintWas[room];
      this._chartSeen ||= {};
      const charts = new Set();
      for (const ch of root.querySelectorAll(".hchart[data-chart]")) {
        const room = ch.dataset.chart;
        charts.add(room);
        const svg = ch.querySelector("svg");
        if (!svg || svg.__drawn) continue;
        svg.__drawn = true;
        // Drawn again while it draws itself (its history came): it goes on from where it was.
        const since = this._chartSeen[room] === undefined ? 0 : performance.now() - this._chartSeen[room];
        if (this._chartSeen[room] === undefined) this._chartSeen[room] = performance.now();
        if (move && since < CHART_MS) {
          const an = svg.animate([{ clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0 0 0)" }], { duration: CHART_MS, easing: EASE });
          an.currentTime = since;
        }
      }
      // A chart closed: drawn again from the left the next time it opens.
      for (const room of Object.keys(this._chartSeen)) if (!charts.has(room)) delete this._chartSeen[room];
    }

    /** A dial from the values it had to the ones it has: the arc, the ring and the number. */
    _moveGauge(g, was, now) {
      const opts = { duration: 650, easing: EASE };
      const value = g.querySelector(".gvalue");
      if (value && Number.isFinite(was.len) && Number.isFinite(now.len)) {
        const gap = value.getAttribute("stroke-dasharray").split(" ")[1];
        value.animate([{ strokeDasharray: `${was.len} ${gap}` }, { strokeDasharray: `${now.len} ${gap}` }], opts);
      }
      const ring = g.querySelector(".gnow");
      if (ring && Number.isFinite(was.deg) && Number.isFinite(now.deg)) {
        ring.animate([{ transform: `rotate(${was.deg}deg)` }, { transform: `rotate(${now.deg}deg)` }], opts);
      }
      const num = g.querySelector(".gnum");
      if (!num || was.cur === null || now.cur === null || was.cur === now.cur) return;
      // The number counts to its value; then the text drawn, exactly.
      const text = num.textContent;
      const start = performance.now();
      const step = (t) => {
        if (!num.isConnected) return;
        const k = Math.min(1, (t - start) / opts.duration);
        const e = 1 - (1 - k) ** 3;
        if (k >= 1) {
          num.textContent = text;
          return;
        }
        num.textContent = this._temp(Math.round((was.cur + (now.cur - was.cur) * e) * 10) / 10);
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    }

    /** A short fade of an element shown anew (the chosen room in the panel). */
    _fadeIn(el) {
      if (el && this._mayMove() && el.animate) el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200, easing: "ease-out" });
    }

    /** Bars that grow from their foot (the statistics, once per period shown), ``since`` ms on. */
    _growBars(els, since = 0) {
      const move = this._mayMove() && since < BARS_MS;
      for (const el of els) {
        el.__grown = true;
        if (!move || !el.animate) continue;
        el.style.transformOrigin = "50% 100%";
        const an = el.animate([{ transform: "scaleY(0)" }, { transform: "scaleY(1)" }], { duration: BARS_MS, easing: EASE });
        an.currentTime = since;
      }
    }
  };
