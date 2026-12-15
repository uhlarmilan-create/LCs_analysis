"""Paleta príkazov (Ctrl+K): jedno pole na vyhľadanie a spustenie čohokoľvek – položky menu,
tlačidlá na kartách aj prepnutie karty. Hľadá bez diakritiky a podľa všetkých slov; naposledy
použité príkazy sú hore."""
from __future__ import annotations

import unicodedata

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout

from ..i18n import tr


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower().replace("&", "")
    return s.replace("\u2212", "-").replace("\u2013", "-")


def score(query: str, text: str) -> float:
    """0 = nezhoda. Všetky slová dotazu musia byť v texte; vyššie skóre za začiatok slova a krátky text."""
    q = fold(query).split()
    t = fold(text)
    if not q:
        return 1.0
    sc = 0.0
    words = t.replace("›", " ").replace("…", " ").split()
    for w in q:
        i = t.find(w)
        k = 1
        while i < 0 and k <= 2 and len(w) - k >= 4:      # slovenské/české koncovky: perioda → period
            i = t.find(w[:-k]); k += 1
        if i < 0:
            # skratka z počiatočných písmen (napr. "mzp" = Minima z pole)
            ini = "".join(x[0] for x in words if x)
            if len(w) >= 2 and w in ini:
                sc += 0.5; continue
            return 0.0
        sc += 2.0 if (i == 0 or t[i - 1] in " ›(/-") else 1.0
    return sc + 1.0 / (1 + len(t) / 40)


def collect(mw):
    """Zoznam príkazov: (text, kľúč, funkcia, text na hľadanie – oba jazyky)."""
    from ..i18n import T
    out = []

    def walk(menu, path):
        for a in menu.actions():
            if a.menu():
                walk(a.menu(), path + [a.text().replace("&", "")])
            elif not a.isSeparator() and a.text() and a.isEnabled():
                lab = " › ".join(path + [a.text().replace("&", "")])
                sc = a.shortcut().toString()
                k = a.property("tr_key")
                extra = " ".join(T.get(k, ())) if k else ""
                out.append((lab + (f"   ({sc})" if sc else ""), "a:" + lab, a.trigger, lab + " " + extra))
    for a in mw.menuBar().actions():
        if a.menu():
            walk(a.menu(), [a.text().replace("&", "")])
    tabs = mw.tabs
    for i in range(tabs.count()):
        name = tabs.tabText(i); page = tabs.widget(i)
        out.append((f"{tr('pal_tab')} › {name}", "t:" + name, lambda i=i: tabs.setCurrentIndex(i),
                    f"{tr('pal_tab')} tab karta {name}"))
        seen = set()
        for b in page.findChildren(QPushButton):
            txt = b.text().replace("&", "").strip()
            if not txt or txt in seen or len(txt) < 3:
                continue
            seen.add(txt)

            def run(b=b, i=i):
                tabs.setCurrentIndex(i)
                if b.isEnabled():
                    b.click()
            out.append((f"{name} › {txt}", f"b:{name}:{txt}", run, f"{name} {txt} {b.toolTip()[:120]}"))
    return out


class CommandPalette(QDialog):
    def __init__(self, mw):
        super().__init__(mw)
        self.mw = mw
        self.setWindowTitle(tr("pal_title"))
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.resize(720, 440)
        v = QVBoxLayout(self); v.setContentsMargins(10, 10, 10, 10)
        self.e = QLineEdit(); self.e.setPlaceholderText(tr("pal_hint")); v.addWidget(self.e)
        self.lst = QListWidget(); v.addWidget(self.lst, 1)
        self.lbl = QLabel(""); self.lbl.setStyleSheet("color: gray"); v.addWidget(self.lbl)
        self.cmds = collect(mw)
        self.e.textChanged.connect(self._filter)
        self.e.returnPressed.connect(self._run)
        self.lst.itemActivated.connect(lambda _it: self._run())
        self.e.installEventFilter(self)
        self._filter("")
        if mw.geometry().isValid():
            g = mw.geometry()
            self.move(g.x() + (g.width() - self.width()) // 2, g.y() + 80)

    def recent(self):
        r = self.mw.settings.value("palette_recent", []) or []
        return [r] if isinstance(r, str) else list(r)

    def _filter(self, q):
        rec = self.recent()
        rank = []
        for k, (txt, key, fn, srch) in enumerate(self.cmds):
            s = score(q, srch)
            if s <= 0:
                continue
            if key in rec:
                s += 3.0 - 0.1 * rec.index(key) if q else 10.0 - 0.1 * rec.index(key)
            rank.append((-s, k))
        rank.sort()
        self.lst.clear()
        for _s, k in rank[:200]:
            it = QListWidgetItem(self.cmds[k][0]); it.setData(Qt.UserRole, k); self.lst.addItem(it)
        if self.lst.count():
            self.lst.setCurrentRow(0)
        self.lbl.setText(tr("pal_count", n=self.lst.count(), t=len(self.cmds)))

    def eventFilter(self, obj, ev):
        if obj is self.e and ev.type() == ev.Type.KeyPress:
            k = ev.key()
            if k in (Qt.Key_Down, Qt.Key_Up):
                r = self.lst.currentRow() + (1 if k == Qt.Key_Down else -1)
                self.lst.setCurrentRow(max(0, min(self.lst.count() - 1, r))); return True
            if k == Qt.Key_Escape:
                self.reject(); return True
        return super().eventFilter(obj, ev)

    def _run(self):
        it = self.lst.currentItem()
        if it is None:
            return
        txt, key, fn, _s = self.cmds[it.data(Qt.UserRole)]
        rec = [key] + [r for r in self.recent() if r != key]
        self.mw.settings.setValue("palette_recent", rec[:15])
        self.accept()
        fn()
