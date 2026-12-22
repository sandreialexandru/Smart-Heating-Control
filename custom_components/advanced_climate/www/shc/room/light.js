// The light of an open room: from its top right corner, cold or warm after its temperature.

import { esc, num } from "../core/format.js";

export const LightMixin = (Base) =>
  class extends Base {
    /**
     * How warm a room is for its own levels: -1 at the coldest one or below, 1 at the
     * warmest one or above, 0 halfway between them. Null without a temperature, or
     * without two different levels.
     */
    _warmth(a) {
      const t = num(a.current_temperature);
      const levels = Object.values(a.levels || {}).map(num).filter((x) => x !== null);
      const lo = Math.min(...levels);
      const hi = Math.max(...levels);
      if (t === null || !(hi > lo)) return null;
      return Math.min(1, Math.max(-1, (2 * (t - lo)) / (hi - lo) - 1));
    }

    /** The light behind an open room (option ``show_room_light``): the closer to an end, the stronger. */
    _lightHtml(a) {
      const w = this._config?.show_room_light === true ? this._warmth(a) : null;
      if (w === null) return "";
      const layer = (cls, k) => `<i class="${cls}" style="opacity:${Math.max(0, k).toFixed(3)}"></i>`;
      return `<div class="light" data-light="${esc(a.room_id)}" aria-hidden="true">${layer("cold", -w)}${layer("warm", w)}</div>`;
    }
  };
