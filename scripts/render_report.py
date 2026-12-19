#!/usr/bin/env python3
"""
Render a Stroom UX/UI audit as a designed PDF (light mode, Stroom Brand Kit colours).

    python scripts/render_report.py audit.json --out ux-ui-audit-report.pdf

Needs reportlab and Pillow (pip install reportlab pillow). Fonts (Inter) and the Stroom logo are
bundled in ../assets. Paths in "screens" are relative to the JSON file.

audit.json:
{
  "screen_type": "Website · 4 pages",
  "audited": "example.com — Homepage, Pricing, Signup, Contact (desktop + mobile)",
  "date": "13 Oct 2026",                                   # optional
  "overall_score": 68,
  "context": "What the business is, who it's for, and the main thing visitors should do.",
  "summary": "Two sentences: biggest strength, biggest opportunity.",
  "ux_lenses": [{"id": "usability", "score": 70, "note": "One line."}, ...],      # all four ids
  "ui_categories": [{"id": "contrast", "score": 55, "note": "One line."}, ...],   # all six ids
  "issues": [{"title": "...", "severity": "high", "category": "contrast",
              "element": "...", "problem": "...", "why": "...", "fix": "...",
              "screen": 0, "box": [x1, y1, x2, y2]}, ...],
  "strengths": [{"title": "...", "detail": "..."}, ...],
  "checklist": [{"id": "C1", "rule": "Body text contrast ≥ 4.5:1", "result": "fail", "note": "optional",
                 "screen": 0, "box": [x1, y1, x2, y2]}, ...],                     # screen+box on every fail
  "screens": [{"label": "Homepage · Phone", "image": "screen.png", "clean": ["Footer", "Partners"]}],
  "structure": {                                            # site-wide pass; omit for a single screen
    "summary": "One or two lines on the IA, navigation and flows as a whole.",
    "sitemap": [{"label": "Home", "level": 0}, {"label": "Services", "level": 1, "note": "...", "flag": true}, ...],
    "flows": [{"name": "Book a consultation", "steps": ["Home", "Services", "Contact form", "Thank-you"],
               "status": "friction", "note": "Where and why it slows down or breaks."}]   # works / friction / breaks
  }
}
Boxes are in that screen image's pixels, drawn tight around the element. Each issue gets its own
screenshot, cropped around its box (box null = a page-wide issue, shown as the top of the screen).
Each failed checklist rule shows its box as an "Example" screenshot under the rule.
"category" on an issue may be a UI id (contrast/hierarchy/spacing/typography/touch_targets/consistency)
or a UX lens id (usability/accessibility/trust/conversion) — both render the same way.
Problems in the data are printed as warnings and fixed where it's safe.
"""
import argparse
import io
import json
import os
import re
import sys
from xml.sax.saxutils import escape

try:
    from PIL import Image
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, KeepTogether, PageTemplate, Paragraph, Spacer,
                                    Table, TableStyle)
except ImportError as e:  # pragma: no cover
    sys.exit(f"Missing dependency ({e.name}). Install with: pip install reportlab pillow")

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))

# ---------- Stroom design tokens, from the Stroom Brand Kit (04-Colours/stroom-colours.json) ----------
# Light mode: Warm Paper is the page ground and Paper (white) the card surface, the same pairing the
# brand guidelines use. Flat colour only — the kit rules out gradients, glows and soft shadows.
# Every text/background pair below was checked against WCAG 2.2 AA (ratios in the comments).
BG = HexColor("#F4F1EA")       # Warm Paper — page ground ("secondary ground")
PANEL = HexColor("#FFFFFF")    # Paper — cards
WELL = HexColor("#F4F1EA")     # Warm Paper — screenshot wells and the fix box inside white cards
FG = HexColor("#111111")       # Ink — text and shapes (18.9:1 on Paper)
MUTED = HexColor("#5E5A52")    # secondary text, derived warm grey (6.9:1 on Paper, 6.1:1 on Warm Paper)
LINE = HexColor("#D8D2C4")     # hairlines (derived, decorative only)
TRACK = HexColor("#E7E2D6")    # empty part of score ring and bars (derived)

BRAND = HexColor("#1500E8")    # Stroom Blue — lead colour; white text on it (9.6:1), and readable as
                               # an accent on Paper (9.6:1) and Warm Paper (8.5:1)
RED = HexColor("#FF2A1F")      # Alerts only — high severity, failed rules, problem boxes; Ink text on it (5.0:1)
YELLOW = HexColor("#E8D600")   # brand swatch — medium severity; Ink text on it (12.6:1)
# Cyan, Orange and Green are the kit's remaining swatches; green is "modules only" and none of them
# is needed as a status colour here.

SEV = {"high": ("High", FG, RED), "medium": ("Medium", FG, YELLOW), "low": ("Low", FG, TRACK)}
SEV_ORDER = {"high": 0, "medium": 1, "low": 2}
RESULT = {"pass": ("✓ Pass", white, BRAND), "fail": ("✗ Fail", FG, RED), "na": ("– Can't tell", FG, TRACK)}

UX_CATS = [("usability", "Usability & Navigation"), ("accessibility", "Accessibility & Inclusivity"),
           ("trust", "Trust & Credibility"), ("conversion", "Conversion & Alignment")]
