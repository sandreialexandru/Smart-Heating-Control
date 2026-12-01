"""Split the card modules into groups with about as many mutants each (one job per group).

The card is in modules (custom_components/advanced_climate/www/shc). Each job
mutates a group of modules; the groups are made so that their sizes are about
equal. A module larger than a group is cut into line ranges (``file:10-200``,
as Stryker takes them), so one big module never makes a job longer than the
others. The size of a module is its number of lines, except the CSS
(core/style.js) and the texts (core/i18n.js): strings are not mutated, so they
count for little.

    python tests/mutation/card_parts.py <folder of the modules> <parts>   → JSON for the matrix
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

# Modules that are mostly strings (not mutated): a tenth of their lines.
LIGHT = {"style.js", "i18n.js"}


def weight(path: Path) -> float:
    lines = len([line for line in path.read_text("utf-8").splitlines() if line.strip()])
    return lines / 10 if path.name in LIGHT else lines


def pieces(path: Path, size: float) -> list[tuple[float, str]]:
    """The module, or its line ranges when it is larger than ``size`` (weight, suffix)."""
    total = weight(path)
    count = max(1, math.ceil(total / size)) if size > 0 else 1
    if count == 1:
        return [(total, "")]
    lines = path.read_text("utf-8").splitlines()
    filled = [i + 1 for i, line in enumerate(lines) if line.strip()]
    out = []
    for k in range(count):
        first = filled[len(filled) * k // count]
        last = len(lines) if k == count - 1 else filled[len(filled) * (k + 1) // count] - 1
        out.append((total / count, f":{first}-{last}"))
    return out


def parts(folder: Path, count: int, root: Path) -> list[dict]:
    """``count`` groups of the modules in ``folder`` (paths relative to ``root``), largest first."""
    files = sorted(folder.rglob("*.js"), key=lambda p: (-weight(p), str(p)))
    size = sum(weight(f) for f in files) / max(1, count)
    items = sorted(
        (
            (w, f.relative_to(root).as_posix() + suffix)
            for f in files
            for w, suffix in pieces(f, size)
        ),
        key=lambda item: (-item[0], item[1]),
    )
    groups: list[tuple[float, list[str]]] = [
        (0.0, []) for _ in range(max(1, min(count, len(items))))
    ]
    for w, name in items:
        i = min(range(len(groups)), key=lambda k: groups[k][0])
        total, names = groups[i]
        groups[i] = (total + w, [*names, name])
    base = folder.relative_to(root).as_posix() + "/"
    return [
        {
            "part": i,
            "mutate": ",".join(sorted(names)),
            "label": ", ".join(n.removeprefix(base) for n in sorted(names)),
        }
        for i, (_, names) in enumerate(groups)
    ]


if __name__ == "__main__":
    folder, count = Path(sys.argv[1]).resolve(), int(sys.argv[2])
    print(json.dumps(parts(folder, count, Path.cwd().resolve())))
