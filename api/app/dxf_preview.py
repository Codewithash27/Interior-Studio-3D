"""Make a PNG preview of a DXF drawing, cropped to the drawing area.

Run as a separate process (python -m app.dxf_preview in.dxf out.png) so a
slow or broken drawing cannot block or crash the API.
"""
import statistics
import sys

import ezdxf
from ezdxf import bbox
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from matplotlib.figure import Figure

MAX_PIXELS = 2400  # longest side of the PNG
MARGIN = 0.03  # 3% white space around the drawing


def visible_entities(doc):
    """Model space entities on layers that are switched on and not frozen."""
    hidden = {l.dxf.name.lower() for l in doc.layers if l.is_off() or l.is_frozen()}
    return [e for e in doc.modelspace() if e.dxf.get("layer", "0").lower() not in hidden]


def drawing_area(entities):
    """Box around the drawing, ignoring stray objects far away from the rest."""
    boxes = [b for b in (bbox.extents([e], fast=True) for e in entities) if b.has_data]
    if not boxes:
        raise ValueError("The drawing is empty.")
    cx = sorted(b.center.x for b in boxes)
    cy = sorted(b.center.y for b in boxes)

    def keep_range(values):
        q = statistics.quantiles(values, n=20) if len(values) >= 20 else [values[0], values[-1]]
        lo, hi = q[0], q[-1]
        span = max(hi - lo, 1e-9)
        return lo - span, hi + span

    (x0, x1), (y0, y1) = keep_range(cx), keep_range(cy)
    kept = [b for b in boxes if x0 <= b.center.x <= x1 and y0 <= b.center.y <= y1] or boxes
    minx = min(b.extmin.x for b in kept)
    miny = min(b.extmin.y for b in kept)
    maxx = max(b.extmax.x for b in kept)
    maxy = max(b.extmax.y for b in kept)
    pad = max(maxx - minx, maxy - miny) * MARGIN
    return minx - pad, miny - pad, maxx + pad, maxy + pad


def render(src: str, dest: str) -> None:
    doc = ezdxf.readfile(src)
    minx, miny, maxx, maxy = drawing_area(visible_entities(doc))
    width, height = maxx - minx, maxy - miny
    scale = MAX_PIXELS / max(width, height)
    dpi = 100
    fig = Figure(dpi=dpi)
    ax = fig.add_axes((0, 0, 1, 1))
    config = Configuration(
        background_policy=BackgroundPolicy.WHITE,
        color_policy=ColorPolicy.MONOCHROME_LIGHT_BG,
    )
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=config).draw_layout(doc.modelspace(), finalize=True)
    # the drawing step changes the figure, so set size and crop afterwards;
    # the figure has the same proportions as the crop box, so nothing is stretched
    fig.set_size_inches(max(width * scale, 200) / dpi, max(height * scale, 200) / dpi)
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_axis_off()
    fig.savefig(dest, dpi=dpi, facecolor="white")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python -m app.dxf_preview in.dxf out.png")
    try:
        render(sys.argv[1], sys.argv[2])
    except Exception as exc:  # report a short reason to the API
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
