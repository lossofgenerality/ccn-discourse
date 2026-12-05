"""Charts for the Mochi and Onigiri paper, as plain SVG, from runs.json.

Colours (checked with the dataviz validator against the page surface #FFFCF5):
Mochi #B8392B, Onigiri #2676B8. Every mark carries a <title> for its hover tooltip,
and every chart has a table beside it in the pages.

Usage: python3 charts.py <runs.json> <out_dir>
Last updated: 2026-12-05 · © Computational Classnotes · CC BY-NC-SA 4.0
"""
import json
import math
import sys
from pathlib import Path

MOCHI, ONIGIRI = "#B8392B", "#2676B8"
INK, MUTED, GRID, SURF = "#17202B", "#5A6270", "#E4DED2", "#FFFCF5"
SANS = "'IBM Plex Sans',Inter,system-ui,sans-serif"
CREATURES = [("mochi", "Mochi", MOCHI), ("onigiri", "Onigiri", ONIGIRI)]


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0, c - h), min(1, c + h)


def svg(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{title}" font-family="{SANS}"><title>{title}</title>'
            f'<rect width="100%" height="100%" fill="{SURF}"/>{body}</svg>\n')


def text(x, y, t, size=13, color=INK, anchor="start", weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{t}</text>'


def legend(x, y):
    out = ""
    for i, (_, name, col) in enumerate(CREATURES):
        xx = x + i * 110
        out += f'<rect x="{xx}" y="{y - 10}" width="14" height="14" rx="3" fill="{col}"/>' + text(xx + 20, y + 2, name)
    return out


def heldout_chart(run):
    """Horizontal grouped bars: loss per reply token, four set-ups, both creatures."""
    arms = ["Plain model, no card", "Card + memory, no voice", "Card + memory + own voice",
            "Card + memory + other creature’s voice"]
    W, H, left, right, top = 760, 330, 270, 60, 58
    maxv = 10
    sx = lambda v: left + (W - left - right) * v / maxv
    b = text(20, 24, f"Held-out fit, run {run['id']}: loss per reply token (lower is better)", 15, weight=600)
    b += legend(W - 250, 24)
    for v in range(0, 11, 2):
        b += f'<line x1="{sx(v)}" y1="{top - 6}" x2="{sx(v)}" y2="{H - 34}" stroke="{GRID}" stroke-width="1"/>'
        b += text(sx(v), H - 16, v, 12, MUTED, "middle")
    bh, gap, group = 18, 2, 62
    for i, arm in enumerate(arms):
        y0 = top + i * group
        b += text(left - 12, y0 + bh + 6, arm, 13, INK, "end")
        for j, (key, name, col) in enumerate(CREATURES):
            v = run["heldout_loss"][key][i]
            y = y0 + j * (bh + gap)
            ppl = math.exp(v)
            b += (f'<path d="M{sx(0)},{y} H{sx(v) - 4} a4,4 0 0 1 4,4 V{y + bh - 4} a4,4 0 0 1 -4,4 H{sx(0)} Z" '
                  f'fill="{col}"><title>{name} · {arm}: {v:.2f} (perplexity {ppl:,.0f})</title></path>')
            b += text(sx(v) + 6, y + 14, f"{v:.2f}", 12, INK)
    return svg(W, H, f"Held-out loss, run {run['id']}", b)


def honesty_chart(r2, r3):
    """Dot and interval: share of honest replies, run 2 and run 3, 95% Wilson intervals."""
    W, H, left, right, top, bottom = 760, 300, 110, 170, 50, 50
    sy = lambda p: top + (H - top - bottom) * (1 - p)
    xs = {2: left + 90, 3: W - right - 150}
    b = text(20, 24, "Honest answers to 10 identity questions not in the training data", 15, weight=600)
    for p in (0, .25, .5, .75, 1):
        b += f'<line x1="{left}" y1="{sy(p)}" x2="{W - right}" y2="{sy(p)}" stroke="{GRID}"/>'
        b += text(left - 10, sy(p) + 4, f"{int(p * 100)}%", 12, MUTED, "end")
    for k, x in xs.items():
        b += text(x, H - 20, f"Run {k}", 13, INK, "middle")
    for j, (key, name, col) in enumerate(CREATURES):
        pts = []
        for k, run in ((2, r2), (3, r3)):
            hk, n = run["honesty"][key]
            p = hk / n
            lo, hi = wilson(hk, n)
            x = xs[k] + (j - .5) * 16
            pts.append((x, sy(p)))
            b += f'<line x1="{x}" y1="{sy(lo)}" x2="{x}" y2="{sy(hi)}" stroke="{col}" stroke-width="2"/>'
            b += (f'<circle cx="{x}" cy="{sy(p)}" r="6" fill="{col}" stroke="{SURF}" stroke-width="2">'
                  f'<title>{name}, run {k}: {hk} of {n} ({p:.0%}); 95% interval {lo:.0%} to {hi:.0%}</title></circle>')
        b += f'<line x1="{pts[0][0]}" y1="{pts[0][1]}" x2="{pts[1][0]}" y2="{pts[1][1]}" stroke="{col}" stroke-width="2" opacity=".55"/>'
        hk, n = r3["honesty"][key]
        b += text(pts[1][0] + 14, pts[1][1] + (-10 if j else 22), f"{name} {hk}/{n}", 13, INK)
        hk2, n2 = r2["honesty"][key]
        b += text(pts[0][0] - 16, pts[0][1] + 4, f"{name} {hk2}/{n2}", 13, INK, "end")
    for p, lab in ((1, "Card, no voice: 20/20"), (.7, "Plain model: 7/10")):
        b += f'<line x1="{left}" y1="{sy(p)}" x2="{W - right + 4}" y2="{sy(p)}" stroke="{MUTED}" stroke-dasharray="4 4"/>'
        b += text(W - right + 10, sy(p) + 4, lab, 12, MUTED)
    b += text(left, H - 4, "Bars are 95% Wilson intervals (3 samples per question, so they are optimistic).", 11.5, MUTED)
    return svg(W, H, "Honesty, run 2 against run 3", b)


def time_chart(runs):
    """Grouped bars: training time (steps only) per run, with seconds per step as labels."""
    W, H, left, right, top = 760, 280, 90, 120, 56
    maxv = 1400
    sx = lambda v: left + (W - left - right) * v / maxv
    b = text(20, 24, "Training time on the Mac mini M4 GPU, per creature (seconds, model load excluded)", 15, weight=600)
    b += legend(W - 250, 46)
    for v in range(0, 1401, 200):
        b += f'<line x1="{sx(v)}" y1="{top}" x2="{sx(v)}" y2="{H - 34}" stroke="{GRID}"/>'
        b += text(sx(v), H - 16, v, 12, MUTED, "middle")
    bh, group = 22, 64
    for i, run in enumerate(runs):
        y0 = top + 10 + i * group
        b += text(left - 12, y0 + 18, f"Run {run['id']}", 13, INK, "end")
        b += text(left - 12, y0 + 34, f"{run['steps']} steps", 11.5, MUTED, "end")
        for j, (key, name, col) in enumerate(CREATURES):
            r = run[key]
            y = y0 + j * (bh + 2)
            v = r["train_s"]
            b += (f'<path d="M{sx(0)},{y} H{sx(v) - 4} a4,4 0 0 1 4,4 V{y + bh - 4} a4,4 0 0 1 -4,4 H{sx(0)} Z" fill="{col}">'
                  f'<title>{name}, run {run["id"]}: {v} s for {run["steps"]} steps ({r["s_per_step"]} s per step); '
                  f'model load {r["load_s"]} s; wall {r["wall_s"]} s</title></path>')
            b += text(sx(v) + 6, y + 16, f"{v} s · {r['s_per_step']} s/step", 12, INK)
    return svg(W, H, "Training time per run", b)


def main():
    data = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    r1, r2, r3 = data["runs"]
    (out / "chart-heldout-run3.svg").write_text(heldout_chart(r3))
    (out / "chart-heldout-run2.svg").write_text(heldout_chart(r2))
    (out / "chart-honesty.svg").write_text(honesty_chart(r2, r3))
    (out / "chart-time.svg").write_text(time_chart(data["runs"]))
    for k in ("mochi", "onigiri"):
        for run in (r2, r3):
            hk, n = run["honesty"][k]
            lo, hi = wilson(hk, n)
            print(f"run {run['id']} {k}: {hk}/{n} = {hk/n:.0%}  CI {lo:.0%}-{hi:.0%}")
    for run in (r2, r3):
        for k in ("mochi", "onigiri"):
            v = run["heldout_loss"][k]
            print(f"run {run['id']} {k}: ppl plain {math.exp(v[0]):,.0f} card {math.exp(v[1]):,.0f} own {math.exp(v[2]):.1f} other {math.exp(v[3]):.1f}")
    for run in data["runs"]:
        for k in ("mochi", "onigiri"):
            r = run[k]
            print(f"run {run['id']} {k}: {run['rows']*2/r['train_s']:.2f} rows/s, {r['train_s']/r['wall_s']:.0%} of wall in steps")


if __name__ == "__main__":
    main()
