"""Small 2D helpers for reading drawings (points are (x, y) tuples in mm)."""
import math


def bbox(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def area(points) -> float:
    """Signed area (positive = counter-clockwise)."""
    s = 0.0
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        s += x1 * y2 - x2 * y1
    return s / 2


def ccw(points):
    return points if area(points) >= 0 else list(reversed(points))


def inside(pt, points) -> bool:
    """Point in polygon (ray casting)."""
    x, y = pt
    hit = False
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def in_box(pt, box, pad=0.0) -> bool:
    x0, y0, x1, y1 = box
    return x0 - pad <= pt[0] <= x1 + pad and y0 - pad <= pt[1] <= y1 + pad


def box_center(box):
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def project(pt, a, b):
    """Distance from pt to segment a-b, and the position along it (mm from a)."""
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    length = math.hypot(dx, dy) or 1e-9
    t = ((pt[0] - ax) * dx + (pt[1] - ay) * dy) / length
    t_clamped = max(0.0, min(length, t))
    px, py = ax + dx * t_clamped / length, ay + dy * t_clamped / length
    return math.hypot(pt[0] - px, pt[1] - py), t, length


def nearest_edge(pt, outline):
    """Index of the outline edge closest to pt, the distance, and the position along it."""
    best = None
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        dist, t, length = project(pt, a, b)
        if best is None or dist < best[1]:
            best = (i, dist, t, length)
    return best


def parallel(a, b, c, d, tol_deg=5) -> bool:
    """Are segments a-b and c-d parallel?"""
    ang1 = math.atan2(b[1] - a[1], b[0] - a[0])
    ang2 = math.atan2(d[1] - c[1], d[0] - c[0])
    diff = abs((ang1 - ang2 + math.pi / 2) % math.pi - math.pi / 2)
    return diff < math.radians(tol_deg)
