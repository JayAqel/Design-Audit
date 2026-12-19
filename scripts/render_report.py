#!/usr/bin/env python3
"""
Render a Stroom UX/UI audit as a designed PDF.

    python scripts/render_report.py audit.json --out ux-ui-audit-report.pdf

Needs reportlab and Pillow (pip install reportlab pillow). Fonts (Inter) and the Stroom logo are
bundled in ../assets. Paths in "screens" are relative to the JSON file.

audit.json:
{
  "screen_type": "Website · 4 pages",
  "audited": "example.com — Homepage, Pricing, Signup, Contact (desktop + mobile)",
  "date": "13 Oct 2026",                                   # optional
  "overall_score": 68,
  "context": "What the business/product is and who it's for, in a line.",  # optional
  "summary": "Two sentences: biggest strength, biggest opportunity.",
  "ux_lenses": [{"id": "usability", "score": 70, "note": "One line."}, ...],      # all four ids
  "ui_categories": [{"id": "contrast", "score": 55, "note": "One line."}, ...],   # all six ids
  "issues": [{"title": "...", "severity": "high", "category": "contrast",
              "element": "...", "problem": "...", "why": "...", "fix": "...",
              "screen": 0, "box": [x1, y1, x2, y2]}, ...],                       # box in that image's pixels, or null
  "strengths": [{"title": "...", "detail": "..."}, ...],
  "checklist": [{"id": "C1", "rule": "Body text contrast ≥ 4.5:1", "result": "fail", "note": "optional"}, ...],
  "screens": [{"label": "Homepage · Phone", "image": "screen.png", "clean": ["Footer", "Partners"]}]
}
"category" on an issue may be a UI id (contrast/hierarchy/spacing/typography/touch_targets/consistency)
or a UX lens id (usability/accessibility/trust/conversion) — both render the same way.
Problems in the data are printed as warnings and fixed where it's safe.
"""
import argparse
import io
import json
import math
import os
import re
import sys
from xml.sax.saxutils import escape

try:
    from PIL import Image
    from reportlab.lib.colors import Color, HexColor, white
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import BaseDocTemplate, Flowable, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle
except ImportError as e:  # pragma: no cover
    sys.exit(f"Missing dependency ({e.name}). Install with: pip install reportlab pillow")

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))

# ---------- Stroom design tokens, from the current Stroom Brand Kit (04-Colours) ----------
# Ground is Dark Grey (#262626) — the brand's defined dark ground; the guidelines are explicit
# that it's never pure black. Stroom Blue is the brand's lead colour, but it's a deep, saturated
# blue meant to sit as a solid fill with white text on it (buttons, billboards) — on its own it's
# far too dark to read as a mark against a dark ground (1.6:1), so a lighter tint of the same hue
# does that job instead (BRAND_INK, 6.1:1 on Dark Grey — WCAG AA for body text).
BG = HexColor("#262626")       # Dark Grey — ground
PANEL = HexColor("#2F2F2F")    # card surface (derived: ~4% Paper over Dark Grey)
SUBTLE = HexColor("#373737")   # section surface (derived: ~8% Paper over Dark Grey)
INSET = HexColor("#1C1C1C")    # recessed surface (derived, a touch darker than ground)
FG = HexColor("#FFFFFF")       # Paper — primary text on dark grounds
MUTED = HexColor("#A0A0A0")    # secondary text (derived neutral; not itself a brand swatch)
LINE = HexColor("#444444")     # hairline borders (derived: ~14% Paper over Dark Grey)

BRAND = HexColor("#1500E8")        # Stroom Blue — lead colour; solid panel/button fills, white text on top
BRAND_DARK = HexColor("#0A0074")   # Stroom Blue, darkened — CTA gradient depth (derived)
BRAND_INK = HexColor("#A199F6")    # Stroom Blue tint — the visible accent on dark surfaces: rings,
                                    # bars, badges, borders, fix labels (6.1:1 on Dark Grey)