UI_CATS = [("contrast", "Contrast & readability"), ("hierarchy", "Visual hierarchy"), ("spacing", "Spacing & alignment"),
           ("typography", "Typography"), ("touch_targets", "Touch targets"), ("consistency", "Consistency & clarity")]
CAT_LABEL = dict(UX_CATS + UI_CATS)
GROUPS = [("C", "Contrast & readability"), ("H", "Visual hierarchy"), ("S", "Spacing & alignment"),
          ("T", "Typography"), ("P", "Touch targets"), ("K", "Consistency & clarity")]
RULE_IDS = [f"{g}{n}" for g, count in (("C", 5), ("H", 4), ("S", 4), ("T", 4), ("P", 4), ("K", 4)) for n in range(1, count + 1)]

PAGE_W, PAGE_H = A4
MARGIN = 36
CONTENT_W = PAGE_W - 2 * MARGIN
CARD_R, INNER_R, BTN_R = 14, 10, 10   # brand: cards 12–16px, buttons ~12px, inner radius smaller than outer

# ---------- fonts ----------
FONT_FILES = {"Inter": "Inter-Regular.ttf", "Inter-SemiBold": "Inter-SemiBold.ttf", "Inter-Bold": "Inter-Bold.ttf"}
for name, file in FONT_FILES.items():
    pdfmetrics.registerFont(TTFont(name, os.path.join(ASSETS, "fonts", file)))
pdfmetrics.registerFontFamily("Inter", normal="Inter", bold="Inter-Bold", italic="Inter", boldItalic="Inter-Bold")
GLYPHS = set(pdfmetrics.getFont("Inter").face.charToGlyph)


def hexstr(color):
    return "#" + color.hexval()[2:]


def clean(text) -> str:
    """Escape for reportlab markup, keep **bold**, drop characters the font can't draw."""
    s = "" if text is None else str(text)
    s = "".join(ch if ord(ch) in GLYPHS or ch in "\n\t " else "" for ch in s)
    s = escape(s).replace("`", "")
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return s.replace("\n", "<br/>")


def style(size=10, font="Inter", color=FG, leading=None, **kw):
    return ParagraphStyle("s", fontName=font, fontSize=size, textColor=color, leading=leading or size * 1.42, **kw)


S_BODY = style(9.5)
S_MUTED = style(9, color=MUTED)
S_SMALL_MUTED = style(8, color=MUTED)
S_LABEL = style(7.5, "Inter-SemiBold", MUTED)
S_FIX_LABEL = style(7.5, "Inter-Bold", BRAND)
S_H2 = style(12.5, "Inter-SemiBold", leading=16)
S_H3 = style(11, "Inter-SemiBold", leading=14)


def verdict(score):
    return "Excellent" if score >= 85 else "Solid" if score >= 70 else "Needs polish" if score >= 55 else "Needs work" if score >= 40 else "Needs a rethink"


def round_rect(c, x, y, w, h, r, fill, stroke=None, width=1):
    c.saveState()
    c.setFillColor(fill)
    if stroke is not None:
        c.setStrokeColor(stroke)
        c.setLineWidth(width)
    c.roundRect(x, y, w, h, r, stroke=1 if stroke is not None else 0, fill=1)
    c.restoreState()


def pill(c, x, y, text, fg, bg, size=7.5, font="Inter-SemiBold", pad=6, h=14):
    """Draws a pill with its left edge at x and vertical centre at y; returns its width."""
    w = pdfmetrics.stringWidth(text, font, size) + 2 * pad
    round_rect(c, x, y - h / 2, w, h, h / 2, bg)
    c.setFillColor(fg)
    c.setFont(font, size)
    c.drawString(x + pad, y - size * 0.35, text)
    return w


def para_height(p, width):
    return p.wrap(width, 10_000)[1]


# ---------- screenshot crops ----------
def crop_rect(img, box, max_w, max_h, min_h=110, zoom=2.0):
    """Region of `img` to show for `box`: the element plus enough surroundings to recognise where it
    is, sized so it fits max_w × max_h without being blown up more than `zoom`×. No box → the top of
    the screen (roughly what a visitor sees first)."""
    W, H = img.width, img.height
    if box is None:
        ch = min(H, int(W * (1.25 if H > W * 1.15 else 0.62)))
        return (0, 0, W, ch)
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    pad_x = max(bw * 0.6, W * 0.12, 40)
    pad_y = max(bh * 1.0, 60)
    cx1, cx2 = x1 - pad_x, x2 + pad_x
    cy1, cy2 = y1 - pad_y, y2 + pad_y

    def fit(a1, a2, size):  # shift a span back inside 0..size, then clip
        if a1 < 0:
            a2, a1 = a2 - a1, 0
        if a2 > size:
            a1, a2 = a1 - (a2 - size), size
        return max(0, a1), min(size, a2)

    cx1, cx2 = fit(cx1, cx2, W)
    cy1, cy2 = fit(cy1, cy2, H)
    s = min(max_w / (cx2 - cx1), max_h / (cy2 - cy1), zoom)
    if (cy2 - cy1) * s < min_h:  # a very wide, thin strip: show a bit more height
        extra = (min_h / s - (cy2 - cy1)) / 2
        cy1, cy2 = fit(cy1 - extra, cy2 + extra, H)
    return tuple(int(round(v)) for v in (cx1, cy1, cx2, cy2))


