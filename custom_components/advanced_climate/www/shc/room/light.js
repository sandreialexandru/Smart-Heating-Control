// The light of an open room: from its top right corner, cold, white or warm after its temperature,
// and under it the picture chosen for the room, coloured by the light.

import { esc, num } from "../core/format.js";

export const LightMixin = (Base) =>
  class extends Base {
    /**
     * How warm a room is for its own levels: -1 at the coldest one it uses or below, 1 at
     * the warmest one or above, 0 halfway between them. Away is left out: it is for an empty
     * house, not for comfort. Null without a temperature, or without two different levels.
     */
    _warmth(a) {
      const t = num(a.current_temperature);
      const used = Array.isArray(a.used_levels) ? a.used_levels : Object.keys(a.levels || {});
      const levels = used
        .filter((p) => p !== "away")
        .map((p) => num(a.levels?.[p]))
        .filter((x) => x !== null);
      const lo = Math.min(...levels);
      const hi = Math.max(...levels);
      if (t === null || !(hi > lo)) return null;
      return Math.min(1, Math.max(-1, (2 * (t - lo)) / (hi - lo) - 1));
    }

    /**
     * The picture chosen for an open room (one of those in ../pictures, or an image of the media of
     * Home Assistant, by its media-source id), in the colour of the light: as it is
     * halfway (0) or without a light. The image itself is put in by _drawPictures.
     */
    _pictureHtml(a, w) {
      const media = String(a.picture || "").startsWith("media-source://");
      if (!media && !/^[a-z]+$/.test(a.picture || "")) return "";
      const src = media ? a.picture : new URL(`../pictures/${a.picture}.jpg`, import.meta.url).href;
      const k = (x) => (Math.abs(w || 0) * x).toFixed(3);
      return `<div class="rpic ${w < 0 ? "cold" : "warm"}" data-rpic="${esc(a.room_id)}" data-src="${esc(src)}" aria-hidden="true"><i class="tint" style="opacity:${k(
        0.35
      )}"></i><i class="glow" style="opacity:${k(0.25)}"></i></div>`;
    }

    /**
     * The images of the pictures drawn: one element for each room, moved into every new drawing, so
     * a room drawn again does not flicker. Shown once loaded; one that does not load leaves only the light.
     */
    _drawPictures() {
      this._pictures ||= {};
      for (const box of this.shadowRoot?.querySelectorAll(".rpic[data-rpic]") || []) {
        const { rpic: room, src } = box.dataset;
        let p = this._pictures[room];
        // Already in this drawing (one that failed is forgotten by _retryFailed, then asked again).
        if (p && box.__drawn === p) continue;
        if (p?.src !== src) {
          const img = document.createElement("img");
          img.alt = "";
          img.decoding = "async"; // a big image does not hold up the card
          p = this._pictures[room] = { src, img, loaded: false };
          const mine = p;
          img.addEventListener("load", () => {
            mine.loaded = true;
            const at = img.parentElement;
            at?.classList.add("on");
            if (at?.animate && this._mayMove()) at.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 400, easing: "ease-out" });
          });
          img.addEventListener("error", () => (mine.failed = true));
          this._pictureUrl(src).then(
            (url) => (img.src = url),
            () => (mine.failed = true)
          );
        }
        box.__drawn = p;
        box.querySelector("img")?.remove();
        box.prepend(p.img);
        if (p.loaded) box.classList.add("on");
      }
    }

    /** Address of a picture: one of the media is asked from Home Assistant, which signs it for a while. */
    async _pictureUrl(src) {
      if (!src.startsWith("media-source://")) return src;
      const { url } = await this._hass.callWS({ type: "media_source/resolve_media", media_content_id: src });
      return this._hass.hassUrl ? this._hass.hassUrl(url) : url;
    }

    /**
     * The light behind an open room, over its picture (when turned on in the options of the
     * house, Display): white halfway (the ``::before`` of the light), going to blue or to orange towards the ends.
     */
    _lightHtml(a) {
      const display = this._state(a.house_entities?.presence)?.attributes?.display;
      const w = display?.room_light === true ? this._warmth(a) : null;
      const picture = this._pictureHtml(a, w);
      if (w === null) return picture;
      const k = (x) => Math.max(0, x).toFixed(3);
      return `${picture}<div class="light" data-light="${esc(a.room_id)}" style="--white:${k(1 - Math.abs(w))}" aria-hidden="true"><i class="cold" style="opacity:${k(
        -w
      )}"></i><i class="warm" style="opacity:${k(w)}"></i></div>`;
    }
  };