BRAND_SOFT = HexColor("#242141")   # ~14% Stroom Blue over Dark Grey, for soft pills/badges

# Alerts-only Red is a brand swatch, but at 3.4:1 it's too dark for small label text on a tinted
# background, so a lighter tint of the same hue is used for text while the swatch itself still
# does the background/graphical work (same pattern as BRAND/BRAND_INK above).
_RED = HexColor("#FF2A1F")         # Alerts only (brand swatch)
_RED_TEXT = HexColor("#FF7F79")    # lighter Red tint, for text on a Red-tinted background
_YELLOW = HexColor("#E8D600")      # "Why like this?" series (brand swatch) — bright enough as-is
INK = HexColor("#111111")          # Text and shapes (brand swatch) — dark text on bright swatches
# Cyan (#00CFFF), Orange (#FFAB00) and Green (#00E85C, "modules only") are the kit's remaining
# swatches; this report doesn't need them as status colours, so they aren't used here.

HIGH, HIGH_BG = _RED_TEXT, HexColor("#4D2725")   # derived: ~18% Red over Dark Grey
MED, MED_BG = _YELLOW, HexColor("#49461F")        # derived: ~18% Yellow over Dark Grey
LOW, LOW_BG = MUTED, HexColor("#2C2C2B")

UX_CATS = [("usability", "Usability & Navigation"), ("accessibility", "Accessibility & Inclusivity"),
           ("trust", "Trust & Credibility"), ("conversion", "Conversion & Alignment")]
UI_CATS = [("contrast", "Contrast & readability"), ("hierarchy", "Visual hierarchy"), ("spacing", "Spacing & alignment"),
           ("typography", "Typography"), ("touch_targets", "Touch targets"), ("consistency", "Consistency & clarity")]
CAT_LABEL = dict(UX_CATS + UI_CATS)
GROUPS = [("C", "Contrast & readability"), ("H", "Visual hierarchy"), ("S", "Spacing & alignment"),
          ("T", "Typography"), ("P", "Touch targets"), ("K", "Consistency & clarity")]
RULE_IDS = [f"{g}{n}" for g, count in (("C", 5), ("H", 4), ("S", 4), ("T", 4), ("P", 4), ("K", 4)) for n in range(1, count + 1)]
SEV = {"high": ("High", HIGH, HIGH_BG), "medium": ("Medium", MED, MED_BG), "low": ("Low", LOW, LOW_BG)}
SEV_ORDER = {"high": 0, "medium": 1, "low": 2}
RESULT = {"pass": ("✓ Pass", BRAND_INK, BRAND_SOFT), "fail": ("✗ Fail", HIGH, HIGH_BG), "na": ("– Can't tell", MUTED, LOW_BG)}

PAGE_W, PAGE_H = A4
MARGIN = 36
CONTENT_W = PAGE_W - 2 * MARGIN

# ---------- fonts ----------
FONT_FILES = {"Inter": "Inter-Regular.ttf", "Inter-SemiBold": "Inter-SemiBold.ttf", "Inter-Bold": "Inter-Bold.ttf"}
for name, file in FONT_FILES.items():
    pdfmetrics.registerFont(TTFont(name, os.path.join(ASSETS, "fonts", file)))
pdfmetrics.registerFontFamily("Inter", normal="Inter", bold="Inter-Bold", italic="Inter", boldItalic="Inter-Bold")
GLYPHS = set(pdfmetrics.getFont("Inter").face.charToGlyph)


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
S_FIX_LABEL = style(7.5, "Inter-SemiBold", BRAND_INK)
S_H2 = style(12.5, "Inter-SemiBold", leading=16)
S_H3 = style(11, "Inter-SemiBold", leading=14)


def verdict(score):
    return "Excellent" if score >= 85 else "Solid" if score >= 70 else "Needs polish" if score >= 55 else "Needs work" if score >= 40 else "Needs a rethink"