class Shot(Flowable):
    """A cropped screenshot in a Warm Paper well, with the problem area outlined in Red."""

    def __init__(self, img, box, max_h, label="", zoom=2.0, max_w=None):
        super().__init__()
        self.img, self.box, self.max_h, self.label, self.zoom, self.max_w = img, box, max_h, label, zoom, max_w

    def wrap(self, aw, ah):
        self.width = aw if self.max_w is None else min(aw, self.max_w)
        pad = 10
        self.inner_w = self.width - 2 * pad
        self.crop = crop_rect(self.img, self.box, self.inner_w, self.max_h)
        cw, ch = self.crop[2] - self.crop[0], self.crop[3] - self.crop[1]
        self.s = min(self.inner_w / cw, self.max_h / ch, self.zoom)
        self.dw, self.dh = cw * self.s, ch * self.s
        self.cap = Paragraph(clean(self.label), S_SMALL_MUTED) if self.label else None
        self.cap_h = para_height(self.cap, self.inner_w) + 6 if self.cap else 0
        self.h = pad + self.cap_h + self.dh + pad
        return self.width, self.h

    def draw(self):
        c, pad = self.canv, 10
        round_rect(c, 0, 0, self.width, self.h, INNER_R, WELL)
        if self.cap:
            self.cap.drawOn(c, pad, self.h - pad - para_height(self.cap, self.inner_w))
        x0 = pad + (self.inner_w - self.dw) / 2
        y0 = pad
        part = self.img.crop(self.crop).convert("RGB")
        buf = io.BytesIO()
        part.save(buf, "JPEG", quality=90, optimize=True)
        buf.seek(0)
        c.saveState()
        path = c.beginPath()
        path.roundRect(x0, y0, self.dw, self.dh, 6)
        c.clipPath(path, stroke=0)
        c.drawImage(ImageReader(buf), x0, y0, self.dw, self.dh)
        c.restoreState()
        c.saveState()
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.roundRect(x0, y0, self.dw, self.dh, 6, stroke=1, fill=0)
        c.restoreState()
        if self.box is None:
            return
        bx1, by1, bx2, by2 = self.box
        cx1, cy1 = self.crop[0], self.crop[1]
        rx = x0 + (bx1 - cx1) * self.s
        rw = (bx2 - bx1) * self.s
        rh = (by2 - by1) * self.s
        ry = y0 + self.dh - (by1 - cy1) * self.s - rh
        grow = 3
        c.saveState()
        c.setLineJoin(1)
        c.setStrokeColor(white)  # thin white halo keeps the red box visible on dark or red screens
        c.setLineWidth(4.2)
        c.roundRect(rx - grow, ry - grow, rw + 2 * grow, rh + 2 * grow, 4, stroke=1, fill=0)
        c.setStrokeColor(RED)
        c.setLineWidth(2.2)
        c.roundRect(rx - grow, ry - grow, rw + 2 * grow, rh + 2 * grow, 4, stroke=1, fill=0)
        c.restoreState()


# ---------- flowables ----------
class Header(Flowable):
    def __init__(self, data):
        super().__init__()
        self.data = data

    def wrap(self, aw, ah):
        return aw, 28

    def draw(self):
        c = self.canv
        logo = os.path.join(ASSETS, "stroom-logo-horizontal.png")  # English lockup, colour (black word) — "logo on light"
        lw, lh = ImageReader(logo).getSize()
        h = 24
        c.drawImage(logo, 0, 2, h * lw / lh, h, mask="auto")
        c.linkURL("https://stroomstudio.com", (0, 0, h * lw / lh, 28), relative=1)
        label = "UX/UI Audit" + (f" · {self.data['date']}" if self.data.get("date") else "")
        w = pdfmetrics.stringWidth(label, "Inter-SemiBold", 8) + 16
        pill(c, CONTENT_W - w, 14, label, FG, PANEL, size=8, pad=8, h=18)


class Panel(Flowable):
    """Rounded white card that lays out a list of (flowable, gap_after) children."""

    def __init__(self, children, pad=16, fill=PANEL, radius=CARD_R, splittable=False):
        super().__init__()
        self.children, self.pad, self.fill, self.radius = children, pad, fill, radius
        self.splittable = splittable

    def wrap(self, aw, ah):
        self.inner_w = aw - 2 * self.pad
        self.heights = [f.wrap(self.inner_w, 10_000)[1] for f, _ in self.children]
        self.h = sum(self.heights) + sum(g for _, g in self.children) + 2 * self.pad
        self.width = aw
        return aw, self.h

    def split(self, aw, ah):
        """Continue a long card on the next page rather than leaving half a page empty. The first
        part keeps at least its first two children (for an issue: the heading and its screenshot)."""
        if not self.splittable:
            return []
        self.wrap(aw, ah)
        used, k = 2 * self.pad, 0
        for (f, gap), fh in zip(self.children, self.heights):
            if used + fh > ah:
                break
            used += fh + gap
            k += 1
        if k < 2 or k >= len(self.children):
            return []
        first = self.children[:k - 1] + [(self.children[k - 1][0], 0)]
        return [Panel(first, self.pad, self.fill, self.radius), Spacer(1, 8),
                Panel(self.children[k:], self.pad, self.fill, self.radius, splittable=True)]

    def draw(self):
        round_rect(self.canv, 0, 0, self.width, self.h, self.radius, self.fill)
        y = self.h - self.pad
        for (f, gap), fh in zip(self.children, self.heights):
            y -= fh
            f.drawOn(self.canv, self.pad, y)
            y -= gap


