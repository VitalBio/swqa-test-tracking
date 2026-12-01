"""
Updates and release notes: What's new, and installing another version.
"""

import os, re, sys

from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QDialog, QDialogButtonBox,
    QListWidget, QListWidgetItem, QTextBrowser, QCheckBox)
from PyQt5.QtCore import Qt

from data import store

from app_info import APP_CHANNEL, APP_TITLE, APP_VERSION, REPO
from ui.common import MUTED, _Task, _open_link, _small_label, _version_tuple


# ── what's new ────────────────────────────────────────────────────────────────

def _changelog_text():
    """CHANGELOG.md, bundled into the app by build_mac.sh (the repo root when run from source)."""
    here = getattr(sys, "_MEIPASS", None) or \
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # src/ui/ → repo root
    try:
        with open(os.path.join(here, "CHANGELOG.md"), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""

def _changelog_sections(text):
    """[(version tuple or None, heading, markdown body)] in the file's order (newest first)."""
    out = []
    for m in re.finditer(r"^## (.+?)\n(.*?)(?=^## |\Z)", text, re.S | re.M):
        head = m.group(1).strip()
        out.append((_version_tuple(head) if re.match(r"v?\d+\.\d+\.\d+", head) else None,
                    head, m.group(2).strip()))
    return out


class WhatsNewDialog(QDialog):
    """What changed in each version (from CHANGELOG.md). After an update it opens once by
    itself, showing just what's new since the version you had."""

    def __init__(self, parent, since=None):
        super().__init__(parent)
        self.setWindowTitle("What's new")
        self.resize(680, 640)
        secs = _changelog_sections(_changelog_text())
        newer = [s for s in secs if since and s[0] and s[0] > _version_tuple(since)]
        root = QVBoxLayout(self)
        root.setSpacing(10)
        title = QLabel(f"What's new in v{APP_VERSION}" if newer else "What's new")
        title.setStyleSheet("font-size:20px; font-weight:bold;")
        root.addWidget(title)
        sub = (f"Updated from v{since} · {len(newer)} version{'s' if len(newer) != 1 else ''} of changes"
               if newer else f"You have v{APP_VERSION}" + (" (testing build)" if APP_CHANNEL == "testing" else ""))
        root.addWidget(_small_label(sub, MUTED))
        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(True)
        self.view.setFrameShape(QFrame.NoFrame)
        self.view.setStyleSheet("QTextBrowser { background: transparent; font-size:13px; }")
        root.addWidget(self.view, 1)
        self.all_btn = QPushButton("Show every version")
        self.all_btn.setObjectName("link")
        self.all_btn.clicked.connect(lambda: (self._show(secs), self.all_btn.hide()))
        self.all_btn.setVisible(bool(newer))
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.Close).clicked.connect(self.reject)
        row = QHBoxLayout()
        row.addWidget(self.all_btn)
        row.addStretch(1)
        row.addWidget(buttons)
        root.addLayout(row)
        self._show(newer or secs)

    def _show(self, secs):
        mine = _version_tuple(APP_VERSION)
        md = []
        for v, head, body in secs:
            if v and v > mine:
                continue                               # e.g. a newer entry in a source checkout
            tag = "  ·  *this version*" if v == mine else ""
            md.append(f"## {head}{tag}\n\n{body}\n")
        if not md:
            md = ["No release notes in this build."]
        self.view.setMarkdown("\n".join(md))
        self.view.verticalScrollBar().setValue(0)


def _fetch_releases():
    """[{tag, name, date, testing, zip}] newest first, from GitHub (testing builds included)."""
    import requests          # bundles its own certificates, unlike urllib in the built app
    r = requests.get(f"https://api.github.com/repos/{REPO}/releases?per_page=50",
                     headers={"Accept": "application/vnd.github+json"}, timeout=10)
    r.raise_for_status()
    out = []
    for rel in r.json():
        if rel.get("draft") or not _version_tuple(rel.get("tag_name")):
            continue
        zips = sorted((a for a in rel.get("assets", []) if a["name"].endswith("-mac.zip")),
                      key=lambda a: a["name"] != ZIP_NAME)          # Quest-Log-mac.zip first
        zip_url = zips[0]["browser_download_url"] if zips else None
        if zip_url:
            out.append({"tag": rel["tag_name"], "date": (rel.get("published_at") or "")[:10],
                        "testing": bool(rel.get("prerelease")), "zip": zip_url})
    return sorted(out, key=lambda x: _version_tuple(x["tag"]), reverse=True)


