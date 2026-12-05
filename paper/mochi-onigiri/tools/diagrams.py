"""CCN string diagrams for the Mochi and Onigiri paper.

Drawn in the conventions of CCN String Diagrams (github.com/lossofgenerality/ccn-string-diagrams):
diagrams read bottom to top, wires are objects (kinds of data), boxes are morphisms (steps),
side by side is the tensor product, a black dot on a wire end marks an input or output, a small
black dot where a wire splits is a copy, and a white dot where wires meet is a join (either branch).

Usage: python3 diagrams.py <out_dir>      (writes fig-*.svg)
Last updated: 2026-12-05 · © Computational Classnotes · CC BY-NC-SA 4.0
"""
import sys
from pathlib import Path

INK = "#17202B"
WIRE_LABEL = "#2A4A80"
FROZEN = "#ECE8DF"      # base model weights: not trained
TRAINED = "#FDE3C8"     # LoRA adapter: trained
PERSON = "#DDEBD8"      # a person's step
SURFACE = "#FFFFFF"
SERIF = "'STIX Two Text','Cambria Math','Times New Roman',serif"
SANS = "'IBM Plex Sans',Inter,system-ui,sans-serif"


class D:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.wires, self.over, self.top, self.fixed = [], [], [], []
        self.shift = 0

    # --- primitives -------------------------------------------------------
    def line(self, x1, y1, x2, y2, halo=False):
        if x1 == x2:
            d = f"M{x1},{y1} L{x2},{y2}"
        else:
            my = (y1 + y2) / 2
            d = f"M{x1},{y1} C{x1},{my} {x2},{my} {x2},{y2}"
        if halo:
            self.wires.append(f'<path d="{d}" fill="none" stroke="{SURFACE}" stroke-width="9"/>')
        self.wires.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>')

    def end(self, x, y, label, where):
        self.top.append(f'<circle cx="{x}" cy="{y}" r="4.5" fill="{INK}"/>')
        dy = 26 if where == "below" else -14
        self.label(x, y + dy, label)

    def label(self, x, y, text, size=19, anchor="middle", color=WIRE_LABEL, italic=True):
        st = "italic" if italic else "normal"
        self.top.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{SERIF}" '
                        f'font-style="{st}" font-size="{size}" fill="{color}">{text}</text>')

    def note(self, x, y, text, size=13, anchor="middle", color="#5A6270"):
        self.top.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{SANS}" '
                        f'font-size="{size}" fill="{color}">{text}</text>')

    def wl(self, x, y, text, side="right"):
        """Label beside a wire."""
        dx = 8 if side == "right" else -8
        self.label(x + dx, y, text, size=16, anchor="start" if side == "right" else "end")

    def box(self, cx, cy, w, h, text, fill=SURFACE, sub=None, size=20):
        x, y = cx - w / 2, cy - h / 2
        self.over.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}" '
                         f'stroke="{INK}" stroke-width="2.4"/>')
        ty = cy + 7 if not sub else cy + 1
        self.over.append(f'<text x="{cx}" y="{ty}" text-anchor="middle" font-family="{SERIF}" '
                         f'font-style="italic" font-size="{size}" fill="{INK}">{text}</text>')
        if sub:
            self.over.append(f'<text x="{cx}" y="{cy + 19}" text-anchor="middle" font-family="{SANS}" '
                             f'font-size="11.5" fill="#5A6270">{sub}</text>')

    def copy(self, x, y):
        self.top.append(f'<circle cx="{x}" cy="{y}" r="5.5" fill="{INK}"/>')

    def join(self, x, y):
        self.top.append(f'<circle cx="{x}" cy="{y}" r="6.5" fill="{SURFACE}" stroke="{INK}" stroke-width="2.4"/>')

    def svg(self):
        body = (f'<g transform="translate(0,{self.shift})">' + "\n".join(self.wires + self.over + self.top)
                + "</g>\n" + "\n".join(self.fixed))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}" role="img" aria-label="{self.title}">\n'
                f'<title>{self.title}</title>\n<rect width="100%" height="100%" fill="{SURFACE}"/>\n'
                f'{body}\n</svg>\n')


def legend(d, x, y):
    items = [(FROZEN, "frozen (base model)"), (TRAINED, "trained (LoRA voice)"), (PERSON, "a person"),
             (SURFACE, "program step")]
    for i, (c, t) in enumerate(items):
        xx = x + i * 165
        d.fixed.append(f'<rect x="{xx}" y="{y - 12}" width="22" height="16" rx="3" fill="{c}" stroke="{INK}" stroke-width="1.5"/>')
        d.fixed.append(f'<text x="{xx + 30}" y="{y + 1}" font-family="{SANS}" font-size="13" fill="#5A6270">{t}</text>')


