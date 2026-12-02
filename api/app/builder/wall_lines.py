"""Find a room when walls are loose lines (no closed outline).

Start from the room's name in the drawing and fill outwards on a grid until the wall lines stop
the fill. Door gaps are closed first by thickening the walls. The result is a rectangle; if the
drawing writes the size (e.g. "4.23 X 3.03"), the fill is checked against it.
"""
import re
from collections import deque

import numpy as np

CELL = 25  # grid cell size, mm
ROOM_WORDS = ("BEDROOM", "BED ROOM", "KITCHEN", "HALL", "LIVING", "DINING", "DRAWING ROOM", "LOUNGE",
              "STUDY", "GUEST", "KIDS", "OFFICE", "ROOM", "TOILET", "BATH", "BALCONY", "PANTRY", "LOBBY", "FOYER")
SIZE = re.compile(r"(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:\.\d+)?)")


def room_names(texts):
    """Texts that look like room names, with the size written next to them (mm) if any."""
    from .furniture_types import is_furniture_name

    out = []
    for t in texts:
        up = t["text"].upper()
        is_title = any(w in up for w in ("PLAN", "ELEVATION", "LAYOUT", "SECTION", "DETAIL", "VIEW"))
        if any(w in up for w in ROOM_WORDS) and not SIZE.search(up) and not is_furniture_name(up) and not is_title:
            size = None
            for s in texts:  # a size text just below or next to the name
                m = SIZE.search(s["text"])
                if m and abs(s["pt"][0] - t["pt"][0]) < 1500 and abs(s["pt"][1] - t["pt"][1]) < 800:
                    a, b = float(m.group(1)), float(m.group(2))
                    factor = 1000 if a < 50 else 1  # metres or mm
                    size = (a * factor, b * factor)
                    break
            out.append({**t, "size": size})
    return out


def _draw_line(grid, p, q, x0, y0):
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) / (CELL / 2)) + 2
    xs = ((np.linspace(p[0], q[0], n) - x0) / CELL).astype(int)
    ys = ((np.linspace(p[1], q[1], n) - y0) / CELL).astype(int)
    ok = (xs >= 0) & (ys >= 0) & (xs < grid.shape[1]) & (ys < grid.shape[0])
    grid[ys[ok], xs[ok]] = True


def _grow(mask, r):
    """Thicken True cells by r cells in every direction."""
    out = mask.copy()
    for _ in range(r):
        g = out.copy()
        g[1:, :] |= out[:-1, :]
        g[:-1, :] |= out[1:, :]
        g[:, 1:] |= out[:, :-1]
        g[:, :-1] |= out[:, 1:]
        out = g
    return out


def _free_start(blocked, start, reach=40):
    """The start cell, or the nearest free cell around it (the name may sit close to a wall)."""
    h, w = blocked.shape
    sy, sx = start
    for d in range(reach):
        for y in range(sy - d, sy + d + 1):
            for x in (sx - d, sx + d) if abs(y - sy) != d else range(sx - d, sx + d + 1):
                if 0 <= y < h and 0 <= x < w and not blocked[y, x]:
                    return y, x
    return None


def _fill(blocked, start):
    h, w = blocked.shape
    start = _free_start(blocked, start)
    if start is None:
        return None
    sy, sx = start
    seen = np.zeros_like(blocked)
    seen[sy, sx] = True
    queue = deque([start])
    while queue:
        y, x = queue.popleft()
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and not blocked[ny, nx]:
                if ny in (0, h - 1) or nx in (0, w - 1):
                    return None  # leaked out of the drawing: not a closed room
                seen[ny, nx] = True
                queue.append((ny, nx))
    return seen


def find_room(lines, name):
    """lines: [((x, y), (x, y))] wall lines in mm; name: a room_names() entry. Returns (x0, y0, x1, y1) or None."""
    if not lines:
        return None
    xs = [c for p, q in lines for c in (p[0], q[0])]
    ys = [c for p, q in lines for c in (p[1], q[1])]
    x0, y0 = min(xs) - 500, min(ys) - 500
    w, h = int((max(xs) + 500 - x0) / CELL) + 1, int((max(ys) + 500 - y0) / CELL) + 1
    if w * h > 4_000_000:
        return None  # drawing area too big to search
    walls = np.zeros((h, w), dtype=bool)
    for p, q in lines:
        _draw_line(walls, p, q, x0, y0)
    start = (int((name["pt"][1] - y0) / CELL), int((name["pt"][0] - x0) / CELL))

    best = None
    for gap_mm in (300, 450, 600):  # bridges openings up to about twice this
        r = gap_mm // CELL
        region = _fill(_grow(walls, r), start)
        if region is None:
            continue
        rows, cols = np.nonzero(region)
        # the fill stops r cells short of the walls: add that back
        box = (x0 + (cols.min() - r) * CELL, y0 + (rows.min() - r) * CELL,
               x0 + (cols.max() + 1 + r) * CELL, y0 + (rows.max() + 1 + r) * CELL)
        bw, bh = box[2] - box[0], box[3] - box[1]
        if name["size"]:
            sw, sh = sorted(name["size"])
            fit = abs(min(bw, bh) - sw) / sw + abs(max(bw, bh) - sh) / sh
            if best is None or fit < best[0]:
                best = (fit, box)
        else:
            return box
    if best and best[0] < 0.3:
        return snap_to_walls(best[1], lines)
    return None


def snap_to_walls(box, lines, reach=800, cover=0.5):
    """Move each side of the found box onto the inside face of its wall.
    A wall here = straight wall lines on one line (a door splits a wall into pieces) that together
    cover at least half of that side. Of the walls near a side, the one nearest the room centre is used."""
    x0, y0, x1, y1 = box
    groups = {}  # ("h", y) or ("v", x) -> list of (start, end) pieces
    for (ax, ay), (bx, by) in lines:
        if abs(ay - by) < 1:
            groups.setdefault(("h", round(ay)), []).append(sorted((ax, bx)))
        elif abs(ax - bx) < 1:
            groups.setdefault(("v", round(ax)), []).append(sorted((ay, by)))

    def covered(pieces, lo, hi):
        return sum(max(0, min(e, hi) - max(s, lo)) for s, e in pieces) / max(hi - lo, 1)

    def pick(kind, side, lo, hi, inward):
        found = [k[1] for k, pieces in groups.items()
                 if k[0] == kind and abs(k[1] - side) <= reach and covered(pieces, lo, hi) >= cover]
        return (max(found) if inward > 0 else min(found)) if found else side

    nx0 = pick("v", x0, y0, y1, +1)
    nx1 = pick("v", x1, y0, y1, -1)
    ny0 = pick("h", y0, x0, x1, +1)
    ny1 = pick("h", y1, x0, x1, -1)
    if nx1 - nx0 < 500 or ny1 - ny0 < 500:
        return box
    return (nx0, ny0, nx1, ny1)
