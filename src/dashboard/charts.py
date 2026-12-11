"""
Small chart widgets drawn with QPainter (no extra dependencies):
  • DonutChart   – share of rows per status, with a legend of counts
  • StackedBars  – one horizontal bar per group (System, Assignee…), split by status
  • DayColumns   – rows per day (e.g. runs), split by status

Every mark shows a tooltip on hover and emits `picked` when clicked, which the
app uses to jump to the matching rows in the table.
"""

import contextlib, html, math
from collections import Counter

from PyQt5.QtWidgets import QWidget, QToolTip, QSizePolicy
from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal, QSize
from PyQt5.QtGui import QPainter, QColor, QPen, QPainterPath, QFont, QFontMetrics

from ui import motion

SURFACE = "#FFFFFF"
INK, INK2, MUTED, GRID = "#1D1D1F", "#424245", "#8E8E93", "#E8E8ED"
HOVER, TRACK = "#F2F2F7", "#E5E5EA"           # hovered legend row; the empty part of a mini bar

_LIGHT = dict(SURFACE="#FFFFFF", INK="#1A1A18", INK2="#52514E", MUTED="#8A8984", GRID="#EAE8E3",
              HOVER="#F4F3EF", TRACK="#E7E5E0")
_DARK = dict(SURFACE="#1C1C1E", INK="#F5F5F7", INK2="#D1D1D6", MUTED="#8E8E93", GRID="#38383A",
             HOVER="#2C2C2E", TRACK="#38383A")

def set_theme(dark):
    """Chart text, gridlines and backgrounds for the app's light or dark look.
    (Exports always draw their charts light: see export_report.)"""
    globals().update(_DARK if dark else _LIGHT)

def is_dark():
    return SURFACE == _DARK["SURFACE"]

# Status colors: meaning first (done / blocked / in progress…), then a fixed
# categorical order for anything the keywords don't recognise.
GOOD, CRITICAL, SERIOUS, WARNING = "#0CA30C", "#D03B3B", "#EC835A", "#FAB219"
PROGRESS, REVIEW, QA = "#2A78D6", "#0E8FB3", "#E87BA4"
BLOCKED = "#6A1B9A"           # deep purple: serious, but red is kept for errors
PENDING, DEFERRED = "#C9C8C2", "#7A7974"
# Colors for categories (workflows, reasons, subsystems, unrecognised statuses).
# Reserved for statuses and never used here: green (finished), red (errors) and
# the Blocked purple. Neighbours stay distinct for normal and red-green
# colorblind vision (OKLab ΔE ≥ 23 as seen with deuteranopia/protanopia); every
# color is ≥ 15 from error red and from green.
CATEGORICAL = ["#2A78D6", "#39D4E5", "#1C5672", "#8C9EFF", "#F28E2B", "#C77DD8", "#5D4037", "#E87BA4",
               "#1F3A68", "#C8A27C"]

# (keywords, class, color) — checked in order, so "no results" wins over "results"
_RULES = [
    (("won't", "wont"),                                             "done",     GOOD),      # Won't Do / Won't Fix: closed
    (("error", "fail", "broken"),                                   "blocked",  CRITICAL),  # red: errors only
    (("block",),                                                    "blocked",  BLOCKED),
    (("cancel", "abort"),                                          "cancelled", SERIOUS),
    (("no result", "warn", "partial", "flaky"),                     "warning",  WARNING),
    (("defer", "next release", "descoped"),                         "deferred", DEFERRED),
    (("not started", "not run", "to do", "todo", "created", "backlog", "open", "new", "pending"),
                                                                    "pending",  PENDING),
    (("review",),                                                   "active",   REVIEW),
    (("qa", "verif", "testing"),                                    "active",   QA),
    (("progress", "running", "active", "started"),                  "active",   PROGRESS),
    (("complete", "done", "pass", "closed", "resolved", "result", "fixed", "shipped"),
                                                                    "done",     GOOD),
]
CLASS_ORDER = ["done", "active", "warning", "blocked", "cancelled", "pending", "deferred", "other"]


DONE = {}           # {status value (lower case): True/False}: the admin's "counts as done" choices

def set_done(done):
    DONE.clear()
    DONE.update(done or {})

def classify_by_words(value):
    """"done", "active", "blocked", … for a status value, from its words alone."""
    v = (value or "").strip().lower()
    if not v:
        return "pending"
    for words, cls, _ in _RULES:
        if any(w in v for w in words):
            return cls
    return "other"

