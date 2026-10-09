"""Headless tests for the add/edit task dialog."""
import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from planner_pro.dialogs import TaskDialog  # noqa: E402
from planner_pro.i18n import Language, format_duration, language  # noqa: E402
from planner_pro.styles import APP_STYLESHEET  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(APP_STYLESHEET)
    return app


@pytest.fixture(autouse=True)
def reset_language():
    language.set(Language.ENGLISH)
    yield
    language.set(Language.ENGLISH)


@pytest.mark.parametrize("lang", [Language.ENGLISH, Language.PERSIAN])
def test_dialog_is_frameless_and_inputs_have_room(qapp, lang):
    language.set(lang)
    dlg = TaskDialog("کلاس Data Science", "09:00", "10:30")
    dlg.show()
    qapp.processEvents()

    assert dlg.windowFlags() & Qt.WindowType.FramelessWindowHint
    # The old 28px-high field clipped Persian text.
    assert dlg.input_title.height() >= 44
    assert dlg.get_data() == ("کلاس Data Science", "09:00", "10:30")


def test_persian_dialog_is_right_to_left(qapp):
    language.set(Language.PERSIAN)
    assert TaskDialog().layoutDirection() == Qt.LayoutDirection.RightToLeft
    language.set(Language.ENGLISH)
    assert TaskDialog().layoutDirection() == Qt.LayoutDirection.LeftToRight


def test_empty_title_is_rejected(qapp):
    dlg = TaskDialog("   ", "09:00", "10:00")
    dlg.accept()
    assert dlg.result() == 0
    assert dlg.input_title.property("error") is True

    dlg.input_title.setText("write report")      # typing clears the error state
    assert dlg.input_title.property("error") is False
    dlg.accept()
    assert dlg.result() == 1


def test_end_must_be_after_start(qapp):
    dlg = TaskDialog("task", "14:00", "13:00")
    assert dlg.status.property("error") is True
    dlg.accept()
    assert dlg.result() == 0

    dlg.end_time.setTime(dlg.start_time.time().addSecs(3600))
    assert dlg.status.property("error") is False
    dlg.accept()
    assert dlg.result() == 1
    assert dlg.get_data() == ("task", "14:00", "15:00")


def test_format_duration():
    assert format_duration(90) == "1h 30m"
    assert format_duration(45) == "45m"
    assert format_duration(120) == "2h"
    language.set(Language.PERSIAN)
    assert format_duration(90) == "1 ساعت و 30 دقیقه"
