// The light of an open room: from its top right corner, cold, white or warm after its temperature.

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
     * The light behind an open room (unless turned off in the options of the house, Display): white halfway (the
     * ``::before`` of the light), going to blue or to orange towards the ends.
     */
    _lightHtml(a) {
      const off = this._state(a.house_entities?.presence)?.attributes?.display?.room_light === false;
      const w = off ? null : this._warmth(a);
      if (w === null) return "";
      const k = (x) => Math.max(0, x).toFixed(3);
      return `<div class="light" data-light="${esc(a.room_id)}" style="--white:${k(1 - Math.abs(w))}" aria-hidden="true"><i class="cold" style="opacity:${k(
        -w
      )}"></i><i class="warm" style="opacity:${k(w)}"></i></div>`;
    }
  };