def classify(value):
    """"done", "active", "blocked", … for a status value: by keyword, unless the admin
    said whether it counts as done."""
    v = (value or "").strip().lower()
    cls = classify_by_words(v)
    if v in DONE:
        if DONE[v]:
            return "done"
        if cls == "done":
            return "other"
    return cls


OVERRIDES = {}      # {status value (lower case): color}, chosen by the admin in the app

def set_overrides(colors):
    OVERRIDES.clear()
    OVERRIDES.update(colors or {})


# A card's own colours (✎ Edit → Colours…), layered over OVERRIDES while that card draws.
# Same keys as OVERRIDES. A card without any keeps the sheet-wide colours.
CARD = {}
_RECORD = None      # while set: {key: (label, section, colour without the card's own)} of what got coloured

@contextlib.contextmanager
def card_colors(colors, record=None):
    """Draw with a card's colours; with `record` (a dict), also note every value coloured."""
    global _RECORD
    old, old_rec = dict(CARD), _RECORD
    CARD.clear()
    CARD.update(colors or {})
    _RECORD = record
    try:
        yield
    finally:
        CARD.clear()
        CARD.update(old)
        _RECORD = old_rec

def _override(key):
    return CARD.get(key) or OVERRIDES.get(key)

def _note(key, label, section, color):
    if _RECORD is not None and key not in _RECORD:
        _RECORD[key] = (label, section, color)


# One color per subsystem and per category value, the same on every card, tab
# and export. The order comes from the dropdown options across the whole sheet.
SUBSYSTEM_ORDER = []          # e.g. ["CC", "Drawer", "Gantry", "HT", "IA"]
CATEGORY_ORDER = {}           # column name (lower case) → its values in order
SUBSYSTEM_KEY = "subsystem"   # admin overrides: "subsystem:ia", "workflow type:cc12n dry"

def register(data):
    """Learn every subsystem and category value in the sheet, so colors don't
    depend on which tab or date range is on screen."""
    from data import store
    subs, cats = [], {}
    for tab in data.get("tabs", []):
        comp = store.component_column(tab)
        typed = [p for r in tab["rows"] for p in store.component_parts(comp, r["values"][comp["pos"]])] if comp else []
        for o in (comp or {}).get("options", []) + typed:
            sub = store.split_component(o)[0]
            if sub and sub not in subs:
                subs.append(sub)
        fault = store.fault_column(tab)
        for r in tab["rows"] if fault else []:
            v = r["values"][fault["pos"]].strip()
            if v and v not in subs:
                subs.append(v)
        # category colors: pie-style columns, plus any column a card layout draws as a
        # pie or count bars (so the admin can colour those too)
        from dashboard import layout as lay
        charted = set()
        try:
            for card in lay.layout_for(tab, data.get("settings"))["cards"]:
                for b in card["blocks"]:
                    if b["type"] in ("pie", "count") and b.get("colors") != "subsystem" \
                            and not (b.get("column") or "@").startswith("@"):
                        charted.add(b["column"].strip().lower())
                    by = (b.get("color_by") or "").strip().lower()
                    if b["type"] == "sql" and by and "status" not in by and b.get("colors") != "subsystem":
                        charted.add(by)                # a query chart coloured by one of the columns
        except Exception:
            pass
        for c in tab["columns"]:
            if c is fault or c in store.status_columns(tab):
                continue
            if store.wants_pie(c) or c["name"].strip().lower() in charted:
                vals = cats.setdefault(c["name"].strip().lower(), [])
                for v in list(c["options"]) + [r["values"][c["pos"]].strip() for r in tab["rows"]]:
                    for part in store.parts(c, v):
                        if part.strip() and part.strip() not in vals:
                            vals.append(part.strip())
    SUBSYSTEM_ORDER[:] = subs
    CATEGORY_ORDER.clear()
    CATEGORY_ORDER.update(cats)

def _slot(order, value):
    if value not in order:
        order.append(value)
    return CATEGORICAL[order.index(value) % len(CATEGORICAL)]

def subsystem_color(name, use_overrides=True):
    key = f"{SUBSYSTEM_KEY}:{name.strip().lower()}"
    color = (use_overrides and _override(key)) or _slot(SUBSYSTEM_ORDER, name.strip())
    if use_overrides:
        _note(key, name.strip(), "Subsystems", color)
    return color