def round_rect(c, x, y, w, h, r, fill, stroke=None):
    c.saveState()
    c.setFillColor(fill)
    if stroke is not None:
        c.setStrokeColor(stroke)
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


# ---------- flowables ----------
class Header(Flowable):
    def __init__(self, data):
        super().__init__()
        self.data = data

    def wrap(self, aw, ah):
        return aw, 28

    def draw(self):
        c = self.canv
        c.drawImage(os.path.join(ASSETS, "stroom-mark.png"), 0, 2, 24, 24, mask="auto")
        c.setFillColor(FG)
        c.setFont("Inter-Bold", 15)
        c.drawString(31, 9, "Stroom")
        c.linkURL("https://stroomstudio.com", (0, 0, 90, 28), relative=1)
        label = "UX/UI Audit" + (f" · {self.data['date']}" if self.data.get("date") else "")
        w = pdfmetrics.stringWidth(label, "Inter-SemiBold", 8) + 16
        pill(c, CONTENT_W - w, 14, label, FG, SUBTLE, size=8, pad=8, h=18)


class Panel(Flowable):
    """Rounded panel that lays out a list of (flowable, gap_after) children."""

    def __init__(self, children, pad=16, fill=PANEL, radius=16):
        super().__init__()
        self.children, self.pad, self.fill, self.radius = children, pad, fill, radius

    def wrap(self, aw, ah):
        self.inner_w = aw - 2 * self.pad
        self.heights = [f.wrap(self.inner_w, 10_000)[1] for f, _ in self.children]
        self.h = sum(self.heights) + sum(g for _, g in self.children) + 2 * self.pad
        self.width = aw
        return aw, self.h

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
        c.setStrokeColor(Color(1, 1, 1, alpha=0.1))
        c.circle(cx, cy, r, stroke=1, fill=0)
        c.setStrokeColor(BRAND_INK)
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
                round_rect(c, x, y - 19, self.col_w, 5, 2.5, INSET)
                if cat["score"]:
                    round_rect(c, x, y - 19, max(5, self.col_w * cat["score"] / 100), 5, 2.5, BRAND_INK)
                if note:
                    nh = para_height(note, self.col_w)
                    note.drawOn(c, x, y - 25 - nh)
            y -= rh + 12


GUTTER = 24  # margin strips either side of the screen that hold the issue numbers