def _local_builds():
    """Builds kept on this Mac (~/Library/Application Support/TestTracker/builds/Quest-Log-X.Y.Z.zip),
    e.g. a testing build to fall back to that was never published."""
    folder = os.path.join(store.DATA_DIR, "builds")
    out = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        m = re.match(r"(?:Quest-Log|Test-Tracker)-(\d+\.\d+\.\d+)\.zip$", name)
        if m:
            out.append({"tag": "v" + m.group(1), "date": "", "testing": True, "local": True,
                        "zip": "file://" + os.path.join(folder, name).replace(" ", "%20")})
    return out


def fetch_release_notes(tag):
    """The CHANGELOG.md sections newer than this version, from the release `tag` on GitHub."""
    import requests
    r = requests.get(f"https://raw.githubusercontent.com/{REPO}/{tag}/CHANGELOG.md", timeout=8)
    r.raise_for_status()
    mine = _version_tuple(APP_VERSION)
    return [(h, body) for v, h, body in _changelog_sections(r.text)
            if v and mine < v <= _version_tuple(tag)]


class UpdateOfferDialog(QDialog):
    """A new version is out: Update now, or Ask me later. Shows what's new in it."""

    def __init__(self, win, tag):
        super().__init__(win)
        self.setWindowTitle("Update available")
        self.resize(560, 460)
        root = QVBoxLayout(self)
        root.setSpacing(10)
        title = QLabel(f"{APP_TITLE} {tag} is available")
        title.setStyleSheet("font-size:18px; font-weight:bold;")
        root.addWidget(title)
        root.addWidget(_small_label(
            f"You have v{APP_VERSION}. Updating takes a few seconds: the app restarts where you were. "
            "Nothing in the sheet is affected.", MUTED))
        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(True)
        self.view.setFrameShape(QFrame.NoFrame)
        self.view.setStyleSheet("QTextBrowser { background: transparent; font-size:13px; }")
        self.view.setMarkdown("*Loading what's new…*")
        root.addWidget(self.view, 1)
        buttons = QDialogButtonBox()
        later = buttons.addButton("Ask me later", QDialogButtonBox.RejectRole)
        now = buttons.addButton("Update now", QDialogButtonBox.AcceptRole)
        now.setObjectName("primary")
        now.setDefault(True)
        later.setAutoDefault(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)
        self.task = _Task(lambda: fetch_release_notes(tag))
        self.task.signals.done.connect(self._notes)
        self.task.signals.failed.connect(lambda e: self.view.setMarkdown(
            f"[See what's new in {tag} on GitHub](https://github.com/{REPO}/releases/tag/{tag})"))
        win.net_pool.start(self.task)

    def _notes(self, secs):
        self.view.setMarkdown("\n".join(f"## {h}\n\n{body}\n" for h, body in secs)
                              or "No release notes for this version.")
        self.view.verticalScrollBar().setValue(0)