def category_color(column, value, use_overrides=True):
    col = column.strip().lower()
    key = f"{col}:{value.strip().lower()}"
    color = (use_overrides and _override(key)) or _slot(CATEGORY_ORDER.setdefault(col, []), value.strip())
    if use_overrides:
        _note(key, value.strip(), column.strip(), color)
    return color


def status_colors(values, options=(), use_overrides=True):
    """{value: color}. The admin's choices come first. Otherwise known meanings
    get their status color, and others take the categorical slots in the
    dropdown's option order (skipping colors already on screen), so a value
    keeps its color even when filters change which values are shown."""
    colors, unknown = {}, []
    ordered = list(options) + sorted(set(values) - set(options))
    for v in ordered:
        low = (v or "").strip().lower()
        if use_overrides and _override(low):
            colors[v] = _override(low)
        elif not low:
            colors[v] = PENDING
        elif DONE.get(low):
            colors[v] = GOOD                       # the admin said it counts as done
        else:
            colors[v] = next((color for words, _, color in _RULES if any(w in low for w in words)), None)
            if colors[v] == GOOD and low in DONE:   # said not to count as done: not green
                colors[v] = None
            if colors[v] is None:
                unknown.append(v)
    taken = {c.upper() for c in colors.values() if c}
    free = [c for c in CATEGORICAL if c.upper() not in taken] or CATEGORICAL
    for i, v in enumerate(unknown):
        colors[v] = free[i % len(free)]
    if use_overrides and _RECORD is not None:
        for v in values:
            _note((v or "").strip().lower(), (v or "").strip() or "No status", "Statuses", colors.get(v))
    return colors


def status_order(values, options=()):
    """Sort statuses: by meaning (done → deferred), then dropdown order."""
    opt = {o: i for i, o in enumerate(options)}
    return sorted(values, key=lambda v: (CLASS_ORDER.index(classify(v)), opt.get(v, 99), v))


def _font(px, bold=False):
    f = QFont()
    f.setPixelSize(px)
    f.setBold(bold)
    return f


class _Grows:
    """Charts made inside motion.entrance() grow in the first time they're shown (a donut
    sweeps round, bars grow from their baseline); `_t` goes 0 → 1 on a spring."""

    def _init_grow(self):
        self._t = 0.0 if motion.entering() else 1.0
        self._delay = motion.next_delay() if self._t < 1 else 0
        self._grew = False

    def showEvent(self, e):
        super().showEvent(e)
        if self._t < 1 and not self._grew:
            self._grew = True
            motion.grow(self, self._set_t, delay=self._delay)

    def _set_t(self, t):
        self._t = t
        self.update()


class _Chart(_Grows, QWidget):
    picked = pyqtSignal(object)          # whatever the mark carries (e.g. (group, status))

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self._marks = []                 # [(QPainterPath or QRectF, tooltip, payload)]
        self._hover = None
        self._init_grow()

    def _hit(self, pos):
        for i, (shape, _, _) in enumerate(self._marks):
            if shape.contains(QPointF(pos)):
                return i
        return None

    def mouseMoveEvent(self, e):
        i = self._hit(e.pos())
        if i != self._hover:
            self._hover = i
            self.update()
        if i is None:
            QToolTip.hideText()
            self.setCursor(Qt.ArrowCursor)
        else:
            QToolTip.showText(e.globalPos(), self._marks[i][1], self)
            self.setCursor(Qt.PointingHandCursor)

    def leaveEvent(self, e):
        self._hover = None
        self.update()

    def mousePressEvent(self, e):
        i = self._hit(e.pos())
        if i is not None and e.button() == Qt.LeftButton:
            self.picked.emit(self._marks[i][2])

    def _empty(self, p, text="Nothing to show yet"):
        p.setPen(QColor(MUTED))
        p.setFont(_font(12))
        p.drawText(self.rect(), Qt.AlignCenter, text)