class ScreenSlice(Flowable):
    """One horizontal slice of an audited screen. Issue numbers sit in a gutter beside the screen (left or
    right, whichever side the element is on), joined to their boxes by a short line, so they never cover
    the design itself."""

    def __init__(self, image, top, bottom, scale, issues):
        super().__init__()
        self.image, self.top, self.bottom, self.scale, self.issues = image, top, bottom, scale, issues
        self.img_w = image.width * scale
        self.w = self.img_w + 2 * GUTTER
        self.h = (bottom - top) * scale

    def wrap(self, aw, ah):
        return self.w, self.h

    def to_page_y(self, y):
        return self.h - (y - self.top) * self.scale

    def draw(self):
        c = self.canv
        crop = self.image.crop((0, self.top, self.image.width, self.bottom)).convert("RGB")
        # High-quality JPEG keeps text crisp while keeping the PDF small enough to email.
        buf = io.BytesIO()
        crop.save(buf, "JPEG", quality=88, optimize=True)
        buf.seek(0)
        c.saveState()
        path = c.beginPath()
        path.roundRect(GUTTER, 0, self.img_w, self.h, 8)
        c.clipPath(path, stroke=0)
        c.drawImage(ImageReader(buf), GUTTER, 0, self.img_w, self.h)
        c.restoreState()

        badges = []
        for n, box in self.issues:
            x1, y1, x2, y2 = box
            if y2 <= self.top or y1 >= self.bottom:
                continue
            sy1, sy2 = max(y1, self.top), min(y2, self.bottom)
            bx, bw = GUTTER + x1 * self.scale, (x2 - x1) * self.scale
            by_top, by_bot = self.to_page_y(sy1), self.to_page_y(sy2)
            c.saveState()
            c.setFillColor(Color(0.631, 0.600, 0.965, alpha=0.12))
            c.setStrokeColor(BRAND_INK)
            c.setLineWidth(1.6)
            c.roundRect(bx, by_bot, bw, by_top - by_bot, 4, stroke=1, fill=1)
            c.restoreState()
            if self.top <= y1 < self.bottom:  # number goes where the box starts
                target_y = by_top - min(10, (by_top - by_bot) / 2)
                right = (x1 + x2) / 2 > self.image.width / 2
                badges.append([target_y, target_y, bx + bw if right else bx, n, right])

        # Stack each side's badges so they never overlap, keeping each as close as possible to its box.
        for side in (False, True):
            column = sorted((b for b in badges if b[4] == side), key=lambda b: -b[0])
            for i, b in enumerate(column):
                b[1] = min(b[1], self.h - 9)
                if i and column[i - 1][1] - b[1] < 19:
                    b[1] = column[i - 1][1] - 19
                b[1] = max(b[1], 9)
        for target_y, y, edge_x, n, right in badges:
            cx = self.w - 9 if right else 9
            c.saveState()
            c.setStrokeColor(BRAND_INK)
            c.setLineWidth(0.9)
            c.line(cx - 9 if right else cx + 9, y, edge_x, target_y)
            c.restoreState()
            c.setFillColor(BRAND_INK)
            c.circle(cx, y, 9, stroke=0, fill=1)
            c.setFillColor(BG)
            c.setFont("Inter-Bold", 8.5)
            c.drawCentredString(cx, y - 3, str(n))


class IssueKey(Flowable):
    """Numbered list of the issues marked on a screen, shown beside it in the PDF."""

    def __init__(self, items, width):
        super().__init__()
        self.items, self.w = items, width

    def wrap(self, aw, ah):
        self.paras = [Paragraph(f"<b>{clean(iss['title'])}</b><br/><font size='7.5' color='{SEV[iss['severity']][1].hexval().replace('0x', '#')}'>"
                                f"{SEV[iss['severity']][0]}</font>", style(9, leading=12.5)) for _, iss in self.items]
        self.hs = [para_height(p, self.w - 26) for p in self.paras]
        self.h = sum(self.hs) + 10 * max(0, len(self.hs) - 1)
        return self.w, self.h

    def draw(self):
        c = self.canv
        y = self.h
        for (n, _), p, h in zip(self.items, self.paras, self.hs):
            c.setFillColor(BRAND_INK)
            c.circle(9, y - 8, 9, stroke=0, fill=1)
            c.setFillColor(BG)
            c.setFont("Inter-Bold", 8.5)
            c.drawCentredString(9, y - 11, str(n))
            p.drawOn(c, 26, y - h)
            y -= h + 10


def cut_points(height, slice_px, boxes):
    """Split a tall screen into slices, moving each cut up so it doesn't run through an issue box."""
    cuts, top = [], 0
    while top < height:
        bottom = min(height, top + slice_px)
        if bottom < height:
            for _ in range(len(boxes)):
                crossing = [b for b in boxes if b[1] < bottom < b[3]]
                if not crossing:
                    break
                candidate = min(b[1] for b in crossing) - 6
                if candidate - top < slice_px * 0.5:  # don't make slices too short; accept the split
                    break
                bottom = candidate
        cuts.append((top, bottom))
        top = bottom
    return cuts