class ScoreRing(Flowable):
    def __init__(self, score, summary):
        super().__init__()
        self.score, self.summary = score, summary

    def wrap(self, aw, ah):
        self.aw = aw
        self.text = [Paragraph(clean(verdict(self.score)), style(19, "Inter-Bold", leading=23)),
                     Paragraph(clean(self.summary), style(10, color=MUTED, leading=15))]
        self.text_w = aw - 126
        self.text_h = sum(para_height(p, self.text_w) for p in self.text) + 6
        self.h = max(104, self.text_h)
        return aw, self.h

    def draw(self):
        c = self.canv
        cx, cy, r = 52, self.h / 2, 46
        c.setLineWidth(8)
        c.setStrokeColor(TRACK)
        c.circle(cx, cy, r, stroke=1, fill=0)
        c.setStrokeColor(BRAND)
        c.setLineCap(1)
        if self.score > 0:
            c.arc(cx - r, cy - r, cx + r, cy + r, startAng=90, extent=-3.6 * self.score)
        c.setFillColor(FG)
        c.setFont("Inter-SemiBold", 30)
        c.drawCentredString(cx, cy - 2, str(self.score))
        c.setFillColor(MUTED)
        c.setFont("Inter", 8)
        c.drawCentredString(cx, cy - 16, "/ 100")
        y = self.h / 2 + self.text_h / 2
        for i, p in enumerate(self.text):
            ph = para_height(p, self.text_w)
            y -= ph
            p.drawOn(c, 126, y)
            y -= 6 if i == 0 else 0


class CategoryGrid(Flowable):
    def __init__(self, categories):
        super().__init__()
        self.cats = categories

    def wrap(self, aw, ah):
        self.col_w = (aw - 24) / 2
        self.rows = []
        for i in range(0, len(self.cats), 2):
            cells = []
            for cat in self.cats[i:i + 2]:
                note = Paragraph(clean(cat["note"]), style(8, color=MUTED, leading=11)) if cat["note"] else None
                cells.append((cat, note, 26 + (para_height(note, self.col_w) if note else 0)))
            self.rows.append((cells, max(c[2] for c in cells)))
        self.h = sum(h for _, h in self.rows) + 12 * (len(self.rows) - 1)
        return aw, self.h

    def draw(self):
        c = self.canv
        y = self.h
        for cells, rh in self.rows:
            for col, (cat, note, _) in enumerate(cells):
                x = col * (self.col_w + 24)
                c.setFillColor(FG)
                c.setFont("Inter-SemiBold", 9)
                c.drawString(x, y - 9, CAT_LABEL[cat["id"]])
                c.setFillColor(MUTED)
                c.setFont("Inter", 9)
                c.drawRightString(x + self.col_w, y - 9, str(cat["score"]))
                round_rect(c, x, y - 19, self.col_w, 5, 2.5, TRACK)
                if cat["score"]:
                    round_rect(c, x, y - 19, max(5, self.col_w * cat["score"] / 100), 5, 2.5, BRAND)
                if note:
                    nh = para_height(note, self.col_w)
                    note.drawOn(c, x, y - 25 - nh)
            y -= rh + 12


class CardHead(Flowable):
    """Issue number, title, severity pill and category."""

    def __init__(self, n, issue):
        super().__init__()
        self.n, self.issue = n, issue

    def wrap(self, aw, ah):
        self.title = Paragraph(clean(self.issue["title"]), S_H3)
        self.title_w = aw - 32
        self.title_h = para_height(self.title, self.title_w)
        self.h = max(22, self.title_h + 20)
        return aw, self.h

    def draw(self):
        c = self.canv
        c.setFillColor(BRAND)
        c.circle(11, self.h - 11, 11, stroke=0, fill=1)
        c.setFillColor(white)
        c.setFont("Inter-Bold", 10)
        c.drawCentredString(11, self.h - 14.5, str(self.n))
        self.title.drawOn(c, 32, self.h - self.title_h)
        label, fg, bg = SEV[self.issue["severity"]]
        meta_y = self.h - self.title_h - 10
        w = pill(c, 32, meta_y, label, fg, bg)
        c.setFillColor(MUTED)
        c.setFont("Inter", 8)
        c.drawString(32 + w + 8, meta_y - 3, CAT_LABEL.get(self.issue.get("category"), ""))


class FixBox(Flowable):
    def __init__(self, text):
        super().__init__()
        self.lab = Paragraph("FIX", S_FIX_LABEL)
        self.txt = Paragraph(clean(text), S_BODY)

    def wrap(self, aw, ah):
        self.width = aw
        self.inner = aw - 30
        self.lh, self.th = para_height(self.lab, self.inner), para_height(self.txt, self.inner)
        self.h = 10 + self.lh + 2 + self.th + 10
        return aw, self.h

    def draw(self):
        c = self.canv
        round_rect(c, 0, 0, self.width, self.h, INNER_R, WELL)
        c.setFillColor(BRAND)
        c.rect(0, 8, 3, self.h - 16, stroke=0, fill=1)
        self.lab.drawOn(c, 18, self.h - 10 - self.lh)
        self.txt.drawOn(c, 18, 10)