class DonutChart(_Chart):
    """slices: [(label, count, color)] — the legend lists every slice with its count."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.slices, self.center, self.note = [], ("", ""), ""
        self.setMinimumHeight(170)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)

    def set_data(self, slices, center=("", ""), note=""):
        """note: shown beside an empty ring when there's nothing to count, so the chart keeps
        its place (and its size) in a row of pies."""
        self.slices = sorted((s for s in slices if s[1] > 0), key=lambda s: -s[1])   # most first
        self.center, self.note = center, note
        self.setFixedHeight(max(170, 24 * len(self.slices) + 30))
        fm, bold = QFontMetrics(_font(12)), QFontMetrics(_font(12, bold=True))
        label_w = max((bold.horizontalAdvance(l or "No status") for l, _, _ in self.slices), default=80)
        count_w = max((fm.horizontalAdvance(f"{n}  ·  100%") for _, n, _ in self.slices), default=40)
        d = min(self.height() - 20, 150)
        self.setFixedWidth(int(min(10 + d + 24 + 18 + label_w + 16 + count_w + 14, 560)))
        self.update()

    def sizeHint(self):
        return QSize(380, self.height())

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self._marks = []
        total = sum(n for _, n, _ in self.slices)
        d = min(self.height() - 20, 150)
        ring = QRectF(10, (self.height() - d) / 2, d, d)
        hole = d * 0.62
        if not total and self.note:
            self._empty_ring(p, ring, hole)
            return
        if not total:
            self._empty(p)
            return
        start = 90.0
        # a slice and its legend row highlight together
        hv = self._hover % len(self.slices) if self._hover is not None else None
        left = 360.0 * self._t                    # while it sweeps in, only this much is drawn
        for i, (label, n, color) in enumerate(self.slices):
            span = -min(360.0 * n / total, max(left, 0.0))
            left -= 360.0 * n / total
            path = QPainterPath()
            path.arcMoveTo(ring, start)
            path.arcTo(ring, start, span)
            inner = QRectF(ring.center().x() - hole / 2, ring.center().y() - hole / 2, hole, hole)
            path.arcTo(inner, start + span, -span)
            path.closeSubpath()
            c = QColor(color)
            if hv is not None and hv != i:
                c.setAlpha(110)
            p.setPen(QPen(QColor(SURFACE), 2) if len(self.slices) > 1 else Qt.NoPen)
            p.setBrush(c)
            if span:
                p.drawPath(path)
            pct = round(100 * n / total)
            self._marks.append((path, f"<b>{label or 'No status'}</b><br>{n} of {total} ({pct}%)", label))
            start += span

        big, small = self.center
        p.setOpacity(min(1.0, self._t * 1.4))
        p.setPen(QColor(INK))
        p.setFont(_font(22, bold=True))
        mid = ring.center()
        p.drawText(QRectF(mid.x() - hole / 2, mid.y() - 20, hole, 26), Qt.AlignCenter, big)
        p.setPen(QColor(INK2))
        p.setFont(_font(11))
        p.drawText(QRectF(mid.x() - hole / 2, mid.y() + 6, hole, 16), Qt.AlignCenter, small)
        p.setOpacity(1.0)

        # legend: swatch, label, count, percent — so color is never the only cue
        x0 = ring.right() + 24
        y = (self.height() - 24 * len(self.slices)) / 2
        fm = QFontMetrics(_font(12))
        for i, (label, n, color) in enumerate(self.slices):
            row = QRectF(x0 - 6, y, self.width() - x0, 24)
            hovered = hv == i
            if hovered:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(HOVER))
                p.drawRoundedRect(row, 5, 5)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x0, y + 7, 10, 10), 2, 2)
            p.setPen(QColor(INK))
            p.setFont(_font(12, bold=hovered))
            count = f"{n}  ·  {round(100 * n / total)}%"
            cw = fm.horizontalAdvance(count) + 8
            name = fm.elidedText(label or "No status", Qt.ElideRight, int(row.width() - cw - 22))
            p.drawText(QRectF(x0 + 18, y, row.width(), 24), Qt.AlignVCenter, name)
            p.setPen(QColor(INK2))
            p.setFont(_font(12))
            p.drawText(QRectF(x0, y, row.width() - 8, 24), Qt.AlignVCenter | Qt.AlignRight, count)
            self._marks.append((row, f"<b>{label or 'No status'}</b><br>{n} of {total} — click to see them", label))
            y += 24


def _donut_empty_ring(self, p, ring, hole):
    """An empty, grey ring with the center text and the note to its right."""
    c = QColor(PENDING)
    c.setAlpha(70)
    path = QPainterPath()
    path.addEllipse(ring)
    path.addEllipse(QRectF(ring.center().x() - hole / 2, ring.center().y() - hole / 2, hole, hole))
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawPath(path)
    big, small = self.center
    mid = ring.center()
    p.setPen(QColor(MUTED))
    p.setFont(_font(22, bold=True))
    p.drawText(QRectF(mid.x() - hole / 2, mid.y() - 20, hole, 26), Qt.AlignCenter, big)
    p.setFont(_font(11))
    p.drawText(QRectF(mid.x() - hole / 2, mid.y() + 6, hole, 16), Qt.AlignCenter, small)
    p.setFont(_font(12))
    x0 = ring.right() + 24
    p.drawText(QRectF(x0, 0, self.width() - x0 - 8, self.height()),
               Qt.AlignVCenter | Qt.AlignLeft | Qt.TextWordWrap, self.note)

DonutChart._empty_ring = _donut_empty_ring


class StackedBars(_Chart):
    """groups: [(group label, [(status, count, color), …])] — one bar per group."""
    ROW = 26

    def __init__(self, parent=None):
        super().__init__(parent)
        self.groups, self.blank = [], "(blank)"
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_data(self, groups, blank="(blank)"):
        self.groups, self.blank = groups, blank
        self.setFixedHeight(max(60, self.ROW * len(groups) + 8))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self._marks = []
        if not self.groups:
            self._empty(p)
            return
        fm = QFontMetrics(_font(12))
        label_w = min(max(fm.horizontalAdvance(g or self.blank) for g, _ in self.groups) + 12,
                      int(self.width() * 0.35))
        top = max(sum(n for _, n, _ in segs) for _, segs in self.groups) or 1
        bar_w = self.width() - label_w - 40
        y = 4
        for group, segs in self.groups:
            p.setPen(QColor(INK2))
            p.setFont(_font(12))
            p.drawText(QRectF(0, y, label_w - 8, self.ROW), Qt.AlignVCenter | Qt.AlignRight,
                       fm.elidedText(group or self.blank, Qt.ElideRight, label_w - 10))
            x = label_w
            total = sum(n for _, n, _ in segs)
            for status, n, color in segs:
                if not n:
                    continue
                w = bar_w * n / top * self._t
                rect = QRectF(x, y + 6, max(w - 2, 1.5), self.ROW - 12)   # 2px gap between segments
                i = len(self._marks)
                c = QColor(color)
                if self._hover is not None and self._hover != i:
                    c.setAlpha(120)
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                p.drawRoundedRect(rect, 2, 2)
                self._marks.append((rect.adjusted(0, -4, 2, 4),
                                    f"<b>{group or self.blank}</b> · {status or 'No status'}<br>"
                                    f"{n} of {total} — click to see them", (group, status)))
                x += w
            p.setPen(QColor(INK))
            p.setFont(_font(12, bold=True))
            p.drawText(QRectF(x + 6, y, 40, self.ROW), Qt.AlignVCenter, str(total))
            y += self.ROW


class DayColumns(_Chart):
    """days: [(date, [(status, count, color), …])] — one column per day, oldest first.
    why: {(date, status): [(reason, count, color), …]} — drawn as a narrow stack inside
    that segment, so an error bar shows why those runs errored.
    versions: {date: Counter(version)} — a timeline above the columns: one span per
    version, from the first day it was run to the last (overlapping ones get a lane each)."""

    LANE = 18

    def __init__(self, parent=None):
        super().__init__(parent)
        self.days = []
        self.why = {}
        self.spans = []                 # [(version, first index, last index, runs, lane)]
        self.setFixedHeight(170)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_data(self, days, why=None, versions=None):
        self.days = days
        self.why = why or {}
        self.spans = self._spans(versions or {})
        lanes = max((sp[4] for sp in self.spans), default=-1) + 1
        self.setFixedHeight(170 + (lanes * self.LANE + 6 if lanes else 0))
        self.update()

    def _spans(self, versions):
        at = {d: k for k, (d, _) in enumerate(self.days)}
        first, last, runs = {}, {}, Counter()
        for d, counts in versions.items():
            if d not in at:
                continue
            for v, n in counts.items():
                if not v:
                    continue
                first[v] = min(first.get(v, at[d]), at[d])
                last[v] = max(last.get(v, at[d]), at[d])
                runs[v] += n
        spans, ends = [], []                       # ends[lane] = last index used in that lane
        for v in sorted(first, key=lambda v: (first[v], last[v])):
            lane = next((i for i, e in enumerate(ends) if e < first[v]), len(ends))
            if lane == len(ends):
                ends.append(-1)
            ends[lane] = last[v]
            spans.append((v, first[v], last[v], runs[v], lane))
        return spans

    def mousePressEvent(self, e):
        i = self._hit(e.pos())
        if i is not None and self._marks[i][2] is not None:
            super().mousePressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self._marks = []
        if not self.days:
            self._empty(p, "No dated rows yet")
            return
        lanes = max((sp[4] for sp in self.spans), default=-1) + 1
        band = lanes * self.LANE + 6 if lanes else 0
        left, bottom, top_pad = 28, 22, 8 + band
        h = self.height() - bottom - top_pad
        top = max(sum(n for _, n, _ in segs) for _, segs in self.days) or 1
        slot = (self.width() - left) / len(self.days)
        hover_span = None
        if self._hover is not None and self._hover < len(self.spans):
            hover_span = self.spans[self._hover]
        for v, a, b, runs, lane in self.spans:     # the version timeline
            x0, x1 = left + slot * a + 2, left + slot * (b + 1) - 2
            r = QRectF(x0, 4 + lane * self.LANE, x1 - x0, self.LANE - 4)
            lit = hover_span is None or hover_span[0] == v
            fill = QColor(PROGRESS)
            fill.setAlpha((70 if is_dark() else 40) if lit else 18)
            p.setPen(Qt.NoPen)
            p.setBrush(fill)
            p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
            p.setPen(QPen(QColor(PROGRESS), 1, Qt.DotLine))   # where it starts, down through the plot
            p.drawLine(QPointF(x0, r.bottom()), QPointF(x0, top_pad + h))
            p.setPen(QColor(INK if lit else MUTED))
            p.setFont(_font(10, QFont.DemiBold) if lit else _font(10))
            label = v.split("-")[0]
            fm = QFontMetrics(p.font())
            if fm.horizontalAdvance(label) > r.width() - 8:
                label = fm.elidedText(label, Qt.ElideRight, max(int(r.width() - 8), 0))
            p.drawText(r.adjusted(6, 0, -4, 0), Qt.AlignVCenter | Qt.AlignLeft, label)
            d0, d1 = self.days[a][0], self.days[b][0]
            when = f"{d0:%b %-d}" + (f" – {d1:%b %-d}" if b != a else "")
            self._marks.append((r, f"<b>{html.escape(v)}</b><br>{runs} run{'s' if runs != 1 else ''} · {when}", None))
        step = max(1, math.ceil(top / 4))
        # recessive gridlines + y labels
        p.setFont(_font(10))
        for v in range(0, top + 1, step):
            yy = top_pad + h - h * v / top
            p.setPen(QPen(QColor(GRID), 1))
            p.drawLine(QPointF(left, yy), QPointF(self.width(), yy))
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(0, yy - 7, left - 6, 14), Qt.AlignRight | Qt.AlignVCenter, str(v))
        col_w = min(28, slot * 0.7)
        label_every = max(1, math.ceil(46 / slot))
        for k, (day, segs) in enumerate(self.days):
            x = left + slot * k + (slot - col_w) / 2
            y = top_pad + h
            total = sum(n for _, n, _ in segs)
            for status, n, color in segs:
                if not n:
                    continue
                seg_h = h * n / top * self._t
                rect = QRectF(x, y - seg_h + 1, col_w, max(seg_h - 2, 1.5))
                i = len(self._marks)
                c = QColor(color)
                if hover_span is not None:
                    if not hover_span[1] <= k <= hover_span[2]:
                        c.setAlpha(120)
                elif self._hover is not None and self._hover != i:
                    c.setAlpha(120)
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                p.drawRoundedRect(rect, 2, 2)
                why = self.why.get((day, status))
                if why:
                    self._draw_why(p, rect, why, dim=c.alpha() < 255)
                tip = "".join(f"<br><span style='color:{rc}'>■</span> {html.escape(r)}: {k}"
                              for r, k, rc in why or ())
                self._marks.append((rect.adjusted(-3, 0, 3, 0),
                                    f"<b>{day:%a %b %-d}</b> · {status or 'No status'}<br>"
                                    f"{n} of {total} that day" + (f"<br><i>Why:</i>{tip}" if tip else ""),
                                    (day, status)))
                y -= seg_h
            if k % label_every == 0:
                p.setPen(QColor(MUTED))
                p.setFont(_font(10))
                p.drawText(QRectF(x - 20, top_pad + h + 4, col_w + 40, 16), Qt.AlignCenter,
                           f"{day.month}/{day.day}")

    @staticmethod
    def _draw_why(p, rect, why, dim=False):
        """The reasons, stacked bottom-up in a narrow strip down the middle of the segment."""
        inner = rect.adjusted(rect.width() * 0.25, 2, -rect.width() * 0.25, -2)
        if inner.height() < 2:
            return
        total = sum(k for _, k, _ in why) or 1
        y = inner.bottom()
        for _, k, color in why:
            piece = inner.height() * k / total
            c = QColor(color)
            if dim:
                c.setAlpha(120)
            p.setBrush(c)
            p.drawRoundedRect(QRectF(inner.left(), y - piece + 0.5, inner.width(), max(piece - 1, 1)), 1.5, 1.5)
            y -= piece


class MiniBar(_Grows, QWidget):
    """A thin progress bar split by status class — used on the summary cards."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.segs = []
        self.setFixedHeight(8)
        self._init_grow()

    def set_data(self, segs):
        self.segs = [s for s in segs if s[1] > 0]
        self.setToolTip("<br>".join(f"{label}: {n}" for label, n, _ in self.segs))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(TRACK))
        p.drawRoundedRect(QRectF(self.rect()), 4, 4)
        total = sum(n for _, n, _ in self.segs)
        if not total:
            return
        x = 0.0
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 4, 4)
        p.setClipPath(clip)
        for _, n, color in self.segs:
            w = self.width() * n / total * self._t
            p.setBrush(QColor(color))
            p.drawRect(QRectF(x, 0, max(w - 2, 1), self.height()))
            x += w