def fig_training():
    d = D(780, 690, "Figure 1. One training run as a string diagram")
    B = 610  # bottom
    sub = lambda t: f"{t}<tspan baseline-shift='sub' font-size='12'>"
    # team text and agreed edits -> rows per creature and the held-out set
    d.box(230, 515, 200, 56, "split", sub="pyon_to_training · split_holdout")
    d.line(200, B, 200, 543); d.end(200, B, "T", "below")
    d.line(260, B, 260, 543); d.end(260, B, "O", "below")
    d.line(170, 487, 180, 362); d.wl(176, 440, "R<tspan baseline-shift='sub' font-size='12'>M</tspan>", "left")
    d.line(230, 487, 370, 182, halo=True); d.wl(296, 336, "H", "left")
    d.line(290, 487, 600, 362, halo=True); d.wl(470, 402, "R<tspan baseline-shift='sub' font-size='12'>O</tspan>")
    # base weights, copied three times
    d.line(470, B, 470, 470); d.end(470, B, "θ", "below"); d.copy(470, 470)
    d.line(470, 470, 230, 362, halo=True)
    d.line(470, 470, 410, 182, halo=True)
    d.line(470, 470, 550, 362)
    # persona cards
    d.line(60, B, 60, 430); d.line(60, 430, 130, 362); d.end(60, B, "C<tspan baseline-shift='sub' font-size='12'>M</tspan>", "below")
    d.line(720, B, 720, 430); d.line(720, 430, 650, 362); d.end(720, B, "C<tspan baseline-shift='sub' font-size='12'>O</tspan>", "below")
    # training boxes
    d.box(180, 335, 150, 54, "train", fill=TRAINED, sub="LoRA r=16 · 2 epochs")
    d.box(600, 335, 150, 54, "train", fill=TRAINED, sub="LoRA r=16 · 2 epochs")
    d.line(180, 308, 330, 182); d.wl(200, 250, "ΔW<tspan baseline-shift='sub' font-size='12'>M</tspan>", "left")
    d.line(600, 308, 460, 182); d.wl(580, 250, "ΔW<tspan baseline-shift='sub' font-size='12'>O</tspan>")
    # scorecard
    d.box(395, 155, 230, 54, "score", sub="held-out loss · honesty · memory")
    d.line(395, 128, 395, 78); d.end(395, 78, "S", "above")
    d.note(390, 676, "T team-written conversations · O agreed edits · θ Gemma 4 E2B weights · C persona cards · R rows · H held out", size=12.5)
    legend(d, 70, 28)
    return d


def fig_lora():
    d = D(880, 380, "Figure 2. A LoRA layer as a sum of string diagrams")
    top, bot = 70, 300
    def stack(x, boxes, sub_top, sub_bot):
        d.line(x, bot, x, top)
        d.end(x, bot, sub_bot, "below"); d.end(x, top, sub_top, "above")
    # left side: adapted layer
    DO, DI = "d<tspan baseline-shift='sub' font-size='12'>out</tspan>", "d<tspan baseline-shift='sub' font-size='12'>in</tspan>"
    stack(110, None, DO, DI)
    d.box(110, 185, 90, 60, "W′")
    d.label(215, 194, "=", size=30, italic=False, color=INK)
    stack(320, None, DO, DI)
    d.box(320, 185, 90, 60, "W", fill=FROZEN)
    d.label(430, 194, "+", size=30, italic=False, color=INK)
    d.label(505, 194, "α⁄r", size=24, italic=True, color=INK)
    stack(630, None, DO, DI)
    d.box(630, 238, 80, 46, "A", fill=TRAINED)
    d.box(630, 132, 80, 46, "B", fill=TRAINED)
    d.wl(632, 192, "16")
    d.note(745, 140, "B starts at 0,", anchor="start", size=12)
    d.note(745, 156, "so W′ = W", anchor="start", size=12)
    d.note(745, 172, "before training", anchor="start", size=12)
    d.note(440, 352, "A wire labelled n carries a vector of n numbers.", size=12.5)
    d.note(440, 370, "In every attention (q, k, v, o) and MLP (gate, up, down) projection of the language model · α = 32, r = 16", size=12.5)
    return d