FLOW_STATUS = {"works": ("Works", white, BRAND), "friction": ("Friction", FG, YELLOW), "breaks": ("Breaks", FG, RED)}


class SitemapTree(Flowable):
    """The site's structure as an indented tree. Flagged pages get a red marker and their note."""

    def __init__(self, nodes):
        super().__init__()
        self.nodes = nodes

    def wrap(self, aw, ah):
        self.width = aw
        self.rows = []
        for nd in self.nodes:
            x = 14 * nd["level"] + 14
            txt = f"<b>{clean(nd['label'])}</b>" if nd["level"] == 0 else clean(nd["label"])
            if nd.get("note"):
                color = hexstr(FG) if nd["flag"] else hexstr(MUTED)
                txt += f"<font color='{color}' size='8'>  —  {clean(nd['note'])}</font>"
            p = Paragraph(txt, style(9, leading=12.5))
            self.rows.append((x, p, para_height(p, aw - x), nd))
        self.h = sum(r[2] for r in self.rows) + 5 * max(0, len(self.rows) - 1)
        return aw, self.h

    def draw(self):
        c = self.canv
        y = self.h
        anchor = {}  # level -> y where the next child's connector should start
        for x, p, h, nd in self.rows:
            lvl, cy = nd["level"], y - 6.5
            if lvl:
                vx = 4 if lvl == 1 else 14 * (lvl - 1) + 9  # under the parent's marker
                top = anchor.get(lvl, cy + 8)
                c.setStrokeColor(LINE)
                c.setLineWidth(0.8)
                c.line(vx, top, vx, cy)
                c.line(vx, cy, x - (8 if nd["flag"] else 3), cy)
            if nd["flag"]:
                c.setFillColor(RED)
                c.circle(x - 5 if lvl else 4, cy, 2.8, stroke=0, fill=1)
            elif not lvl:
                c.setFillColor(FG)
                c.rect(1, cy - 3, 6, 6, stroke=0, fill=1)
            p.drawOn(c, x, y - h)
            anchor[lvl] = cy
            anchor[lvl + 1] = cy - 4
            for deeper in [k for k in anchor if k > lvl + 1]:
                del anchor[deeper]
            y -= h + 5


class FlowRow(Flowable):
    """One user flow: name, status pill, steps as chips joined by arrows (wrapping), and a note."""

    def __init__(self, flow):
        super().__init__()
        self.flow = flow

    def wrap(self, aw, ah):
        self.width = aw
        self.name = Paragraph(f"<b>{clean(self.flow['name'])}</b>"
                              f"<font color='{hexstr(MUTED)}' size='8'>  ·  {len(self.flow['steps'])} steps</font>", style(9.5))
        self.name_h = para_height(self.name, aw - 80)
        self.chips, x, line = [], 0, 0
        for i, step in enumerate(self.flow["steps"]):
            text = "".join(ch for ch in str(step) if ord(ch) in GLYPHS)
            w = pdfmetrics.stringWidth(text, "Inter", 8) + 16
            if x and x + w > aw:
                x, line = 0, line + 1
            self.chips.append((x, line, w, text, i == len(self.flow["steps"]) - 1))
            x += w + 18
        self.lines = line + 1
        self.note = Paragraph(clean(self.flow["note"]), style(8.5, color=MUTED, leading=12)) if self.flow.get("note") else None
        self.note_h = para_height(self.note, aw) + 6 if self.note else 0
        self.h = self.name_h + 8 + self.lines * 26 - 6 + self.note_h
        return aw, self.h

    def draw(self):
        c = self.canv
        self.name.drawOn(c, 0, self.h - self.name_h)
        label, fg, bg = FLOW_STATUS[self.flow["status"]]
        w = pdfmetrics.stringWidth(label, "Inter-SemiBold", 7.5) + 12
        pill(c, self.width - w, self.h - 7, label, fg, bg)
        top = self.h - self.name_h - 8
        for x, line, w, text, last in self.chips:
            y = top - line * 26 - 20
            round_rect(c, x, y, w, 20, 6, WELL)
            c.setFillColor(FG)
            c.setFont("Inter", 8)
            c.drawString(x + 8, y + 7, text)
            if not last:
                c.setStrokeColor(MUTED)
                c.setLineWidth(1)
                ax = x + w + 4
                c.line(ax, y + 10, ax + 10, y + 10)
                c.line(ax + 7, y + 13, ax + 10, y + 10)
                c.line(ax + 7, y + 7, ax + 10, y + 10)
        if self.note:
            self.note.drawOn(c, 0, 0)


def structure_panel(st):
    children = [(Paragraph("Site structure & user flows", S_H2), 6)]
    if st.get("summary"):
        children.append((Paragraph(clean(st["summary"]), style(9.5, color=MUTED, leading=14)), 12))
    if st["sitemap"]:
        children += [(Paragraph("SITEMAP & NAVIGATION", S_LABEL), 8), (SitemapTree(st["sitemap"]), 14)]
    if st["flows"]:
        children.append((Paragraph("KEY USER FLOWS", S_LABEL), 8))
        for f in st["flows"]:
            children.append((FlowRow(f), 14))
    children[-1] = (children[-1][0], 0)
    return Panel(children, pad=18, splittable=True)