class ComponentTally(_Chart):
    """Counts per component, grouped by subsystem, including components with no
    runs yet. groups: [(subsystem, color, [(component label, count, value), …])].
    Laid out in columns that wrap to fit the width."""
    ROW, HEAD, COL_W, GAP = 22, 30, 230, 16

    def __init__(self, parent=None):
        super().__init__(parent)
        self.groups = []
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_data(self, groups):
        self.groups = groups
        self._relayout()
        self.update()

    def resizeEvent(self, e):
        self._relayout()
        super().resizeEvent(e)

    def _columns(self):
        return max(1, int((self.width() + self.GAP) // (self.COL_W + self.GAP)))

    def _relayout(self):
        """Place each subsystem block in the currently shortest column."""
        n = self._columns()
        heights, self._placed = [0] * n, []
        for g in self.groups:
            col = heights.index(min(heights))
            self._placed.append((g, col, heights[col]))
            heights[col] += self.HEAD + self.ROW * len(g[2]) + 14
        self.setFixedHeight(max(heights) if self.groups else 60)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self._marks = []
        if not self.groups:
            self._empty(p)
            return
        top = max((n for _, _, parts in self.groups for _, n, _ in parts), default=0) or 1
        fm = QFontMetrics(_font(12))
        for (sub, color, parts), col, y in self._placed:
            x = col * (self.COL_W + self.GAP)
            total = sum(n for _, n, _ in parts)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x, y + 9, 10, 10), 2, 2)
            p.setPen(QColor(INK))
            p.setFont(_font(13, bold=True))
            p.drawText(QRectF(x + 16, y, self.COL_W, 28), Qt.AlignVCenter, sub)
            p.setPen(QColor(INK2 if total else MUTED))
            p.setFont(_font(12, bold=bool(total)))
            p.drawText(QRectF(x, y, self.COL_W - 4, 28), Qt.AlignVCenter | Qt.AlignRight, str(total))
            p.setPen(QPen(QColor(GRID), 1))
            p.drawLine(QPointF(x, y + self.HEAD - 2), QPointF(x + self.COL_W, y + self.HEAD - 2))
            yy = y + self.HEAD
            for label, n, value in parts:
                row = QRectF(x, yy, self.COL_W, self.ROW)
                i = len(self._marks)
                if self._hover == i:
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(HOVER))
                    p.drawRoundedRect(row, 4, 4)
                if n:                                   # a light bar sized by count
                    bar = QColor(color)
                    bar.setAlpha(70)
                    p.setPen(Qt.NoPen)
                    p.setBrush(bar)
                    p.drawRoundedRect(QRectF(x + 2, yy + 4, (self.COL_W - 40) * n / top, self.ROW - 8), 3, 3)
                p.setPen(QColor(INK if n else MUTED))
                p.setFont(_font(12))
                p.drawText(row.adjusted(8, 0, -36, 0), Qt.AlignVCenter,
                           fm.elidedText(label, Qt.ElideRight, int(self.COL_W - 48)))
                p.setFont(_font(12, bold=bool(n)))
                p.drawText(row.adjusted(0, 0, -4, 0), Qt.AlignVCenter | Qt.AlignRight, str(n))
                tip = f"<b>{sub} · {label}</b><br>{n} run{'s' if n != 1 else ''}"
                self._marks.append((row, tip + (" — click to see them" if n else ""), value if n else None))
                yy += self.ROW

    def mousePressEvent(self, e):
        i = self._hit(e.pos())
        if i is not None and e.button() == Qt.LeftButton and self._marks[i][2] is not None:
            self.picked.emit(self._marks[i][2])