class VersionsDialog(QDialog):
    """Install any published version — to go back to the stable build, or try a testing one."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("Versions")
        self.setMinimumWidth(560)
        intro = QLabel(f"You have <b>v{APP_VERSION}</b> ({'testing build' if APP_CHANNEL == 'testing' else 'stable'}). "
                       "Pick a version to install it instead — for example to go back to the stable "
                       "build if something in a testing build isn't right. Your settings and the "
                       "sheet aren't affected.")
        intro.setWordWrap(True)
        self.list = QListWidget()
        self.list.setMinimumHeight(260)
        self.list.addItem("Loading the list of versions from GitHub…")
        self.list.itemDoubleClicked.connect(lambda *_: self.accept())
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        self.install = buttons.addButton("Install this version", QDialogButtonBox.AcceptRole)
        self.install.setObjectName("primary")
        self.install.setEnabled(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        page = QPushButton("Open releases page ↗")
        page.setObjectName("link")
        page.clicked.connect(lambda: _open_link(f"https://github.com/{REPO}/releases"))
        bottom = QHBoxLayout()
        bottom.addWidget(page)
        bottom.addStretch(1)
        bottom.addWidget(buttons)
        self.auto = QCheckBox("Ask me to update as soon as a new version is out")
        self.auto.setChecked(win.auto_update())
        self.auto.setToolTip("A new version downloads in the background, then a pop-up offers to "
                             "update now (it restarts where you were and shows what's new) or later.")
        self.auto.toggled.connect(win.set_auto_update)
        root = QVBoxLayout(self)
        root.addWidget(intro)
        root.addWidget(self.list, 1)
        root.addWidget(self.auto)
        root.addLayout(bottom)
        self.releases = []
        self.task = _Task(_fetch_releases)
        self.task.signals.done.connect(self._got)
        self.task.signals.failed.connect(self._failed)
        win.net_pool.start(self.task)

    def _got(self, releases):
        releases = releases + _local_builds()
        self.releases = releases
        self.list.clear()
        newest_stable = next((r["tag"] for r in releases if not r["testing"]), None)
        for r in releases:
            bits = [r["tag"], "on this Mac" if r.get("local") else ("testing build" if r["testing"] else "stable")]
            if r["tag"] == newest_stable:
                bits[1] = "latest stable"
            if _version_tuple(r["tag"]) == _version_tuple(APP_VERSION):
                bits.append("installed")
            item = QListWidgetItem(f"{bits[0]}   ·   {' · '.join(bits[1:])}   ·   {r['date']}")
            item.setData(Qt.UserRole, r)
            self.list.addItem(item)
        if not releases:
            self.list.addItem("No published versions found.")
        self.list.currentItemChanged.connect(lambda cur, _: self.install.setEnabled(
            bool(cur and cur.data(Qt.UserRole))))

    def _failed(self, exc):
        if _local_builds():
            self._got([])
            self.list.addItem(f"Couldn't reach GitHub ({type(exc).__name__}) — showing the builds on this Mac.")
            return
        self.list.clear()
        self.list.addItem(f"Couldn't reach GitHub ({type(exc).__name__}). Try again in a minute, "
                          "or use the releases page.")

    def chosen(self):
        item = self.list.currentItem()
        return item.data(Qt.UserRole) if item else None


# ── updating by itself (over the air) ─────────────────────────────────────────
# A newer release is downloaded in the background and unpacked next to the app's settings,
# then a pop-up offers Update now / Ask me later. Update now swaps it in and reopens the app,
# which shows What's new. (Before 2.8 the app was called Test Tracker.app; a swap installs
# the new bundle under its own name and removes the old one.)

UPDATES_DIR = os.path.join(store.DATA_DIR, "updates")
ZIP_NAME = "Quest-Log-mac.zip"


def app_bundle():
    """The running app bundle (Quest Log.app), or None when run from source (or not on a Mac)."""
    if not (getattr(sys, "frozen", False) and sys.platform == "darwin"):
        return None
    p = os.path.abspath(sys.executable)
    while p != "/" and not p.endswith(".app"):
        p = os.path.dirname(p)
    return p if p.endswith(".app") else None


def can_update_itself():
    """Can this copy replace itself (the folder it's in is writable)?"""
    b = app_bundle()
    return bool(b) and os.access(os.path.dirname(b), os.W_OK)


def bundle_version(app):
    """The version in an .app's Info.plist, as a tuple (or None)."""
    import plistlib
    try:
        with open(os.path.join(app, "Contents", "Info.plist"), "rb") as f:
            return _version_tuple(plistlib.load(f).get("CFBundleShortVersionString"))
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None


def release_zip_url(tag):
    return f"https://github.com/{REPO}/releases/download/{tag}/{ZIP_NAME}"


def download_update(tag, zip_url=None, folder=None):
    """Download release `tag` and unpack it into the updates folder. Returns the path of the
    unpacked .app, once its version is checked to be `tag`. Runs in the background."""
    import shutil, subprocess, requests
    folder = folder or UPDATES_DIR
    want = _version_tuple(tag)
    dest = os.path.join(folder, tag.lstrip("v"))
    app = _app_in(dest)
    if app and bundle_version(app) == want:
        return app                                   # already downloaded
    shutil.rmtree(folder, ignore_errors=True)        # an older download that wasn't installed
    os.makedirs(dest)
    zp = os.path.join(dest, "app.zip")
    with requests.get(zip_url or release_zip_url(tag), stream=True, timeout=30) as r:
        r.raise_for_status()
        with open(zp + ".part", "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    os.replace(zp + ".part", zp)
    subprocess.run(["/usr/bin/ditto", "-x", "-k", zp, dest], check=True, capture_output=True)
    os.remove(zp)
    app = _app_in(dest)
    got = bundle_version(app) if app else None
    if got != want:
        shutil.rmtree(folder, ignore_errors=True)
        raise RuntimeError(f"the download is version {got}, not {tag}")
    subprocess.run(["/usr/bin/xattr", "-dr", "com.apple.quarantine", app], capture_output=True)
    return app


def _app_in(folder):
    """The .app unpacked in folder (its name may be Quest Log.app, or Test Tracker.app before 2.8)."""
    apps = sorted(n for n in (os.listdir(folder) if os.path.isdir(folder) else []) if n.endswith(".app"))
    return os.path.join(folder, apps[0]) if apps else None


def swap_script(old, new, pid, relaunch, folder=None):
    """A shell script that waits for this app (pid) to close, then installs `new` beside `old`
    under its own name (Quest Log.app), removes `old` if that's a different name (Test Tracker.app),
    and optionally reopens it. The new copy is moved next to the old one first, so the switch
    itself is renames; if one fails, the old copy is put back."""
    from shlex import quote
    folder = folder or UPDATES_DIR
    target = os.path.join(os.path.dirname(old), os.path.basename(new))
    return f"""
old={quote(old)}; new={quote(new)}; target={quote(target)}
for i in $(seq 1 120); do kill -0 {pid} 2>/dev/null || break; sleep 0.5; done
kill -9 {pid} 2>/dev/null && sleep 1
rm -rf "$target.new" "$old.old"
mv "$new" "$target.new" || exit 1
if mv "$old" "$old.old"; then
    if [ "$target" != "$old" ]; then rm -rf "$target"; fi
    if mv "$target.new" "$target"; then rm -rf "$old.old"; else mv "$old.old" "$old"; target="$old"; fi
fi
rm -rf "$target.new" {quote(folder)}
{'open -g "$target"' if relaunch == "background" else 'open "$target"' if relaunch else ''}
"""


def apply_update(new_app, relaunch):
    """Start the swap; the caller then quits the app. relaunch: False, True, or "background"."""
    import subprocess
    subprocess.Popen(["/bin/bash", "-c", swap_script(app_bundle(), new_app, os.getpid(), relaunch)],
                     start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def tidy_after_update():
    """Remove what an interrupted swap may have left next to the app."""
    import shutil
    b = app_bundle()
    if b and os.path.isdir(b):
        for extra in (b + ".new", b + ".old"):
            shutil.rmtree(extra, ignore_errors=True)


# ── the rename: Test Tracker → Quest Log (2.8) ────────────────────────────────

OLD_NAMES = ("Test Tracker.app",)
APP_DIRS = ("/Applications", os.path.expanduser("~/Applications"))


def adopt_new_name():
    """Run at start, before the window opens. A copy still named Test Tracker.app (updated in
    place, e.g. by 2.7.0's update pop-up) renames itself to Quest Log.app and reopens under that
    name. Renaming keeps it the same app on disk, so a Dock icon follows it. Returns True when
    this run should quit straight away because the renamed copy is about to open."""
    import shutil, subprocess
    b = app_bundle()
    new = f"{APP_TITLE}.app"
    if not b or os.path.basename(b) == new or not os.access(os.path.dirname(b), os.W_OK):
        return False
    target = os.path.join(os.path.dirname(b), new)
    if os.path.exists(target):
        v = bundle_version(target)
        if v and v > _version_tuple(APP_VERSION):
            return False                             # a newer Quest Log is already there: leave it
        shutil.rmtree(target, ignore_errors=True)
    try:
        os.rename(b, target)
    except OSError:
        return False
    from shlex import quote
    subprocess.Popen(["/bin/bash", "-c", f"for i in $(seq 1 60); do kill -0 {os.getpid()} 2>/dev/null "
                      f"|| break; sleep 0.25; done; open {quote(target)}"],
                     start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def remove_old_copies():
    """Delete Test Tracker.app from Applications (yours or the Mac's) when it's an older version
    than this one, so there's only Quest Log. Run at start; quietly skips what it can't delete."""
    import shutil
    mine = _version_tuple(APP_VERSION)
    here = app_bundle()
    if not here:
        return []
    gone = []
    for d in APP_DIRS:
        for name in OLD_NAMES:
            p = os.path.join(d, name)
            if p == here or not os.path.isdir(p):
                continue
            v = bundle_version(p)
            if v is None or v <= mine:
                shutil.rmtree(p, ignore_errors=True)
                if not os.path.exists(p):
                    gone.append(p)
    return gone