def issue_card(n, iss, screens):
    children = [(CardHead(n, iss), 10)]
    if screens:
        sc = screens[iss["screen"]]
        label = sc["label"] + (" · whole page" if iss["box"] is None else "")
        children.append((Shot(sc["img"], iss["box"], 230, label), 12))
    for lab, key in (("WHERE", "element"), ("WHAT'S WRONG", "problem"), ("WHY IT MATTERS", "why")):
        if iss.get(key):
            children += [(Paragraph(lab, S_LABEL), 2), (Paragraph(clean(iss[key]), S_BODY), 8)]
    children.append((FixBox(iss.get("fix", "")), 0))
    return Panel(children, pad=16, splittable=True)


class Strengths(Flowable):
    def __init__(self, strengths):
        super().__init__()
        self.items = strengths

    def wrap(self, aw, ah):
        self.inner = aw - 30
        self.paras = [Paragraph(f"<b>{clean(s['title'])}</b><br/><font color='{hexstr(MUTED)}'>{clean(s['detail'])}</font>", S_BODY)
                      for s in self.items]
        self.hs = [para_height(p, self.inner) for p in self.paras]
        self.h = sum(self.hs) + 10 * (len(self.hs) - 1)
        return aw, self.h

    def draw(self):
        c = self.canv
        y = self.h
        for p, h in zip(self.paras, self.hs):
            c.setFillColor(BRAND)
            c.circle(9, y - 9, 9, stroke=0, fill=1)
            c.setFillColor(white)
            c.setFont("Inter-Bold", 9)
            c.drawCentredString(9, y - 12, "✓")
            p.drawOn(c, 30, y - h)
            y -= h + 10


class ResultPill(Flowable):
    def __init__(self, result):
        super().__init__()
        self.text, self.fg, self.bg = RESULT[result]

    def wrap(self, aw, ah):
        self.w = pdfmetrics.stringWidth(self.text, "Inter-SemiBold", 7.5) + 12
        return self.w, 14

    def draw(self):
        pill(self.canv, 0, 7, self.text, self.fg, self.bg)


class CTA(Flowable):
    """Closing call to action: a flat Stroom Blue panel (no gradient), white text, two buttons."""

    def wrap(self, aw, ah):
        self.aw = aw
        self.p = Paragraph("Stroom Studio's designers review the whole product, test with real users and hand you a prioritised "
                           "plan your team can ship. Clients addressing issues like these typically see 87% higher sales and "
                           "83% higher engagement.",
                           style(10, color=white, leading=15))
        self.ph = para_height(self.p, aw - 48)
        self.h = 24 + 24 + 10 + self.ph + 16 + 30 + 24
        return aw, self.h

    def draw(self):
        c = self.canv
        round_rect(c, 0, 0, self.aw, self.h, CARD_R + 2, BRAND)
        y = self.h - 24
        c.setFillColor(white)
        c.setFont("Inter-Bold", 17)
        c.drawString(24, y - 17, "Want a deeper audit from a human?")
        y -= 24 + 10
        self.p.drawOn(c, 24, y - self.ph)
        y -= self.ph + 16
        x = 24
        for text, url, filled in (("Book Stroom Studio  ↗", "https://stroomstudio.com", True),
                                  ("Follow @stroomstudios", "https://instagram.com/stroomstudios", False)):
            w = pdfmetrics.stringWidth(text, "Inter-SemiBold", 9.5) + 28
            if filled:
                round_rect(c, x, y - 30, w, 30, BTN_R, white)
            else:
                round_rect(c, x + 0.6, y - 29.4, w - 1.2, 28.8, BTN_R, BRAND, stroke=white, width=1.2)
            c.setFillColor(FG if filled else white)
            c.setFont("Inter-SemiBold", 9.5)
            c.drawString(x + 14, y - 19, text)
            c.linkURL(url, (x, y - 30, x + w, y), relative=1)
            x += w + 8


# ---------- data ----------
def clamp(value, warnings, where):
    try:
        n = round(float(value))
    except (TypeError, ValueError):
        warnings.append(f"{where}: {value!r} isn't a number; using 0")
        return 0
    if not 0 <= n <= 100:
        warnings.append(f"{where}: {n} clamped to 0–100")
    return max(0, min(100, n))


def read_box(box, img, w, where):
    """Validate a [x1, y1, x2, y2] box against its image; returns a clean box or None."""
    if box is None:
        return None
    if not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) for v in box)):
        w.append(f"{where}: box {box!r} isn't [x1, y1, x2, y2]; dropped")
        return None
    x1, x2 = sorted((max(0, min(img.width, box[0])), max(0, min(img.width, box[2]))))
    y1, y2 = sorted((max(0, min(img.height, box[1])), max(0, min(img.height, box[3]))))
    if x2 - x1 < 4 or y2 - y1 < 4:
        w.append(f"{where}: box is empty inside the {img.width}×{img.height} image; dropped")
        return None
    if [x1, y1, x2, y2] != list(box):
        w.append(f"{where}: box clipped to the {img.width}×{img.height} image")
    return [x1, y1, x2, y2]


def read_screen(si, screens, w, where):
    si = si or 0
    if screens and not (isinstance(si, int) and 0 <= si < len(screens)):
        w.append(f"{where}: screen {si!r} doesn't exist → 0")
        si = 0
    return si