def fig_reply():
    d = D(820, 800, "Figure 3. How one creature answers one newcomer post")
    d.shift = 36
    B = 700
    # newcomer message, copied
    d.line(250, B, 250, 640); d.end(250, B, "m", "below"); d.copy(250, 640)
    d.line(250, 640, 150, 575)
    d.line(250, 640, 330, 575)
    # memory store
    d.line(410, B, 410, 575); d.end(410, B, "K<tspan baseline-shift='sub' font-size='12'>c</tspan>", "below")
    d.box(370, 550, 120, 50, "recall", sub="BM25, dated")
    # identity switch
    d.box(150, 550, 130, 50, "switch", sub="identity_switch.py")
    d.line(110, 525, 80, 300); d.wl(52, 470, "IDENTITY", "right")
    d.line(190, 525, 330, 395, halo=True); d.wl(230, 470, "OTHER", "left")
    # inputs to the model
    d.line(370, 525, 410, 395); d.wl(395, 478, "M")
    d.line(530, B, 530, 400); d.end(530, B, "C<tspan baseline-shift='sub' font-size='12'>c</tspan>", "below")
    d.line(640, B, 640, 450); d.line(640, 450, 470, 395) ; d.end(640, B, "θ", "below")
    d.line(740, B, 740, 450); d.line(740, 450, 520, 395); d.end(740, B, "ΔW<tspan baseline-shift='sub' font-size='12'>c</tspan>", "below")
    d.line(530, 400, 445, 395)
    d.box(425, 368, 240, 58, "generate", fill=TRAINED, sub="Gemma 4 E2B + creature’s voice")
    # fixed reply
    d.box(80, 275, 120, 50, "fixed<tspan baseline-shift='sub' font-size='13'>c</tspan>", sub="team’s line")
    d.line(80, 250, 230, 200)
    d.line(425, 340, 270, 200)
    d.join(250, 196)
    d.line(250, 190, 250, 160); d.wl(254, 178, "draft")
    d.box(250, 133, 150, 54, "approve", fill=PERSON, sub="Dara, or reject")
    d.line(250, 106, 250, 60); d.end(250, 60, "post", "above")
    d.note(560, 150, "Nothing reaches Discourse", anchor="start")
    d.note(560, 168, "until a person approves it.", anchor="start")
    d.note(560, 200, "An identity question never", anchor="start")
    d.note(560, 218, "reaches the model: the reply", anchor="start")
    d.note(560, 236, "is the team’s fixed line.", anchor="start")
    d.note(410, 748, "m newcomer’s post · K memory store · M remembered notes · C persona card · θ base weights · ΔW voice adapter", size=12.5)
    legend(d, 120, 26)
    return d


def fig_arms():
    d = D(860, 340, "Figure 4. The four set-ups compared in the scorecard")
    arms = [("a", "plain model", ["m"]), ("b", "card + memory", ["C", "M", "m"]),
            ("c", "+ own voice", ["C", "M", "m", "ΔW<tspan baseline-shift='sub' font-size='11'>c</tspan>"]),
            ("d", "+ other’s voice", ["C", "M", "m", "ΔW<tspan baseline-shift='sub' font-size='11'>c̄</tspan>"])]
    for i, (k, name, ins) in enumerate(arms):
        cx = 110 + i * 215
        n = len(ins)
        xs = [cx + (j - (n - 1) / 2) * 38 for j in range(n)]
        for x, lab in zip(xs, ins):
            d.line(x, 270, x, 200) if x == cx else d.line(x, 270, cx + (x - cx) * 0.6, 200)
            d.end(x, 270, lab, "below")
        fill = TRAINED if n == 4 else FROZEN
        d.box(cx, 175, max(80, n * 40 + 20), 50, "G", fill=fill)
        d.line(cx, 150, cx, 80); d.end(cx, 80, "r", "above")
        d.note(cx, 30, f"({k}) {name}", size=14, color=INK)
    d.note(430, 330, "G is Gemma 4 E2B; each set-up is scored on the team’s held-out reply r (loss per reply token).", size=12.5)
    return d


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for name, f in [("fig-1-training", fig_training), ("fig-2-lora", fig_lora),
                    ("fig-3-reply", fig_reply), ("fig-4-arms", fig_arms)]:
        (out / f"{name}.svg").write_text(f().svg(), encoding="utf-8")
        print("wrote", name)


if __name__ == "__main__":
    main()
