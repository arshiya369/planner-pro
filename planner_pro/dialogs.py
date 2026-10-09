"""Dialogs: add/edit a task and search tasks."""
from PyQt6.QtCore import QPropertyAnimation, QSize, Qt, QDate, QTime, QTimer
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QLayout,
    QLineEdit, QListWidget, QListWidgetItem, QPushButton, QTimeEdit,
    QVBoxLayout, QWidget,
)

from .i18n import format_duration, language, tr
from .icons import make_app_icon, make_icon
from .styles import DIALOG_STYLESHEET


def _repolish(widget):
    """Re-apply the style sheet after a dynamic property changed."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)


class _DragHeader(QWidget):
    """Header strip that moves the whole (frameless) dialog when dragged."""

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.window().windowHandle()
            if handle is not None:
                handle.startSystemMove()
        super().mousePressEvent(event)


class TaskDialog(QDialog):
    """Create a new task, or edit one when initial values are given.

    Frameless card with its own header, so it matches the dark theme instead
    of the standard Windows title bar.
    """

    def __init__(self, title="", start="12:00", end="13:00", editing=False, parent=None):
        super().__init__(parent)
        window_title = tr("edit_dialog_title" if editing else "add_dialog_title")
        self.setWindowIcon(make_app_icon())
        self.setWindowTitle(window_title)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(DIALOG_STYLESHEET)
        if language.is_persian():
            self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        # Outer margin leaves room for the drop shadow around the card.
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 24)
        outer.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)

        card = QFrame()
        card.setObjectName("card")
        card.setMinimumWidth(420)
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 170))
        card.setGraphicsEffect(shadow)
        outer.addWidget(card)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        card_layout.addWidget(self._build_header(window_title, editing))
        sep = QFrame()
        sep.setObjectName("sep")
        sep.setFixedHeight(1)
        card_layout.addWidget(sep)
        card_layout.addWidget(self._build_body(title, start, end))

        self._update_status()
        self.input_title.setFocus()

    # ------------------------------------------------------------------ UI
    def _build_header(self, window_title, editing):
        header = _DragHeader()
        header.setObjectName("header")
        row = QHBoxLayout(header)
        row.setContentsMargins(22, 16, 16, 16)
        row.setSpacing(12)

        badge = QLabel()
        badge.setObjectName("badge")
        badge.setFixedSize(38, 38)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setPixmap(
            make_icon("edit" if editing else "plus", color="#a684ff", size=20).pixmap(20, 20)
        )
        row.addWidget(badge)

        title_lbl = QLabel(window_title)
        title_lbl.setObjectName("dialogTitle")
        row.addWidget(title_lbl, 1)

        close_btn = QPushButton()
        close_btn.setObjectName("closeBtn")
        close_btn.setFixedSize(32, 32)
        close_btn.setIcon(make_icon("close", color="#8fa0b2", size=16))
        close_btn.setIconSize(QSize(16, 16))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        close_btn.clicked.connect(self.reject)
        row.addWidget(close_btn)
        return header

    def _build_body(self, title, start, end):
        body = QWidget()
        body.setObjectName("body")
        layout = QVBoxLayout(body)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(6)

        layout.addWidget(self._field_label("field_title"))
        self.input_title = QLineEdit(title)
        self.input_title.setObjectName("titleInput")
        self.input_title.setMinimumHeight(46)
        self.input_title.setPlaceholderText(tr("title_placeholder"))
        self.input_title.textChanged.connect(self._clear_title_error)
        layout.addWidget(self.input_title)
        layout.addSpacing(10)

        times = QHBoxLayout()
        times.setSpacing(14)
        self.start_time = self._make_time_edit(start, QTime(12, 0))
        self.end_time = self._make_time_edit(end, QTime(13, 0))
        for key, edit in (("field_start", self.start_time), ("field_end", self.end_time)):
            col = QVBoxLayout()
            col.setSpacing(6)
            col.addWidget(self._field_label(key))
            col.addWidget(edit)
            times.addLayout(col, 1)
        layout.addLayout(times)

        self.status = QLabel()
        self.status.setObjectName("status")
        self.status.setMinimumHeight(22)
        layout.addWidget(self.status)
        layout.addSpacing(8)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch(1)

        cancel = QPushButton(tr("btn_cancel"))
        cancel.setObjectName("cancelBtn")
        cancel.setAutoDefault(False)
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)

        save = QPushButton(tr("btn_save"))
        save.setObjectName("saveBtn")
        save.setIcon(make_icon("check", color="#ffffff", size=16, stroke=2.4))
        save.setIconSize(QSize(16, 16))
        save.setDefault(True)
        save.setCursor(Qt.CursorShape.PointingHandCursor)
        save.clicked.connect(self.accept)
        buttons.addWidget(save)

        layout.addLayout(buttons)
        return body

    @staticmethod
    def _field_label(key):
        label = QLabel(tr(key).rstrip(":").strip())
        label.setObjectName("fieldLabel")
        return label

    def _make_time_edit(self, value, fallback):
        edit = QTimeEdit()
        edit.setObjectName("timeInput")
        parsed = QTime.fromString(value, "HH:mm")
        edit.setTime(parsed if parsed.isValid() else fallback)
        edit.setDisplayFormat("HH:mm")
        edit.setButtonSymbols(QTimeEdit.ButtonSymbols.NoButtons)
        edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        edit.setMinimumHeight(46)
        edit.timeChanged.connect(self._update_status)
        return edit

    # ----------------------------------------------------------- behaviour
    def _minutes(self):
        return self.start_time.time().secsTo(self.end_time.time()) // 60

    def _update_status(self, *_):
        minutes = self._minutes()
        invalid = minutes <= 0
        if invalid:
            self.status.setText(tr("err_time_order"))
        else:
            self.status.setText(f"{tr('duration_label')}: {format_duration(minutes)}")
        self.status.setProperty("error", invalid)
        _repolish(self.status)

    def _clear_title_error(self, *_):
        if self.input_title.property("error"):
            self.input_title.setProperty("error", False)
            _repolish(self.input_title)
            self._update_status()

    def accept(self):
        if not self.input_title.text().strip():
            self.input_title.setProperty("error", True)
            _repolish(self.input_title)
            self.status.setText(tr("err_title_empty"))
            self.status.setProperty("error", True)
            _repolish(self.status)
            self.input_title.setFocus()
            return
        if self._minutes() <= 0:
            self._update_status()
            self.end_time.setFocus()
            return
        super().accept()

    def showEvent(self, event):
        super().showEvent(event)
        # Qt selects the whole title on open; keep the caret at the end instead
        # so a stray keystroke can't wipe the text.
        QTimer.singleShot(0, self._place_caret)
        # Short fade-in; harmless where window opacity is unsupported.
        self.setWindowOpacity(0.0)
        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade.setDuration(140)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.start()

    def _place_caret(self):
        self.input_title.deselect()
        self.input_title.end(False)

    def get_data(self):
        """(title, start "HH:mm", end "HH:mm")"""
        return (
            self.input_title.text().strip(),
            self.start_time.time().toString("HH:mm"),
            self.end_time.time().toString("HH:mm"),
        )


class SearchDialog(QDialog):
    """Search tasks by title; double-click a result to jump to its day."""

    def __init__(self, db, on_select, parent=None):
        super().__init__(parent)
        self.db = db
        self.on_select = on_select
        self.setWindowIcon(make_app_icon())
        self.setWindowTitle(tr("search_dialog_title"))
        self.setMinimumSize(440, 480)
        self.setStyleSheet("""
            QDialog { background: #0e1318; color: #e8eef4; }
            QLineEdit {
                background:#182029; color:#e8eef4; padding:8px;
                border-radius:8px; border:1px solid #2e3d4d; font-size:14px;
                font-family: 'Cascadia Code', Consolas, monospace;
            }
            QListWidget {
                background:#182029; border-radius:12px; border:1px solid #2e3d4d;
                padding:4px;
            }
            QListWidget::item { padding:8px; border-radius:8px; color:#e8eef4; }
            QListWidget::item:selected { background:#2a3a4a; border:1px solid #8b5cf6; }
        """)

        layout = QVBoxLayout(self)

        search_row = QHBoxLayout()
        icon_lbl = QLabel()
        icon_lbl.setPixmap(make_icon("search", size=20).pixmap(20, 20))
        search_row.addWidget(icon_lbl)
        self.input = QLineEdit()
        self.input.setPlaceholderText(tr("search_placeholder"))
        self.input.textChanged.connect(self.run_search)
        search_row.addWidget(self.input)
        layout.addLayout(search_row)

        self.results_list = QListWidget()
        self.results_list.itemDoubleClicked.connect(self.select_result)
        layout.addWidget(self.results_list)

        hint = QLabel(tr("search_hint"))
        hint.setStyleSheet("color:#8fa0b2; font-size:11px;")
        layout.addWidget(hint)

        self.input.setFocus()
        self.run_search("")

    def run_search(self, text):
        self.results_list.clear()
        rows = self.db.search(text)

        for date_str, title, start, end, done in rows:
            item = QListWidgetItem(f"{date_str}   {start}-{end}   {title}")
            item.setIcon(make_icon(
                "check-circle" if done else "circle",
                color="#34d399" if done else "#8fa0b2", size=14,
            ))
            item.setData(Qt.ItemDataRole.UserRole, date_str)
            self.results_list.addItem(item)

        if not rows:
            item = QListWidgetItem(tr("search_empty"))
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.results_list.addItem(item)

    def select_result(self, item):
        date_str = item.data(Qt.ItemDataRole.UserRole)
        if not date_str:
            return
        self.on_select(QDate.fromString(date_str, "yyyy-MM-dd"))
        self.accept()
