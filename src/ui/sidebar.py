"""
The left sidebar and the page header, in The Armoury's style: a dark (aubergine) sidebar with the
app's name, the release sheet you're looking at, one button per page (the app's own pages,
then the sheet's tabs), Settings, the Google Sheets and JIRA status, and the version.
The main window's QTabWidget still holds the pages (its tab bar is hidden); the sidebar
just shows and picks them.
"""

import getpass, os, re, sys

from PyQt5.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QListView, QPushButton, QScrollArea, QVBoxLayout, QWidget)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QFontMetrics

from app_info import APP_CHANNEL, APP_TITLE, APP_VERSION
from ui import theme as ui_theme

# sidebar colours (not in the theme's colour map, so they stay as they are in light and dark)
SIDEBAR, SIDEBAR_DARK = "#2B2140", "#1C1529"            # deep aubergine, under the plum accent
SIDE_HOVER, SIDE_ACTIVE, SIDE_CARD = "#382B53", "#46366A", "#352947"
SIDE_TEXT, SIDE_MUTED, SIDE_WHITE = "#E6DEF5", "#A595C4", "#FFFFFE"     # #FFFFFE: white that's never remapped
SIDE_AVATAR = "#5A4785"
DOT = {"good": "#5BD08F", "warn": "#E6A93B", "bad": "#FF7B6E", "off": "#A595C4"}