def screen_flowables(screen, issues, max_h):
    """Lays a screen out on the page: phones in up to two columns, wide screens full width, tall ones sliced."""
    img = screen["img"]
    portrait = img.height > img.width * 1.15
    col_w = (CONTENT_W - 32 - 16) / 2 if portrait else CONTENT_W - 32
    scale = min((col_w - 2 * GUTTER) / img.width, 1.6)
    slice_px = int(max_h / scale)
    marks = [(i + 1, iss["box"]) for i, iss in issues]
    slices = [ScreenSlice(img, top, bottom, scale, marks) for top, bottom in cut_points(img.height, slice_px, [b for _, b in marks])]
    out = []
    caption = f"{screen['label']} · " if screen["label"] else ""
    caption += "numbers match the issues below"
    if screen.get("clean"):
        caption += f" · also reviewed, no issues: {', '.join(screen['clean'])}"
    step = 2 if portrait else 1
    for k in range(0, len(slices), step):
        group = slices[k:k + step]
        if portrait and len(slices) == 1:  # fill the empty column with a key to the numbers
            group = group + [IssueKey([(i + 1, iss) for i, iss in issues], col_w)]
        row = Table([group], colWidths=[col_w + (16 if portrait else 0)] * len(group), hAlign="LEFT")
        row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                 ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
                                 ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        children = [(row, 8)]
        if k == 0:
            children.insert(0, (Paragraph(clean(caption), S_SMALL_MUTED), 8))
        out.append(Panel(children, pad=16))
        out.append(Spacer(1, 12))
    return out


class IssueCard(Flowable):
    def __init__(self, n, issue):
        super().__init__()
        self.n, self.issue = n, issue

    def wrap(self, aw, ah):
        pad, inner = 14, aw - 28
        self.title = Paragraph(clean(self.issue["title"]), S_H3)
        self.title_w = inner - 30
        self.rows = []
        for label, key in (("WHERE", "element"), ("WHAT'S WRONG", "problem"), ("WHY IT MATTERS", "why")):
            self.rows.append((Paragraph(label, S_LABEL), Paragraph(clean(self.issue.get(key, "")), S_BODY)))
        self.fix = (Paragraph("FIX", S_FIX_LABEL), Paragraph(clean(self.issue.get("fix", "")), S_BODY))
        self.title_h = para_height(self.title, self.title_w)
        self.row_h = [para_height(l, inner) + 2 + para_height(t, inner) for l, t in self.rows]
        self.fix_h = para_height(self.fix[0], inner - 20) + 2 + para_height(self.fix[1], inner - 20) + 20
        self.h = pad + max(22, self.title_h + 20) + 10 + sum(h + 8 for h in self.row_h) + self.fix_h + pad
        self.inner = inner
        self.width = aw
        return aw, self.h

    def draw(self):
        c = self.canv
        round_rect(c, 0, 0, self.width, self.h, 14, PANEL)
        top = self.h - 14
        c.setFillColor(BRAND_INK)
        c.circle(14 + 11, top - 11, 11, stroke=0, fill=1)
        c.setFillColor(BG)
        c.setFont("Inter-Bold", 10)
        c.drawCentredString(25, top - 14.5, str(self.n))
        self.title.drawOn(c, 44, top - self.title_h)
        label, fg, bg = SEV[self.issue["severity"]]
        meta_y = top - self.title_h - 10
        w = pill(c, 44, meta_y, label, fg, bg)
        c.setFillColor(MUTED)
        c.setFont("Inter", 8)
        c.drawString(44 + w + 8, meta_y - 3, CAT_LABEL.get(self.issue.get("category"), ""))
        y = top - max(22, self.title_h + 20) - 10
        for (lab, txt), rh in zip(self.rows, self.row_h):
            lh = para_height(lab, self.inner)
            lab.drawOn(c, 14, y - lh)
            th = para_height(txt, self.inner)
            txt.drawOn(c, 14, y - lh - 2 - th)
            y -= rh + 8
        round_rect(c, 14, y - self.fix_h, self.inner, self.fix_h, 10, INSET)
        lab, txt = self.fix
        lh = para_height(lab, self.inner - 20)
        lab.drawOn(c, 24, y - 10 - lh)
        txt.drawOn(c, 24, y - 10 - lh - 2 - para_height(txt, self.inner - 20))