def prepare(report, base_dir):
    w = []
    d = dict(report)
    d["overall_score"] = clamp(report.get("overall_score"), w, "overall_score")
    d["context"] = report.get("context", "")
    if not d["context"]:
        w.append("no context given; ask what the business is, who it's for and the main goal before auditing")

    def read_cats(key, spec, label):
        cats = {c.get("id"): c for c in report.get(key, [])}
        if missing := [c for c, _ in spec if c not in cats]:
            w.append(f"{label} missing: {', '.join(missing)}")
        return [{"id": c, "score": clamp(cats.get(c, {}).get("score", 0), w, f"{label} {c}"), "note": cats.get(c, {}).get("note", "")} for c, _ in spec]

    d["ux_lenses"] = read_cats("ux_lenses", UX_CATS, "ux_lenses")
    d["ui_categories"] = read_cats("ui_categories", UI_CATS, "ui_categories")

    screens = []
    for s in report.get("screens", []):
        path = s["image"] if os.path.isabs(s["image"]) else os.path.join(base_dir, s["image"])
        img = Image.open(path)
        img = img.convert("RGB") if img.mode not in ("RGB", "L") else img
        screens.append({"label": s.get("label", ""), "img": img, "clean": s.get("clean") or []})
    if not screens:
        w.append("no screens given; issues and failed rules will have no screenshots")
    d["screens"] = screens

    issues = []
    for i, iss in enumerate(report.get("issues", [])):
        iss = dict(iss)
        if iss.get("severity") not in SEV:
            w.append(f"issue {i + 1}: severity {iss.get('severity')!r} → medium")
            iss["severity"] = "medium"
        iss["screen"] = read_screen(iss.get("screen"), screens, w, f"issue {i + 1}")
        iss["box"] = read_box(iss.get("box"), screens[iss["screen"]]["img"], w, f"issue {i + 1}") if screens else None
        issues.append(iss)
    issues.sort(key=lambda x: SEV_ORDER[x["severity"]])
    ceiling = max(8, 6 * max(1, len(screens)))
    if not 4 <= len(issues) <= ceiling:
        w.append(f"{len(issues)} issues for {len(screens)} screen(s) (expected roughly 4–{ceiling})")
    d["issues"] = issues

    st = report.get("structure")
    if st:
        sitemap = []
        for nd in st.get("sitemap", []):
            lvl = nd.get("level", 0)
            lvl = max(0, min(4, int(lvl))) if isinstance(lvl, (int, float)) else 0
            sitemap.append({"label": nd.get("label", ""), "level": lvl, "note": nd.get("note", ""), "flag": bool(nd.get("flag"))})
        flows = []
        for f in st.get("flows", []):
            status = str(f.get("status", "works")).lower()
            if status not in FLOW_STATUS:
                w.append(f"flow {f.get('name')!r}: status {status!r} → friction")
                status = "friction"
            if not f.get("steps"):
                w.append(f"flow {f.get('name')!r}: no steps; skipped")
                continue
            flows.append({"name": f.get("name", "Flow"), "steps": f["steps"], "status": status, "note": f.get("note", "")})
        d["structure"] = {"summary": st.get("summary", ""), "sitemap": sitemap, "flows": flows}
        if not sitemap and not flows:
            d["structure"] = None
    else:
        d["structure"] = None
        if len(screens) > 1:
            w.append("no structure given; a multi-page audit should include the sitemap/navigation and key user flows")

    rows, seen = [], set()
    for r in report.get("checklist", []):
        r = dict(r)
        res = str(r.get("result", "")).strip().lower()
        r["result"] = res if res in RESULT else "na"
        seen.add(r.get("id"))
        r["screen"] = read_screen(r.get("screen"), screens, w, f"checklist {r.get('id')}")
        r["box"] = read_box(r.get("box"), screens[r["screen"]]["img"], w, f"checklist {r.get('id')}") if screens else None
        if r["result"] == "fail" and r["box"] is None and screens:
            w.append(f"checklist {r.get('id')}: failed but has no screen/box, so no example screenshot is shown")
        rows.append(r)
    if missing := [r for r in RULE_IDS if r not in seen]:
        w.append(f"checklist missing rules: {', '.join(missing)}")
    d["checklist"] = rows
    return d, w