def _asset(name):
    """A file from assets/: bundled next to the app by build_mac.sh, or the repo when run from source."""
    roots = [getattr(sys, "_MEIPASS", ""),
             os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")]
    for root in roots:
        path = os.path.join(root, "assets", name)
        if root and os.path.exists(path):
            return path
    return ""


def page_title(label):
    """A tab's label without its leading emoji: "📊 Dashboard" → "Dashboard"."""
    return re.sub(r"^[^\w(]+", "", label or "").strip() or label


def _initials(name):
    parts = [p for p in re.split(r"[\s._-]+", name or "") if p]
    return ("".join(p[0] for p in parts[:2]) or "?").upper()


class _ElidedLabel(QLabel):
    """A one-line label that ends in "…" when it doesn't fit, instead of being cut off."""

    def __init__(self, text=""):
        super().__init__()
        self._full = text
        self.setSizePolicy(self.sizePolicy().Ignored, self.sizePolicy().Preferred)
        self.setMinimumWidth(20)
        self.set_full_text(text)

    def set_full_text(self, text):
        self._full = text or ""
        self.setToolTip(self._full)
        self._elide()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._elide()

    def _elide(self):
        super().setText(QFontMetrics(self.font()).elidedText(self._full, Qt.ElideRight, max(self.width(), 20)))


class _SheetCard(QFrame):
    """The release card at the top of the sidebar: one big button that opens the sheet list."""
    clicked = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setObjectName("sheetCard")
        self.setAttribute(Qt.WA_Hover)
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("down", False)

    def _down(self, on):
        self.setProperty("down", on)
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._down(True)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._down(False)
            if self.rect().contains(e.pos()):
                self.clicked.emit()


class Sidebar(QFrame):
    navigate = pyqtSignal(object)            # the page widget to show
    page_menu = pyqtSignal(object, object)   # (page widget, global position): right-click on a page
    settings = pyqtSignal()
    open_sheet = pyqtSignal()
    check_updates = pyqtSignal()
    whats_new = pyqtSignal()

    def __init__(self, release_combo):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(248)
        bg = SIDEBAR_DARK if ui_theme.DARK else SIDEBAR
        # the sheet picker's list: its own colours, or it takes the sidebar's white text
        pop_bg, pop_text, pop_line = (("#2A2438", "#ECE8F4", "#3E3654") if ui_theme.DARK
                                      else ("#FFFFFF", "#1A1A18", "#DDD8E8"))
        self.setStyleSheet(f"""
            QFrame#sidebar {{ background: {bg}; }}
            QFrame#sideCard {{ background: {SIDE_CARD}; border-radius: 10px; }}
            QFrame#sheetCard {{ background: {SIDE_CARD}; border-radius: 10px; border: 1px solid {SIDE_CARD}; }}
            QFrame#sheetCard:hover {{ background: {SIDE_HOVER}; border-color: #5A4785; }}
            QFrame#sheetCard[down="true"] {{ background: {SIDE_ACTIVE}; border-color: #6C58A0; }}
            QLabel#sheetName {{ color: {SIDE_WHITE}; font-weight: 600; font-size: 13px; background: transparent; }}
            QLabel#sheetChevron {{ color: {SIDE_MUTED}; font-size: 17px; background: transparent; }}
            QFrame#sheetCard:hover QLabel#sheetChevron {{ color: {SIDE_WHITE}; }}
            QScrollArea, QWidget#navList {{ background: transparent; border: none; }}
            QPushButton#nav {{
                text-align: left; color: {SIDE_TEXT}; background: transparent; border: none;
                border-radius: 8px; padding: 8px 12px; font-size: 14px;
            }}
            QPushButton#nav:hover {{ background: {SIDE_HOVER}; }}
            QPushButton#nav:checked {{ background: {SIDE_ACTIVE}; color: {SIDE_WHITE}; font-weight: 600; }}
            QPushButton#sideLink {{
                color: {SIDE_MUTED}; font-size: 11px; background: transparent; border: none;
                padding: 0; text-align: left;
            }}
            QPushButton#sideLink:hover {{ color: {SIDE_WHITE}; }}
            QComboBox#sheet {{
                background: transparent; border: none; color: {SIDE_WHITE}; font-weight: 600;
                font-size: 13px; padding: 0 2px;
            }}
            QComboBox#sheet::drop-down {{ border: none; width: 14px; }}
            QComboBox#sheet QAbstractItemView {{ background: {pop_bg}; color: {pop_text};
                border: 1px solid {pop_line}; padding: 4px; outline: none; }}
            QComboBox#sheet QAbstractItemView::item {{ color: {pop_text}; padding: 6px 10px;
                border-radius: 6px; min-height: 18px; }}
            QComboBox#sheet QAbstractItemView::item:selected,
            QComboBox#sheet QAbstractItemView::item:hover {{ background: {ui_theme.ACCENT}; color: #FFFFFF; }}
            QScrollBar:vertical {{ background: transparent; width: 6px; }}
            QScrollBar::handle:vertical {{ background: {SIDE_HOVER}; border-radius: 3px; min-height: 24px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 18, 14, 14)
        root.setSpacing(4)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        logo = QLabel()
        icon = _asset("logo.png") or _asset("icon.png")     # the icon in the theme's plum
        if icon:
            pm = QPixmap(icon).scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pm.setDevicePixelRatio(2.0)                     # 32 pt, sharp on Retina
            logo.setPixmap(pm)
        brand.addWidget(logo)
        name = QLabel(APP_TITLE)
        name.setStyleSheet(f"color:{SIDE_WHITE}; font-size:18px; font-weight:700;")
        brand.addWidget(name, 1)
        root.addLayout(brand)
        root.addSpacing(14)

        # the release sheet: one card that opens the sheet list (badge, name ▾, a line under it)
        ws = _SheetCard()
        ws.setToolTip("The release sheet you're looking at. Click to pick another, or add one.")
        card = QVBoxLayout(ws)
        card.setContentsMargins(10, 9, 10, 9)
        card.setSpacing(0)
        ws_lay = QHBoxLayout()
        ws_lay.setSpacing(10)
        self.badge = QLabel("Q")
        self.badge.setFixedSize(30, 30)
        self.badge.setAlignment(Qt.AlignCenter)
        self.badge.setStyleSheet("background:#F3E3C3; color:#7A4E12; border-radius:7px; "
                                 "font-weight:700; font-size:13px;")
        ws_lay.addWidget(self.badge, 0, Qt.AlignVCenter)
        ws_text = QVBoxLayout()
        ws_text.setSpacing(1)
        self.sheet_name = _ElidedLabel("")
        self.sheet_name.setObjectName("sheetName")
        self.ws_sub = QLabel("")
        self.ws_sub.setStyleSheet(f"color:{SIDE_MUTED}; font-size:11px; background:transparent;")
        ws_text.addWidget(self.sheet_name)
        ws_text.addWidget(self.ws_sub)
        ws_lay.addLayout(ws_text, 1)
        chevron = QLabel("▾")
        chevron.setObjectName("sheetChevron")
        ws_lay.addWidget(chevron, 0, Qt.AlignVCenter)
        card.addLayout(ws_lay)
        for w in (self.badge, self.sheet_name, self.ws_sub, chevron):
            w.setAttribute(Qt.WA_TransparentForMouseEvents)   # the card takes the click

        # the picker itself has no height: it's the list that opens, just under the card
        self.release = release_combo
        self.release.setObjectName("sheet")
        # a plain list view draws its rows from the stylesheet; the Mac's default menu-style
        # popup drew them with the sidebar's white text on white, so the list looked empty
        self.release.setView(QListView())
        self.release.view().setMinimumWidth(240)          # wide enough for whole sheet names
        self.release.setMinimumWidth(0)
        self.release.setMaximumWidth(16777215)
        self.release.setMinimumHeight(0)
        self.release.setFixedHeight(0)
        self.release.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.release.setMinimumContentsLength(10)
        self.release.currentTextChanged.connect(self._sheet_changed)
        card.addWidget(self.release)
        ws.clicked.connect(self.release.showPopup)
        self._sheet_changed(self.release.currentText())
        root.addWidget(ws)
        root.addSpacing(12)

        # the pages: rebuilt by set_pages whenever the tabs change
        self.nav_list = QWidget()
        self.nav_list.setObjectName("navList")
        self.nav_lay = QVBoxLayout(self.nav_list)
        self.nav_lay.setContentsMargins(0, 0, 0, 0)
        self.nav_lay.setSpacing(2)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(self.nav_list)
        scroll.viewport().setAutoFillBackground(False)
        self.nav_list.setAutoFillBackground(False)
        root.addWidget(scroll, 1)
        self.buttons = {}                                   # id(page) → button

        root.addSpacing(6)
        root.addWidget(self._section("WORKSPACE"))
        root.addSpacing(2)
        for glyph, label, signal in (("⚙", "Settings", self.settings),
                                     ("↗", "Open in Google Sheets", self.open_sheet),
                                     ("✦", "What's new", self.whats_new)):
            b = self._button(glyph, label, checkable=False)
            b.clicked.connect(signal.emit)
            root.addWidget(b)
        root.addSpacing(10)

        # Google Sheets and JIRA status, and the update button
        status = QFrame()
        status.setObjectName("sideCard")
        st = QVBoxLayout(status)
        st.setContentsMargins(12, 10, 12, 11)
        st.setSpacing(2)
        self.conn_title = QLabel("Connecting…")
        self.conn_title.setStyleSheet(f"color:{SIDE_WHITE}; font-weight:600; font-size:12px;")
        self.conn_sub = QLabel("")
        self.conn_sub.setWordWrap(True)
        self.conn_sub.setStyleSheet(f"color:{SIDE_MUTED}; font-size:11px;")
        self.jira = QLabel("")
        self.jira.setWordWrap(True)
        self.jira.setStyleSheet(f"color:{SIDE_MUTED}; font-size:11px; padding-top:4px;")
        st.addWidget(self.conn_title)
        st.addWidget(self.conn_sub)
        st.addWidget(self.jira)
        self.update_btn = QPushButton()
        self.update_btn.setObjectName("update")
        self.update_btn.hide()
        st.addSpacing(4)
        st.addWidget(self.update_btn)
        root.addWidget(status)
        root.addSpacing(10)

        # who you are, and the version
        me = QHBoxLayout()
        me.setSpacing(10)
        user = getpass.getuser()
        avatar = QLabel(_initials(user)[:1])
        avatar.setFixedSize(34, 34)
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setStyleSheet(f"background:{SIDE_AVATAR}; color:{SIDE_WHITE}; border-radius:17px; font-weight:700;")
        me.addWidget(avatar)
        who = QVBoxLayout()
        who.setSpacing(0)
        who_name = QLabel(user)
        who_name.setStyleSheet(f"color:{SIDE_WHITE}; font-weight:600;")
        who.addWidget(who_name)
        links = QHBoxLayout()
        links.setSpacing(0)
        version = QPushButton(f"v{APP_VERSION}" + (" testing" if APP_CHANNEL == "testing" else "")
                              + " · check for updates")
        version.setObjectName("sideLink")
        version.setCursor(Qt.PointingHandCursor)
        version.setToolTip("Check for updates")
        version.clicked.connect(self.check_updates.emit)
        links.addWidget(version)
        links.addStretch(1)
        who.addLayout(links)
        me.addLayout(who, 1)
        root.addLayout(me)

    def _section(self, text):
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color:{SIDE_MUTED}; font-size:11px; font-weight:600; letter-spacing:1px; "
                          "padding-left:12px;")
        return lbl

    def _button(self, glyph, label, checkable=True, width=0):
        if width:                                   # long sheet-tab names end in "…"
            from PyQt5.QtGui import QFont, QFontMetrics
            f = QFont(self.font())
            f.setPixelSize(14)
            f.setBold(True)                         # measured as when it's picked (bold)
            label = QFontMetrics(f).elidedText(label, Qt.ElideRight, width)
        btn = QPushButton(f"{glyph}   {label}")
        btn.setObjectName("nav")
        btn.setCheckable(checkable)
        btn.setCursor(Qt.PointingHandCursor)
        return btn

    def set_pages(self, main, sheet_tabs, current=None):
        """main and sheet_tabs: [(page widget, glyph, label)] in order."""
        while self.nav_lay.count():
            w = self.nav_lay.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.buttons = {}

        def add(page, glyph, label):
            b = self._button(glyph, label, width=self.width() - 28 - 24 - 22)
            b.setToolTip(label if b.text() != f"{glyph}   {label}" else "")
            b.clicked.connect(lambda _=False, p=page: self.navigate.emit(p))
            b.setContextMenuPolicy(Qt.CustomContextMenu)
            b.customContextMenuRequested.connect(
                lambda pos, p=page, b=b: self.page_menu.emit(p, b.mapToGlobal(pos)))
            self.nav_lay.addWidget(b)
            self.buttons[id(page)] = b
        for item in main:
            add(*item)
        if sheet_tabs:
            self.nav_lay.addSpacing(14)
            self.nav_lay.addWidget(self._section("SHEET TABS"))
            self.nav_lay.addSpacing(2)
            for item in sheet_tabs:
                add(*item)
        self.nav_lay.addStretch(1)
        self.select(current)

    def select(self, page):
        for key, b in self.buttons.items():
            b.setChecked(page is not None and key == id(page))

    def _sheet_changed(self, text):
        if text.startswith("+ "):                  # "+ Add another release…" is an action, not a sheet
            return
        self.sheet_name.set_full_text(text)
        self.badge.setText((page_title(text)[:1] or "Q").upper())

    def set_sheet_line(self, text):
        self.ws_sub.setText(text)
        self._sheet_changed(self.release.currentText())

    def set_connection(self, title, sub, dot, tip=""):
        self.conn_title.setText(f'<span style="color:{DOT[dot]};">●</span>&nbsp; {title}')
        self.conn_sub.setText(sub)
        self.conn_sub.setVisible(bool(sub))
        self.conn_title.setToolTip(tip)

    def set_jira(self, text, dot, tip="", clickable=False):
        self.jira.setText(f'<span style="color:{DOT[dot]};">●</span>&nbsp; {text}')
        self.jira.setToolTip(tip)
        self.jira.setCursor(Qt.PointingHandCursor if clickable else Qt.ArrowCursor)


class PageHeader(QWidget):
    """Big title, a muted line under it (sync state, date, and what the app is doing),
    and the page's actions on the right."""

    def __init__(self, actions=()):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        text = QVBoxLayout()
        text.setSpacing(2)
        self.title = QLabel("")
        self.title.setStyleSheet("font-size:28px; font-weight:700; color:#1A1A18;")
        sub = QHBoxLayout()
        sub.setSpacing(0)
        self.sync = QLabel("")
        self.sync.setStyleSheet("color:#52514E; font-size:13px;")
        self.status = QLabel("")
        self.status.setTextFormat(Qt.PlainText)
        self.status.setStyleSheet("color:#888885; font-size:13px;")
        sub.addWidget(self.sync)
        sub.addWidget(self.status, 1)
        text.addWidget(self.title)
        text.addLayout(sub)
        lay.addLayout(text, 1)
        for w in actions:
            lay.addWidget(w, 0, Qt.AlignVCenter)

    def set_title(self, title):
        self.title.setText(title)

    def set_sync(self, html):
        self.sync.setText(html)

    def set_status(self, msg):
        self.status.setText(f"\u00a0 · \u00a0{msg}" if msg else "")      # plain text: no HTML entities