def tab_colors(tab, rows=None):
    """(the row-status pseudo-column, {status value: color}) for a sheet tab —
    covers every status column, e.g. both "Coder E2E Status" and "Atlantis Status"."""
    from data import store
    col = store.derived_columns(tab).get(store.STATUS)
    if not col:
        return None, {}
    rows = tab["rows"] if rows is None else rows
    values = {store.row_status(tab, r) for r in rows}
    values |= {r["values"][c["pos"]].strip() for c in store.status_columns(tab) for r in rows}
    return col, status_colors(values, col["options"])


DAY_BUCKETS = [("Same day", 0, 0), ("1 day", 1, 1), ("2 days", 2, 2), ("3–6 days", 3, 6),
               ("1–2 weeks", 7, 13), ("2+ weeks", 14, 10 ** 6)]

def resolution_charts(entries, today=None, noun="issue"):
    """Charts for how failed runs were resolved, shared by the dashboard and the export.
    entries: from tracker_store.resolutions(). `today` is the "as of" day for how long
    open runs have waited (the end of the date range, if it's in the past).
    Returns (donut, days bars or None, one-line summary) or None when there's nothing to show.
    Without dates (e.g. tickets), there's no days chart."""
    from datetime import date as _date
    if not entries:
        return None
    today = today or _date.today()
    done = [e for e in entries if e[1] is not None]
    open_ = [e for e in entries if e[1] is None]
    donut = DonutChart()
    donut.set_data([("Resolved", len(done), GOOD), ("Not resolved yet", len(open_), PENDING)],
                   (f"{round(100 * len(done) / len(entries))}%", "resolved"))
    days = [e[2] for e in done if e[2] is not None]
    groups = [(label, [("Resolved", sum(lo <= d <= hi for d in days), GOOD)])
              for label, lo, hi in DAY_BUCKETS]
    while len(groups) > 1 and not groups[-1][1][0][1]:      # trim empty buckets off the end
        groups.pop()
    bars = None
    if days:
        bars = StackedBars()
        bars.set_data(groups)
    bits = [f"{len(done)} of {len(entries)} {noun}{'s' if len(entries) != 1 else ''} resolved"]
    earlier = lambda group: sum(1 for e in group if len(e) > 6 and e[6])   # carried over from before the range
    if earlier(done):
        bits[0] += f" ({earlier(done)} of them from earlier days)"
    if days:
        avg = sum(days) / len(days)
        bits.append(f"average {avg:.1f} day{'s' if round(avg, 1) != 1 else ''} to resolve")
        bits.append(f"longest {max(days)} day{'s' if max(days) != 1 else ''}")
    waiting = [(today - e[3]).days for e in open_ if e[3]]
    if open_:
        from_before = f", {earlier(open_)} from earlier days" if earlier(open_) else ""
        oldest = f", oldest {max(waiting)} day{'s' if max(waiting) != 1 else ''}" if waiting else ""
        bits.append(f"{len(open_)} still open{from_before}{oldest}")
    return donut, bars, " · ".join(bits)


NOT_RECORDED = "Not recorded"

def resolved_by_subsystem(entries, resolved=True):
    """A tally of the resolved (or, with resolved=False, still unresolved) failed runs,
    grouped by subsystem with their components (same look and colors as the component
    tally). Payload: (subsystem, component)."""
    from data import store
    # runs with no component recorded were likely not a specific hardware issue: left out
    done = [e for e in entries if (e[1] is not None) == resolved and e[5]]
    if not done:
        return None
    groups = {}
    for e in done:
        sub, part = e[4] or NOT_RECORDED, e[5]
        label = store.split_component(part)[1] or part if part else "Component not recorded"
        groups.setdefault(sub, Counter())[(label, part)] += 1
    order = [s_ for s_ in SUBSYSTEM_ORDER if s_ in groups] + sorted(k for k in groups if k not in SUBSYSTEM_ORDER)
    tally = ComponentTally()
    tally.set_data([(sub, PENDING if sub == NOT_RECORDED else subsystem_color(sub),
                     [(label, n, (sub, part)) for (label, part), n in groups[sub].most_common()])
                    for sub in order])
    return tally