def build(d, out_path):
    def on_page(c, doc):
        c.saveState()
        c.setFillColor(BG)
        c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
        c.setFillColor(MUTED)
        c.setFont("Inter", 7.5)
        c.drawString(MARGIN, 20, "Stroom UX/UI Audit · stroomstudio.com")
        c.drawRightString(PAGE_W - MARGIN, 20, f"{doc.page}")
        c.restoreState()

    doc = BaseDocTemplate(out_path, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN + 6,
                          title=f"UX/UI audit report — {d.get('screen_type', '')}", author="Stroom Studio", subject="UX/UI audit")
    frame = Frame(MARGIN, MARGIN + 6, CONTENT_W, PAGE_H - 2 * MARGIN - 6, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="page", frames=[frame], onPage=on_page)])

    # ---- cover ----
    story = [Header(d), Spacer(1, 18)]
    if d.get("screen_type"):
        story += [Paragraph(clean(d["screen_type"]).upper(), style(8, color=MUTED, leading=11)), Spacer(1, 4)]
    story += [Paragraph("UX/UI audit report", style(26, "Inter-Bold", leading=30)), Spacer(1, 4)]
    if d.get("audited"):
        story += [Paragraph("Audited: " + clean(d["audited"]), S_MUTED)]
    if d.get("context"):
        story += [Paragraph("About this product: " + clean(d["context"]), S_MUTED)]
    story += [Spacer(1, 16), Panel([(ScoreRing(d["overall_score"], d.get("summary", "")), 0)], pad=18), Spacer(1, 12),
              Panel([(Paragraph("Experience (UX)", S_H2), 12), (CategoryGrid(d["ux_lenses"]), 0)], pad=18), Spacer(1, 12),
              Panel([(Paragraph("Interface (UI)", S_H2), 12), (CategoryGrid(d["ui_categories"]), 0)], pad=18), Spacer(1, 12)]
    if d["screens"]:
        lines = []
        for s in d["screens"]:
            txt = f"<b>{clean(s['label'] or 'Screen')}</b>"
            if s["clean"]:
                txt += f"<font color='{hexstr(MUTED)}'> · also reviewed, no issues: {clean(', '.join(s['clean']))}</font>"
            lines.append((Paragraph(txt, style(9)), 4))
        story += [Panel([(Paragraph("What we reviewed", S_H2), 10)] + lines, pad=18), Spacer(1, 18)]
    if d["structure"]:
        story += [structure_panel(d["structure"]), Spacer(1, 18)]

    # ---- one card per issue, each with its own screenshot ----
    n = len(d["issues"])
    story += [Paragraph(f"{n} {'thing' if n == 1 else 'things'} to fix", style(15, "Inter-SemiBold", leading=19, keepWithNext=1, spaceAfter=4)),
              Paragraph("Each issue shows where it is, outlined in red.", style(9, color=MUTED, keepWithNext=1, spaceAfter=10))]
    for i, iss in enumerate(d["issues"]):
        story += [issue_card(i + 1, iss, d["screens"]), Spacer(1, 10)]

    if d.get("strengths"):
        story += [Spacer(1, 8), Panel([(Paragraph("What's working", S_H2), 12), (Strengths(d["strengths"]), 0)], pad=18), Spacer(1, 18)]

    # ---- checklist, with an example screenshot under every failed rule ----
    tally = {k: sum(1 for r in d["checklist"] if r["result"] == k) for k in RESULT}
    story += [Paragraph("The full UI checklist · 25 rules", style(15, "Inter-SemiBold", leading=19, keepWithNext=1, spaceAfter=4)),
              Paragraph(f"{tally['pass']} passed  ·  {tally['fail']} failed  ·  {tally['na']} can't tell", style(9, "Inter-SemiBold", color=MUTED, keepWithNext=1, spaceAfter=8))]
    rule_w = CONTENT_W - 30 - 80
    for prefix, title in GROUPS:
        rows = [r for r in d["checklist"] if str(r.get("id", "")).startswith(prefix)]
        if not rows:
            continue
        data = [[Paragraph(title.upper(), S_LABEL), "", ""]]
        ts = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("SPAN", (0, 0), (-1, 0)), ("ALIGN", (2, 1), (2, -1), "RIGHT"),
              ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
              ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]
        for r in rows:
            txt = clean(r.get("rule", ""))
            if r.get("note"):
                txt += f"<br/><font size='7.5' color='{hexstr(MUTED)}'>{clean(r['note'])}</font>"
            data.append([Paragraph(clean(r.get("id")), style(8, color=MUTED)), Paragraph(txt, style(9)), ResultPill(r["result"])])
            k = len(data) - 1
            ts.append(("BACKGROUND", (0, k), (-1, k), PANEL))
            ts.append(("LINEABOVE", (0, k), (-1, k), 0.6, BG))
            if r["result"] == "fail" and r["box"] is not None and d["screens"]:
                sc = d["screens"][r["screen"]]
                shot = Shot(sc["img"], r["box"], 150, f"Example: {sc['label']}" if sc["label"] else "Example", max_w=320)
                data.append(["", shot, ""])
                k = len(data) - 1
                ts += [("SPAN", (1, k), (2, k)), ("BACKGROUND", (0, k), (-1, k), PANEL),
                       ("TOPPADDING", (0, k), (-1, k), 0), ("BOTTOMPADDING", (0, k), (-1, k), 10)]
        t = Table(data, colWidths=[30, rule_w, 80], hAlign="LEFT")
        t.setStyle(TableStyle(ts))
        story += [t, Spacer(1, 10)]

    story += [Spacer(1, 10), KeepTogether([CTA(), Spacer(1, 10),
              Paragraph("Audited with the Stroom UX/UI Audit skill. Scores are a designer's judgement from what's visible, not a full accessibility test.", S_SMALL_MUTED)])]
    doc.build(story)


def main():
    ap = argparse.ArgumentParser(description="Render a Stroom UX/UI audit as a designed PDF.")
    ap.add_argument("json", help="audit data (see this file's docstring)")
    ap.add_argument("--out", default="ux-ui-audit-report.pdf", help="output PDF path")
    args = ap.parse_args()
    with open(args.json, encoding="utf-8") as f:
        report = json.load(f)
    data, warnings = prepare(report, os.path.dirname(os.path.abspath(args.json)))
    build(data, args.out)
    for msg in warnings:
        print(f"warning: {msg}", file=sys.stderr)
    print(f"Wrote {args.out} ({os.path.getsize(args.out) // 1024} KB, {len(data['issues'])} issues, {len(data['checklist'])} checklist rules)")


if __name__ == "__main__":
    main()