class Strengths(Flowable):
    def __init__(self, strengths):
        super().__init__()
        self.items = strengths

    def wrap(self, aw, ah):
        self.inner = aw - 30
        self.paras = [Paragraph(f"<b>{clean(s['title'])}</b><br/><font color='#A0A0A0'>{clean(s['detail'])}</font>", S_BODY) for s in self.items]
        self.hs = [para_height(p, self.inner) for p in self.paras]
        self.h = sum(self.hs) + 10 * (len(self.hs) - 1)
        return aw, self.h

    def draw(self):
        c = self.canv
        y = self.h
        for p, h in zip(self.paras, self.hs):
            c.setFillColor(BRAND_SOFT)
            c.circle(9, y - 9, 9, stroke=0, fill=1)
            c.setFillColor(BRAND_INK)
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
    def wrap(self, aw, ah):
        self.aw = aw
        self.p = Paragraph("Stroom Studio's designers review the whole product, test with real users and hand you a prioritised "
                            "plan your team can ship. Clients addressing issues like these typically see 87% higher sales and "
                            "83% higher engagement.",
                            style(10, color=Color(1, 1, 1, alpha=0.85), leading=15))
        self.ph = para_height(self.p, aw - 48)
        self.h = 24 + 24 + 10 + self.ph + 16 + 30 + 24
        return aw, self.h

    def draw(self):
        c = self.canv
        c.saveState()
        path = c.beginPath()
        path.roundRect(0, 0, self.aw, self.h, 18)
        c.clipPath(path, stroke=0)
        c.setFillColor(BRAND_DARK)
        c.rect(0, 0, self.aw, self.h, stroke=0, fill=1)
        c.radialGradient(self.aw, self.h, self.aw * 0.6, [BRAND, BRAND_DARK], extend=False)
        c.radialGradient(0, 0, self.aw * 0.4, [HexColor("#050048"), BRAND_DARK], extend=False)
        c.restoreState()
        y = self.h - 24
        c.setFillColor(white)
        c.setFont("Inter-Bold", 17)
        c.drawString(24, y - 17, "Want a deeper audit from a human?")
        y -= 24 + 10
        self.p.drawOn(c, 24, y - self.ph)
        y -= self.ph + 16
        x = 24
        for text, url, fill, color in (("Book Stroom Studio  ↗", "https://stroomstudio.com", white, BG),
                                       ("Follow @stroomstudios", "https://instagram.com/stroomstudios", Color(1, 1, 1, alpha=0.16), white)):
            w = pdfmetrics.stringWidth(text, "Inter-SemiBold", 9.5) + 28
            round_rect(c, x, y - 30, w, 30, 15, fill)
            c.setFillColor(color)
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


