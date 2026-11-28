# -*- coding: utf-8 -*-
"""App-styled dialogs.

Windows' native message boxes look nothing like the glass UI, so every modal
in the Qt client is drawn here: rounded card, the same fonts and colours, a
draggable header and a single accent button.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QTimer, Qt
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from . import base
from .widgets import PillButton


class GlassDialog(QDialog):
    """Frameless rounded dialog that matches the rest of the client."""

    def __init__(self, parent, pal, title, width=420, subtitle=""):
        super().__init__(parent)
        self.pal = pal
        self.setWindowTitle(title)
        self.setWindowFlags(self.windowFlags() | Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setModal(True)
        self._scrim = None
        self.finished.connect(self._drop_scrim)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)

        self.panel = QWidget(self)
        self.panel.setObjectName("glassPanel")
        self.panel.setStyleSheet(
            "#glassPanel { background: %s; border: 1px solid %s; border-radius: 18px; }"
            % (pal["card"], pal["border_soft"])
        )
        shadow = QGraphicsDropShadowEffect(self.panel)
        shadow.setBlurRadius(34)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(12, 22, 40, 70))
        self.panel.setGraphicsEffect(shadow)
        outer.addWidget(self.panel)

        box = QVBoxLayout(self.panel)
        box.setContentsMargins(24, 20, 20, 20)
        box.setSpacing(14)

        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(8)
        title_label = QLabel(title)
        title_label.setFont(base.font(13, bold=True))
        title_label.setStyleSheet("background: transparent; color: %s;" % pal["text"])
        head.addWidget(title_label)
        head.addStretch(1)
        close = QPushButton("✕")
        close.setCursor(Qt.PointingHandCursor)
        close.setFixedSize(28, 28)
        close.setStyleSheet(
            "QPushButton { background: transparent; border: none; border-radius: 14px;"
            " color: %s; font-size: 13px; }"
            "QPushButton:hover { background: %s; color: %s; }"
            % (pal["text_muted"], pal["btn_hover"], pal["text"])
        )
        close.clicked.connect(self.reject)
        self.close_btn = close
        head.addWidget(close)
        box.addLayout(head)

        if subtitle:
            sub = QLabel(subtitle)
            sub.setWordWrap(True)
            sub.setFont(base.font(9.5))
            sub.setStyleSheet("background: transparent; color: %s;" % pal["text_muted"])
            box.addWidget(sub)

        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(12)
        box.addLayout(self.body)

        self.setMinimumWidth(width)
        self.setMaximumWidth(width + 36)

    # -- draggable header ------------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and event.position().y() < 78:
            handle = self.windowHandle()
            if handle is not None:
                handle.startSystemMove()
                return
        super().mousePressEvent(event)

    # -- helpers ---------------------------------------------------------
    def label(self, text, faint=False):
        widget = QLabel(text)
        widget.setWordWrap(True)
        widget.setFont(base.font(9.5))
        widget.setStyleSheet(
            "background: transparent; color: %s;" % self.pal["text_faint" if faint else "text_muted"]
        )
        return widget

    def _drop_scrim(self, *_):
        if self._scrim is not None:
            self._scrim.hide()
            self._scrim.deleteLater()
            self._scrim = None

    def showEvent(self, event):
        super().showEvent(event)
        self._drop_scrim()
        host = self.parentWidget()
        host = host.window() if host is not None else None
        if host is not None:
            scrim = QWidget(host)
            scrim.setObjectName("dialogScrim")
            scrim.setAttribute(Qt.WA_TransparentForMouseEvents, False)
            scrim.setStyleSheet("#dialogScrim { background: rgba(10, 18, 32, 72); }")
            scrim.setGeometry(host.rect())
            scrim.show()
            scrim.raise_()
            self._scrim = scrim

    def buttons(self, cancel_text="取消", ok_text="确定", danger=False, on_ok=None):
        row = QWidget()
        box = QHBoxLayout(row)
        box.setContentsMargins(0, 4, 0, 0)
        box.setSpacing(10)
        box.addStretch(1)
        cancel = PillButton(self.pal, cancel_text, "ghost", height=34, min_width=88)
        cancel.clicked.connect(self.reject)
        box.addWidget(cancel)
        ok = PillButton(self.pal, ok_text, "danger" if danger else "primary",
                        height=34, min_width=96)
        if on_ok is not None:
            ok.clicked.connect(on_ok)
        ok.clicked.connect(self.accept)
        box.addWidget(ok)
        return row, ok


def _field(pal, text="", password=False):
    edit = QLineEdit(text)
    edit.setFont(base.font(10.5))
    if password:
        edit.setEchoMode(QLineEdit.Password)
    edit.setMinimumHeight(38)
    edit.setStyleSheet(
        "QLineEdit { background: %s; border: 1px solid %s; border-radius: 10px;"
        " padding: 6px 10px; color: %s; selection-background-color: %s; }"
        "QLineEdit:focus { border-color: %s; }"
        % (pal["card_soft"], pal["border_soft"], pal["text"], pal["accent"], pal["accent"])
    )
    return edit


def ask_text(parent, pal, title, label, default="", password=False,
             ok_text="确定", cancel_text="取消"):
    """Return the entered text, or "" when cancelled."""
    dialog = GlassDialog(parent, pal, title, width=430)
    dialog.body.addWidget(dialog.label(label))
    edit = _field(pal, default, password=password)
    dialog.body.addWidget(edit)
    result = {"text": ""}

    def submit():
        result["text"] = edit.text().strip()
        dialog.accept()

    row, _ok = dialog.buttons(cancel_text, ok_text, on_ok=submit)
    dialog.body.addWidget(row)
    edit.returnPressed.connect(submit)
    edit.selectAll()
    edit.setFocus()
    dialog.exec()
    return result["text"]


def confirm(parent, pal, title, text, ok_text="确定", danger=False):
    dialog = GlassDialog(parent, pal, title, width=430)
    dialog.body.addWidget(dialog.label(text))
    row, _ = dialog.buttons("取消", ok_text, danger=danger)
    dialog.body.addWidget(row)
    return dialog.exec() == QDialog.Accepted


def show_qr(parent, pal, name, pixmap, hint=""):
    dialog = GlassDialog(parent, pal, name or "账号二维码", width=340)
    pic = QLabel()
    pic.setPixmap(pixmap)
    pic.setAlignment(Qt.AlignCenter)
    dialog.body.addWidget(pic)
    if hint:
        text = dialog.label(hint, faint=True)
        text.setAlignment(Qt.AlignCenter)
        dialog.body.addWidget(text)
    close = PillButton(pal, "关闭", "ghost", height=32, min_width=88)
    close.clicked.connect(dialog.accept)
    row = QWidget()
    box = QHBoxLayout(row)
    box.setContentsMargins(0, 0, 0, 0)
    box.addStretch(1)
    box.addWidget(close)
    dialog.body.addWidget(row)
    dialog.exec()


def show_lan(parent, pal, url, code, hint=""):
    dialog = GlassDialog(parent, pal, "局域网分享", width=460)
    if hint:
        dialog.body.addWidget(dialog.label(hint))
    link = QLabel(url)
    link.setFont(base.mono(12))
    link.setTextInteractionFlags(Qt.TextSelectableByMouse)
    link.setStyleSheet(
        "background: %s; border-radius: 10px; padding: 10px 12px; color: %s;"
        % (pal["card_soft"], pal["accent"])
    )
    dialog.body.addWidget(link)
    dialog.body.addWidget(dialog.label("配对码 %s  ·  关掉这个窗口就停止分享" % code, faint=True))
    close = PillButton(pal, "停止分享", "ghost", height=32, min_width=96)
    close.clicked.connect(dialog.accept)
    row = QWidget()
    box = QHBoxLayout(row)
    box.setContentsMargins(0, 0, 0, 0)
    box.addStretch(1)
    box.addWidget(close)
    dialog.body.addWidget(row)
    dialog.exec()

class _MenuRow(QWidget):
    """One action in an action sheet: bold title, faint hint, hover tint."""

    def __init__(self, pal, text, hint, danger, on_click):
        super().__init__()
        self._on_click = on_click
        self.setObjectName("menuRow")
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet(
            "#menuRow { background: transparent; border-radius: 10px; }"
            "#menuRow:hover { background: %s; }" % pal["card_soft"]
        )
        box = QVBoxLayout(self)
        box.setContentsMargins(12, 8, 12, 8)
        box.setSpacing(2)
        title = QLabel(text)
        title.setFont(base.font(10.5, bold=True))
        title.setStyleSheet(
            "background: transparent; color: %s;" % (pal["err"] if danger else pal["text"])
        )
        box.addWidget(title)
        if hint:
            sub = QLabel(hint)
            sub.setFont(base.font(9))
            sub.setWordWrap(True)
            sub.setStyleSheet("background: transparent; color: %s;" % pal["text_faint"])
            box.addWidget(sub)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._on_click()
        super().mouseReleaseEvent(event)


class _MenuDivider(QFrame):
    """Thin line between menu entries, so two similar items never blur together."""

    def __init__(self, pal, margins=(10, 2, 10, 2)):
        super().__init__()
        self.setFixedHeight(1)
        self.setContentsMargins(*margins)
        self.setStyleSheet("background: %s;" % pal["border_soft"])


class _MenuPopup(QWidget):
    """Context menu drawn as a card, anchored to the button that opened it.

    Using a real popup instead of a centred dialog keeps it visually attached to
    the row (it disappears on any outside click, like a native menu).
    """

    def __init__(self, anchor, pal, title, subtitle, items):
        super().__init__(anchor)
        self.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._anchor = anchor

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)
        panel = QWidget(self)
        panel.setObjectName("menuPanel")
        panel.setStyleSheet(
            "#menuPanel { background: %s; border: 1px solid %s; border-radius: 14px; }"
            % (pal["card"], pal["border_soft"])
        )
        shadow = QGraphicsDropShadowEffect(panel)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(12, 22, 40, 84))
        panel.setGraphicsEffect(shadow)
        outer.addWidget(panel)

        box = QVBoxLayout(panel)
        box.setContentsMargins(8, 8, 8, 8)
        box.setSpacing(0)
        head = QLabel(title)
        head.setFont(base.font(10, bold=True))
        head.setStyleSheet("background: transparent; color: %s;" % pal["text"])
        box.addWidget(head)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setWordWrap(True)
            sub.setFont(base.font(9))
            sub.setStyleSheet("background: transparent; color: %s;" % pal["text_faint"])
            box.addWidget(sub)
        box.addWidget(_MenuDivider(pal, (4, 8, 4, 6)))

        first = True
        for text, hint, danger, callback in items:
            if not first:
                box.addWidget(_MenuDivider(pal))
            first = False
            row = _MenuRow(pal, text, hint, danger,
                           lambda cb=callback: self._run(cb))
            box.addWidget(row)
        self.setFixedWidth(296)

    def _run(self, callback):
        self.close()
        QTimer.singleShot(0, callback)

    def show_at(self, at=None):
        self.adjustSize()
        if at is not None:
            screen = QGuiApplication.screenAt(at) or QGuiApplication.primaryScreen()
            area = screen.availableGeometry()
            x = min(max(at.x(), area.left() + 6), area.right() - self.width() - 6)
            y = at.y()
            if y + self.height() > area.bottom() - 6:
                y = at.y() - self.height() - 6
            self.move(x, y)
            self.show()
            return
        anchor = self._anchor
        top_right = anchor.mapToGlobal(QPoint(anchor.width(), anchor.height() + 6))
        point = QPoint(top_right.x() - self.width(), top_right.y())
        screen = QGuiApplication.screenAt(point) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        x = min(max(point.x(), area.left() + 6), area.right() - self.width() - 6)
        y = point.y()
        if y + self.height() > area.bottom() - 6:
            y = anchor.mapToGlobal(QPoint(0, 0)).y() - self.height() - 6
        self.move(x, y)
        self.show()


def action_sheet(anchor, pal, title, subtitle, items, at=None):
    """App-styled replacement for QMenu, anchored under the button or at a point.

    items: (title, hint, danger, callback) tuples; the callback runs after close.
    """
    popup = _MenuPopup(anchor, pal, title, subtitle, items)
    popup.show_at(at)
    return popup


class _UpdateDialog(GlassDialog):
    """Update card; a forced build refuses every way of closing it."""

    def __init__(self, parent, pal, title, width, forced):
        self.forced = forced
        super().__init__(parent, pal, title, width)
        if forced:
            self.close_btn.hide()

    def reject(self):
        if self.forced:
            return
        super().reject()

    def closeEvent(self, event):
        if self.forced:
            event.ignore()
            return
        super().closeEvent(event)


def _update_dialog(parent, pal, version, forced=False, on_install=None, on_web=None):
    dialog = _UpdateDialog(
        parent, pal,
        ("必须更新到 %s" if forced else "发现新版本 %s") % version,
        440, forced)

    text = ("这一版修的是重要问题（安全或数据相关），旧版会一直带着它跑，"
            "所以不能跳过。装好之后账号库、备份和导出路径都不动。"
            if forced else
            "可以直接在这里下载覆盖安装，账号库和导出文件夹里的 key 都不会动。")
    dialog.body.addWidget(dialog.label(text))

    steps = (
        ("点「立即更新」", "安装包在程序里下载，完成后自动替换并重启。"),
        ("按提示确认", "Windows 若弹「未知发布者」，点「更多信息 → 仍要运行」。"),
        ("装好直接打开", "账号、备份、导出路径都还在原地。"),
    )
    for index, (head, detail) in enumerate(steps, start=1):
        step = QWidget()
        box = QVBoxLayout(step)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(1)
        line = QLabel("%d. %s" % (index, head))
        line.setFont(base.font(9.8, bold=True))
        line.setStyleSheet("background: transparent; color: %s;" % pal["text"])
        box.addWidget(line)
        note = QLabel(detail)
        note.setFont(base.font(9))
        note.setWordWrap(True)
        note.setStyleSheet("background: transparent; color: %s;" % pal["text_faint"])
        box.addWidget(note)
        dialog.body.addWidget(step)

    row = QWidget()
    box = QHBoxLayout(row)
    box.setContentsMargins(0, 4, 0, 0)
    box.setSpacing(10)
    if on_web is not None:
        web = PillButton(pal, "去网页下载", "ghost", height=34, min_width=104)
        web.clicked.connect(lambda: (dialog.accept(), on_web()))
        box.addWidget(web)
    box.addStretch(1)
    if not forced:
        later = PillButton(pal, "稍后再说", "ghost", height=34, min_width=88)
        later.clicked.connect(dialog.reject)
        box.addWidget(later)
    if on_install is not None:
        go = PillButton(pal, "立即更新", "primary", height=34, min_width=112)
        go.clicked.connect(lambda: (dialog.accept(), on_install()))
        box.addWidget(go)
    dialog.body.addWidget(row)
    return dialog


def update_prompt(parent, pal, version, forced=False, on_install=None, on_web=None):
    _update_dialog(parent, pal, version, forced=forced,
                   on_install=on_install, on_web=on_web).exec()


DISCLAIMER_TEXT = (
    "1. 本工具只做一件事：把游戏目录里的 AuthKey 文件复制出来备份，需要时再复制回去。"
    "不修改游戏数据、不上传任何内容、不联网（只有「检查更新」会访问 GitHub）。"
    "\n\n2. AuthKey 等同于账号密码。任何人拿到这个文件，就能直接登录你的账号，而且你无法察觉。"
    "请不要把 key 发给别人、发到群里、传到网盘或公开仓库。"
    "\n\n3. 导入时本工具会先停掉游戏，把游戏里正在用的 key 备份进账号库（设置了保存位置时，"
    "还会在「保存位置/游戏名/导入前备份 …」里写一份文件），再写入你选择的 key。"
    "备份请自己保管好；换机、重装、清数据前，建议再手动导出一份。"
    "\n\n4. 导入会覆盖游戏当前登录的账号。如果原 key 没有备份又被覆盖，账号可能无法找回，"
    "且本工具无法协助恢复。"
    "\n\n5. 本工具与 Lifewonders 无任何关系，是非官方第三方工具。使用本工具导致的账号丢失、"
    "封禁、数据异常等后果，由使用者自行承担。"
    "\n\n6. 请勿将本工具用于盗号、买卖或共享账号等违反游戏条款的行为。"
    "\n\n继续使用即表示你已阅读、理解并接受以上全部内容。"
)

TIP_STEPS = (
    ("文件存一份", "导出的 AuthKey.txt（或 .hak 包）别删，按游戏各存一个文件夹。"),
    ("电脑和手机各存一份", "再用另一端提取一次，或把文件拷到另一台设备；网盘、邮箱各放一份更稳。"),
    ("动设备之前先确认", "换机、重装、清数据、刷机之前，先确认手机和电脑这两份都还在。"),
)


def _scroll_style(pal):
    return (
        "QScrollArea { border: none; background: transparent; }"
        "QScrollArea > QWidget > QWidget { background: transparent; }"
        "QScrollBar:vertical { background: transparent; width: 8px; margin: 0; }"
        "QScrollBar::handle:vertical { background: %s; border-radius: 4px; min-height: 24px; }"
        "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
        % pal["border"]
    )


def _disclaimer_dialog(parent, pal):
    dialog = GlassDialog(parent, pal, "免责声明 · 请先读完", width=560)
    dialog.close_btn.hide()

    view = QScrollArea()
    view.setWidgetResizable(True)
    view.setFixedHeight(320)
    view.setStyleSheet(_scroll_style(pal))
    body = QLabel(DISCLAIMER_TEXT)
    body.setWordWrap(True)
    body.setAlignment(Qt.AlignLeft | Qt.AlignTop)
    body.setFont(base.font(9.5))
    body.setContentsMargins(2, 2, 10, 2)
    body.setStyleSheet("background: transparent; color: %s;" % pal["text_muted"])
    view.setWidget(body)
    dialog.body.addWidget(view)

    tip = dialog.label("请阅读到最底部，倒计时结束后才能点「同意」", faint=True)
    dialog.body.addWidget(tip)

    row = QWidget()
    box = QHBoxLayout(row)
    box.setContentsMargins(0, 4, 0, 0)
    box.setSpacing(10)
    box.addStretch(1)
    out = PillButton(pal, "退出", "ghost", height=34, min_width=88)
    box.addWidget(out)
    ok = PillButton(pal, "同意（10）", "primary", height=34, min_width=120)
    ok.setEnabled(False)
    box.addWidget(ok)
    dialog.body.addWidget(row)

    state = {"left": 10, "bottom": False, "accepted": False}

    def refresh():
        ready = state["left"] <= 0 and state["bottom"]
        if state["left"] > 0:
            ok.setText("同意（%d）" % state["left"])
        else:
            ok.setText("同意" if state["bottom"] else "请先读到底部")
        ok.setEnabled(ready)
        if ready:
            tip.setText("可以点「同意」了")
        elif state["bottom"]:
            tip.setText("还需等待 %d 秒" % state["left"])
        elif state["left"] > 0:
            tip.setText("请阅读到最底部，倒计时结束后才能点「同意」（还剩 %d 秒）" % state["left"])
        else:
            tip.setText("请阅读到最底部后才能点「同意」")

    timer = QTimer(dialog)
    timer.setInterval(1000)

    def tick():
        state["left"] = max(0, state["left"] - 1)
        refresh()
        if state["left"] <= 0:
            timer.stop()

    timer.timeout.connect(tick)
    timer.start()

    bar = view.verticalScrollBar()

    def on_scroll(value):
        if bar.maximum() <= 0 or value >= bar.maximum() - 2:
            state["bottom"] = True
            refresh()

    bar.valueChanged.connect(on_scroll)
    QTimer.singleShot(80, lambda: on_scroll(bar.value()))

    def agree():
        state["accepted"] = True
        dialog.accept()

    ok.clicked.connect(agree)
    out.clicked.connect(dialog.reject)
    return dialog, state


def disclaimer_dialog(parent, pal):
    """True when the user read to the bottom, waited, and agreed."""
    dialog, state = _disclaimer_dialog(parent, pal)
    dialog.exec()
    return bool(state["accepted"])


def _tip_dialog(parent, pal):
    dialog = GlassDialog(parent, pal, "这个 key 极其重要，请先读完", width=520)
    dialog.close_btn.hide()
    dialog.body.addWidget(dialog.label(
        "它是这个账号唯一的登录凭证。丢了、被覆盖了，号就没了——"
        "官方找回很麻烦，很多情况找不回来。"))
    for index, (title, text) in enumerate(TIP_STEPS, 1):
        block = QWidget()
        lay = QVBoxLayout(block)
        lay.setContentsMargins(0, 2, 0, 2)
        lay.setSpacing(2)
        head = QLabel("%d. %s" % (index, title))
        head.setFont(base.font(10.5, bold=True))
        head.setStyleSheet("background: transparent; color: %s;" % pal["text"])
        detail = QLabel(text)
        detail.setWordWrap(True)
        detail.setFont(base.font(9.5))
        detail.setStyleSheet("background: transparent; color: %s;" % pal["text_muted"])
        lay.addWidget(head)
        lay.addWidget(detail)
        dialog.body.addWidget(block)

    row = QWidget()
    box = QHBoxLayout(row)
    box.setContentsMargins(0, 4, 0, 0)
    box.addStretch(1)
    ok = PillButton(pal, "请先读完（3 秒）", "primary", height=34, min_width=140)
    ok.setEnabled(False)
    box.addWidget(ok)
    dialog.body.addWidget(row)

    left = {"n": 3}
    timer = QTimer(dialog)
    timer.setInterval(1000)

    def tick():
        left["n"] = max(0, left["n"] - 1)
        if left["n"] <= 0:
            timer.stop()
            ok.setText("我知道了，去保存")
            ok.setEnabled(True)
        else:
            ok.setText("请先读完（%d 秒）" % left["n"])

    timer.timeout.connect(tick)
    timer.start()
    ok.clicked.connect(dialog.accept)
    return dialog


def export_tip(parent, pal):
    dialog = _tip_dialog(parent, pal)
    dialog.exec()
