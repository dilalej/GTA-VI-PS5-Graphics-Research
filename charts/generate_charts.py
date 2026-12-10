#!/usr/bin/env python3
"""Regenerates the two SVG charts embedded in the README from telemetry."""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(__file__).resolve().parent
TEL = ROOT / "telemetry"

INK = "#1f2733"
GREY = "#6b7480"
MUTED = "#e3e7ec"
TEAL = "#0b6f6a"
AMBER = "#b8621a"
NAVY = "#132030"


def svg(width, height, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" font-family="Helvetica, Arial, sans-serif">\n'
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>\n' + body + "</svg>\n"
    )


def bar_chart(values, title, subtitle, maxv, unit, target=None):
    W, H = 760, 292
    left, right, top, bottom = 190, 40, 92, 44
    plot_w = W - left - right
    row = 26
    b = []
    b.append(f'<text x="34" y="42" font-size="19" font-weight="bold" fill="{INK}">{title}</text>')
    b.append(f'<text x="34" y="66" font-size="12" fill="{GREY}">{subtitle}</text>')
    # target line
    if target is not None:
        tx = left + plot_w * target / maxv
        b.append(f'<line x1="{tx:.1f}" y1="{top-8}" x2="{tx:.1f}" y2="{top+row*len(values)+4}" '
                 f'stroke="{AMBER}" stroke-width="1" stroke-dasharray="4 3"/>')
        b.append(f'<text x="{tx+4:.1f}" y="{top-12}" font-size="10" fill="{AMBER}">{target} {unit}</text>')
    for i, (label, val, col) in enumerate(values):
        y = top + i * row
        b.append(f'<text x="{left-12}" y="{y+13}" font-size="12" fill="{INK}" text-anchor="end">{label}</text>')
        b.append(f'<rect x="{left}" y="{y}" width="{plot_w}" height="14" fill="{MUTED}"/>')
        w = max(0.0, val / maxv) * plot_w
        b.append(f'<rect x="{left}" y="{y}" width="{w:.1f}" height="14" fill="{col}"/>')
        b.append(f'<text x="{left+plot_w+6}" y="{y+12}" font-size="12" fill="{INK}">{val:g}</text>')
    return svg(W, H, "\n".join(b))


def main():
    rows = []
    for line in (TEL / "summary.csv").read_text().strip().split("\n")[1:]:
        p = line.split(",")
        rows.append({"mode": p[0], "median": int(p[1]),
                     "mod": float(p[4]), "mod_n": int(p[5]),
                     "fast": float(p[6]), "fast_n": int(p[7])})

    # Chart 1: sampled FPS, HUD medians, with the cap marked.
    names = ["TAA 1440p", "SOLIZ 1440p", "FSR4 1440p", "SOLIZ 4K", "FSR4 4K", "TAA 4K"]
    by = {r["mode"]: r for r in rows}
    vals = []
    for n in names:
        r = by[n]
        col = GREY if n.startswith("TAA") else TEAL
        vals.append((n, r["median"], col))
    (OUT / "fps-sampled.svg").write_text(bar_chart(
        vals,
        "Sampled REAL FPS, six clips",
        "Median of seven HUD reads per clip. The 40 line is a locked ceiling at 39.96, not headroom.",
        45, "FPS", target=40))

    # Chart 2: temporal residual, matched cadence vs 4K.
    def resid(n):
        r = by[n]
        return (r["mod"], r["fast"])
    order = ["TAA 1440p", "SOLIZ 1440p", "FSR4 1440p", "TAA 4K", "SOLIZ 4K", "FSR4 4K"]
    maxv = 0.72
    W, H = 760, 350
    left, right, top = 190, 60, 92
    row = 30
    b = [f'<text x="34" y="42" font-size="19" font-weight="bold" fill="{INK}">Temporal residual by mode</text>',
         f'<text x="34" y="66" font-size="12" fill="{GREY}">Lower is more stable. 1440p clips run at matched cadence; the 4K clips do not.</text>']
    for i, n in enumerate(order):
        mod, fast = resid(n)
        y = top + i * row
        b.append(f'<text x="{left-12}" y="{y+14}" font-size="12" fill="{INK}" text-anchor="end">{n}</text>')
        for j, (v, lab, col) in enumerate([(mod, "moderate", TEAL), (fast, "fast", AMBER)]):
            yy = y + j * 12
            b.append(f'<rect x="{left}" y="{yy}" width="{W-left-right}" height="9" fill="{MUTED}"/>')
            b.append(f'<rect x="{left}" y="{yy}" width="{(v/maxv)*(W-left-right):.1f}" height="9" fill="{col}"/>')
            b.append(f'<text x="{left+(v/maxv)*(W-left-right)+5:.1f}" y="{yy+8}" font-size="10" fill="{GREY}">{v:.3f}</text>')
    b.append(f'<text x="{left}" y="{top+row*6+4}" font-size="11" fill="{TEAL}">moderate: 12-25 px per four frames</text>')
    b.append(f'<text x="{left+250}" y="{top+row*6+4}" font-size="11" fill="{AMBER}">fast: 25-60 px per four frames</text>')
    b.append(f'<text x="{left}" y="{top+row*6+26}" font-size="11" fill="{GREY}">'
             f'At matched cadence (1440p): SOLIZ +8.4% vs TAA, full FSR4 -6.0%.</text>')
    b.append(f'<text x="{left}" y="{top+row*6+44}" font-size="11" fill="{GREY}">'
             f'The 4K rows also carry 33 and 29 FPS against 40, so they mix stability with cadence.</text>')
    (OUT / "residual-cadence.svg").write_text(svg(W, H, "\n".join(b)))
    print("charts written")


if __name__ == "__main__":
    main()