def prepare(report, base_dir):
    w = []
    d = dict(report)
    d["overall_score"] = clamp(report.get("overall_score"), w, "overall_score")
    d["context"] = report.get("context", "")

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
        w.append("no screens given; the PDF will have no annotated screen")
    d["screens"] = screens

    issues = []
    for i, iss in enumerate(report.get("issues", [])):
        iss = dict(iss)
        if iss.get("severity") not in SEV:
            w.append(f"issue {i + 1}: severity {iss.get('severity')!r} → medium")
            iss["severity"] = "medium"
        si = iss.get("screen") or 0
        if screens and not 0 <= si < len(screens):
            w.append(f"issue {i + 1}: screen {si} doesn't exist → 0")
            si = 0
        iss["screen"] = si
        box = iss.get("box")
        if box is not None and screens:
            img = screens[si]["img"]
            if not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) for v in box)):
                w.append(f"issue {i + 1}: box {box!r} isn't [x1, y1, x2, y2]; dropped")
                box = None
            else:
                x1, x2 = sorted((max(0, min(img.width, box[0])), max(0, min(img.width, box[2]))))
                y1, y2 = sorted((max(0, min(img.height, box[1])), max(0, min(img.height, box[3]))))
                if x2 - x1 < 4 or y2 - y1 < 4:
                    w.append(f"issue {i + 1}: box is empty inside the {img.width}×{img.height} image; dropped")
                    box = None
                else:
                    if [x1, y1, x2, y2] != list(box):
                        w.append(f"issue {i + 1}: box clipped to the {img.width}×{img.height} image")
                    box = [x1, y1, x2, y2]
        iss["box"] = box
        issues.append(iss)
    issues.sort(key=lambda x: SEV_ORDER[x["severity"]])
    ceiling = max(8, 6 * max(1, len(screens)))
    if not 4 <= len(issues) <= ceiling:
        w.append(f"{len(issues)} issues for {len(screens)} screen(s) (expected roughly 4–{ceiling})")
    d["issues"] = issues

    rows, seen = [], set()
    for r in report.get("checklist", []):
        r = dict(r)
        res = str(r.get("result", "")).strip().lower()
        r["result"] = res if res in RESULT else "na"
        seen.add(r.get("id"))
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
              Panel([(Paragraph("Interface (UI)", S_H2), 12), (CategoryGrid(d["ui_categories"]), 0)], pad=18), Spacer(1, 18)]

    frame_h = PAGE_H - 2 * MARGIN - 6
    for si, screen in enumerate(d["screens"]):
        marked = [(i, iss) for i, iss in enumerate(d["issues"]) if iss["screen"] == si and iss["box"]]
        story += screen_flowables(screen, marked, frame_h - 70)

    n = len(d["issues"])
    story += [Paragraph(f"{n} {'thing' if n == 1 else 'things'} to fix", style(15, "Inter-SemiBold", leading=19, keepWithNext=1, spaceAfter=10))]
    for i, iss in enumerate(d["issues"]):
        story += [IssueCard(i + 1, iss), Spacer(1, 10)]

    if d.get("strengths"):
        story += [Spacer(1, 8), Panel([(Paragraph("What's working", S_H2), 12), (Strengths(d["strengths"]), 0)], pad=18), Spacer(1, 18)]

    tally = {k: sum(1 for r in d["checklist"] if r["result"] == k) for k in RESULT}
    story += [Paragraph("The full UI checklist · 25 rules", style(15, "Inter-SemiBold", leading=19, keepWithNext=1, spaceAfter=4)),
              Paragraph(f"<font color='#A199F6'>{tally['pass']} passed</font>  ·  <font color='#FF7F79'>{tally['fail']} failed</font>  ·  "
                        f"<font color='#A0A0A0'>{tally['na']} can't tell</font>", style(9, "Inter-SemiBold", keepWithNext=1, spaceAfter=8))]
    for prefix, title in GROUPS:
        rows = [r for r in d["checklist"] if str(r.get("id", "")).startswith(prefix)]
        if not rows:
            continue
        data = [[Paragraph(title.upper(), S_LABEL), "", ""]]
        for r in rows:
            txt = clean(r.get("rule", ""))
            if r.get("note"):
                txt += f"<br/><font size='7.5' color='#A0A0A0'>{clean(r['note'])}</font>"
            data.append([Paragraph(clean(r.get("id")), style(8, color=MUTED)), Paragraph(txt, style(9)), ResultPill(r["result"])])
        t = Table(data, colWidths=[30, CONTENT_W - 30 - 80, 80], hAlign="LEFT")
        ts = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("SPAN", (0, 0), (-1, 0)), ("ALIGN", (2, 1), (2, -1), "RIGHT"),
              ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
              ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
        for k in range(1, len(data)):
            if k % 2:
                ts.append(("BACKGROUND", (0, k), (-1, k), PANEL))
        t.setStyle(TableStyle(ts))
        story += [t, Spacer(1, 10)]

    story += [Spacer(1, 10), CTA(), Spacer(1, 10),
              Paragraph("Audited with the Stroom UX/UI Audit skill. Scores are a designer's judgement from what's visible, not a full accessibility test.", S_SMALL_MUTED)]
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
