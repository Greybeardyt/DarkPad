import os
import sys
from PySide6.QtCore import QEvent, Qt, QTimer, QRect, QSize
from PySide6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QPalette,
    QKeySequence,
    QShortcut,
    QIcon,
    QTextCursor,
    QTextListFormat,
    QPainterPath,
    QRegion,
)
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QTextEdit,
    QComboBox,
)

APP_NAME = "DarkPad"

STYLE = """
QWidget {
    background: transparent;
    color: #e8eaed;
    font-family: 'Segoe UI';
    font-size: 10pt;
}
QMainWindow {
    background: transparent;
}
QTabWidget::pane {
    border: 1px solid #2a3037;
    border-radius: 12px;
    top: -1px;
    background: #111417;
}
QTabBar::tab {
    background: #1a1e23;
    color: #d9dde1;
    border: 1px solid #2a3037;
    padding: 8px 14px;
    margin-right: 6px;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
}
QTabBar::tab:selected {
    background: #111417;
    color: #ffffff;
}
QTextEdit {
    background: #0f1215;
    color: #eef2f6;
    border: none;
    padding: 14px;
    selection-background-color: #4c8bf5;
    selection-color: white;
    font-family: 'Segoe UI';
    font-size: 10.5pt;
}
QLabel#TitleLabel {
    font-size: 10.5pt;
    font-weight: 600;
    color: #f3f5f7;
    background: transparent;
}
QWidget#TitleBar {
    background: #171a1f;
    border-top-left-radius: 16px;
    border-top-right-radius: 16px;
    border-bottom: 1px solid #262b31;
}
QWidget#Toolbar {
    background: #14181c;
    border-bottom: 1px solid #222830;
}
QWidget#CentralCard {
    background: #121417;
    border: 1px solid #2a3037;
    border-radius: 18px;
}
QPushButton#ToolbarButton {
    background: #1f242a;
    color: #f2f4f6;
    border: 1px solid #2d343c;
    border-radius: 10px;
    padding: 8px 14px;
}
QPushButton#ToolbarButton:hover {
    background: #262c33;
}
QPushButton#ToolbarButton:pressed {
    background: #20252b;
}
QPushButton#WindowButton {
    min-width: 34px;
    max-width: 34px;
    min-height: 28px;
    max-height: 28px;
    border-radius: 8px;
    padding: 0px;
    background: #1b2026;
    color: #eef2f6;
    border: 1px solid #2b323a;
}
QPushButton#WindowButton:hover {
    background: #252b32;
}
QPushButton#CloseButton {
    min-width: 34px;
    max-width: 34px;
    min-height: 28px;
    max-height: 28px;
    border-radius: 8px;
    padding: 0px;
    background: #1b2026;
    color: #eef2f6;
    border: 1px solid #2b323a;
}
QPushButton#CloseButton:hover {
    background: #a93a3a;
    border: 1px solid #b74848;
}
QLabel#StatusLabel {
    color: #98a2ad;
    padding: 4px 2px;
    background: transparent;
}
QComboBox#StyleCombo {
    background: #1f242a;
    color: #f2f4f6;
    border: 1px solid #2d343c;
    border-radius: 10px;
    padding: 6px 10px;
    min-width: 120px;
}
QComboBox#StyleCombo QAbstractItemView {
    background: #1a1e23;
    color: #f2f4f6;
    selection-background-color: #2c3440;
    border: 1px solid #2d343c;
}
"""

CHECKBOX_OFF = "☐"
CHECKBOX_ON = "☑"


class RichTextEdit(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptRichText(True)
        self.setTabStopDistance(24)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            cursor = self.cursorForPosition(event.position().toPoint())
            block = cursor.block()
            text = block.text()

            if text.startswith(f"{CHECKBOX_OFF} ") or text.startswith(f"{CHECKBOX_ON} "):
                block_rect = self.cursorRect(cursor)
                click_x = event.position().x()

                if click_x <= 38:
                    self.toggle_checkbox(block)
                    event.accept()
                    return

        super().mousePressEvent(event)

    def toggle_checkbox(self, block):
        text = block.text()
        if not (text.startswith(f"{CHECKBOX_OFF} ") or text.startswith(f"{CHECKBOX_ON} ")):
            return

        new_prefix = f"{CHECKBOX_ON} " if text.startswith(f"{CHECKBOX_OFF} ") else f"{CHECKBOX_OFF} "
        rest = text[2:]

        cursor = QTextCursor(block)
        cursor.beginEditBlock()
        cursor.select(QTextCursor.BlockUnderCursor)
        cursor.removeSelectedText()
        cursor.deletePreviousChar()
        cursor.insertText(new_prefix + rest)
        cursor.endEditBlock()


class EditorTab(QWidget):
    def __init__(self, parent, title="Untitled", content="", file_path=None, is_html=False):
        super().__init__()
        self.parent_window = parent
        self.file_path = file_path
        self.base_title = title

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.editor = RichTextEdit()
        if is_html:
            self.editor.setHtml(content)
        else:
            self.editor.setPlainText(content)

        self.editor.document().modificationChanged.connect(self.on_modification_changed)
        self.editor.cursorPositionChanged.connect(self.parent_window.sync_style_combo)
        layout.addWidget(self.editor)

    def display_name(self):
        return os.path.basename(self.file_path) if self.file_path else self.base_title

    def is_dirty(self):
        return self.editor.document().isModified()

    def set_saved(self):
        self.editor.document().setModified(False)

    def text_for_path(self, path):
        ext = os.path.splitext(path)[1].lower()
        if ext in {".html", ".htm"}:
            return self.editor.toHtml()
        return self.editor.toPlainText()

    def on_modification_changed(self, _changed):
        self.parent_window.refresh_tab_title(self)
        self.parent_window.update_status()


class TitleBar(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.setObjectName("TitleBar")
        self.drag_pos = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 10, 8)
        layout.setSpacing(8)

        self.title_label = QLabel(APP_NAME)
        self.title_label.setObjectName("TitleLabel")

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        self.min_btn = QPushButton("−")
        self.min_btn.setObjectName("WindowButton")
        self.min_btn.clicked.connect(self.window.showMinimized)

        self.max_btn = QPushButton("□")
        self.max_btn.setObjectName("WindowButton")
        self.max_btn.clicked.connect(self.toggle_max_restore)

        self.close_btn = QPushButton("✕")
        self.close_btn.setObjectName("CloseButton")
        self.close_btn.clicked.connect(self.window.close)

        for btn in (self.min_btn, self.max_btn, self.close_btn):
            btn.setCursor(Qt.PointingHandCursor)

        layout.addWidget(self.title_label)
        layout.addWidget(spacer)
        layout.addWidget(self.min_btn)
        layout.addWidget(self.max_btn)
        layout.addWidget(self.close_btn)

    def toggle_max_restore(self):
        if self.window.isMaximized():
            self.window.showNormal()
            self.max_btn.setText("□")
        else:
            self.window.showMaximized()
            self.max_btn.setText("❐")
        self.window.update_rounded_mask()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.window.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_pos is not None and event.buttons() & Qt.LeftButton and not self.window.isMaximized():
            self.window.move(event.globalPosition().toPoint() - self.drag_pos)
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.toggle_max_restore()
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_pos = None
        event.accept()


class DarkPad(QMainWindow):
    RESIZE_MARGIN = 8
    WINDOW_RADIUS = 20

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon("darkpad.ico"))
        self.resize(1120, 760)
        self.setMinimumSize(560, 420)
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self._resize_edge = None
        self._resizing = False
        self._drag_start_pos = None
        self._start_geometry = None

        central = QWidget()
        central_layout = QVBoxLayout(central)
        central_layout.setContentsMargins(8, 8, 8, 8)
        central_layout.setSpacing(0)

        self._central = central
        self.card = QWidget()
        self.card.setObjectName("CentralCard")
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        self.titlebar = TitleBar(self)
        card_layout.addWidget(self.titlebar)

        toolbar = QWidget()
        toolbar.setObjectName("Toolbar")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(12, 10, 12, 10)
        toolbar_layout.setSpacing(8)

        self.new_btn = self.make_toolbar_button("New Tab", lambda: self.new_tab())
        self.open_btn = self.make_toolbar_button("Open", self.open_file)
        self.save_btn = self.make_toolbar_button("Save", self.save_file)
        self.save_as_btn = self.make_toolbar_button("Save As", self.save_as_file)
        self.close_tab_btn = self.make_toolbar_button("Close Tab", self.close_current_tab)

        self.bullet_btn = self.make_toolbar_button("• Bullets", self.apply_bullets)
        self.number_btn = self.make_toolbar_button("1. Numbers", self.apply_numbers)
        self.checkbox_btn = self.make_toolbar_button("☐ Checkbox", self.insert_checkbox)

        self.style_combo = QComboBox()
        self.style_combo.setObjectName("StyleCombo")
        self.style_combo.addItems(["Normal", "Header 1", "Header 2", "Header 3", "Small"])
        self.style_combo.currentTextChanged.connect(self.apply_text_style)

        for btn in (
            self.new_btn,
            self.open_btn,
            self.save_btn,
            self.save_as_btn,
            self.close_tab_btn,
            self.bullet_btn,
            self.number_btn,
            self.checkbox_btn,
        ):
            toolbar_layout.addWidget(btn)

        toolbar_layout.addWidget(self.style_combo)
        toolbar_layout.addStretch(1)
        card_layout.addWidget(toolbar)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setMovable(True)
        self.tabs.setTabsClosable(False)
        self.tabs.currentChanged.connect(self.update_status)
        self.tabs.currentChanged.connect(self.sync_style_combo)
        card_layout.addWidget(self.tabs, 1)

        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("StatusLabel")
        status_wrap = QWidget()
        status_layout = QHBoxLayout(status_wrap)
        status_layout.setContentsMargins(14, 8, 14, 10)
        status_layout.addWidget(self.status_label)
        card_layout.addWidget(status_wrap)

        central_layout.addWidget(self.card)
        self.setCentralWidget(central)

        self.setMouseTracking(True)
        self._central.setMouseTracking(True)
        self.card.setMouseTracking(True)
        self._central.installEventFilter(self)
        self.card.installEventFilter(self)

        self.apply_font()
        self.bind_shortcuts()
        self.status_timer = QTimer(self)
        self.status_timer.setSingleShot(True)
        self.status_timer.timeout.connect(self.update_status)
        self.new_tab()
        self.update_rounded_mask()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_rounded_mask()

    def update_rounded_mask(self):
        if self.isMaximized():
            self.clearMask()
            return

        rect = self.rect()
        path = QPainterPath()
        path.addRoundedRect(rect.adjusted(0, 0, -1, -1), self.WINDOW_RADIUS, self.WINDOW_RADIUS)
        region = QRegion(path.toFillPolygon().toPolygon())
        self.setMask(region)

    def apply_font(self):
        font = QFont("Segoe UI", 10)
        QApplication.instance().setFont(font)

    def bind_shortcuts(self):
        self.save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        self.save_shortcut.activated.connect(self.save_file)

        self.bullet_shortcut = QShortcut(QKeySequence("Ctrl+Shift+7"), self)
        self.bullet_shortcut.activated.connect(self.apply_bullets)

        self.number_shortcut = QShortcut(QKeySequence("Ctrl+Shift+8"), self)
        self.number_shortcut.activated.connect(self.apply_numbers)

        self.checkbox_shortcut = QShortcut(QKeySequence("Ctrl+Shift+9"), self)
        self.checkbox_shortcut.activated.connect(self.insert_checkbox)

    def make_toolbar_button(self, text, handler):
        button = QPushButton(text)
        button.setObjectName("ToolbarButton")
        button.setCursor(Qt.PointingHandCursor)
        button.clicked.connect(lambda checked=False: handler())
        return button

    def current_tab(self):
        return self.tabs.currentWidget()

    def current_editor(self):
        tab = self.current_tab()
        return tab.editor if tab else None

    def refresh_tab_title(self, tab_widget):
        index = self.tabs.indexOf(tab_widget)
        if index >= 0:
            suffix = " *" if tab_widget.is_dirty() else ""
            self.tabs.setTabText(index, f"{tab_widget.display_name()}{suffix}")

    def new_tab(self, content="", title="Untitled", file_path=None, is_html=False):
        if isinstance(content, bool) or content is None:
            content = ""
        elif not isinstance(content, str):
            content = str(content)

        tab = EditorTab(self, title=title, content=content, file_path=file_path, is_html=is_html)
        index = self.tabs.addTab(tab, tab.display_name())
        self.tabs.setCurrentIndex(index)
        self.update_status()
        self.sync_style_combo()
        return tab

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open file",
            "",
            "Rich Text (*.html *.htm);;Text Files (*.txt *.md *.log *.json *.py *.csv);;All Files (*.*)",
        )
        if not path:
            return

        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(path, "r", encoding="latin-1") as f:
                content = f.read()
        except Exception as e:
            QMessageBox.critical(self, "Open failed", str(e))
            return

        is_html = os.path.splitext(path)[1].lower() in {".html", ".htm"}
        self.new_tab(content=content, title=os.path.basename(path), file_path=path, is_html=is_html)
        self.update_status(f"Opened {os.path.basename(path)}")

    def write_tab_to_path(self, tab, path):
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(tab.text_for_path(path))
            tab.file_path = path
            tab.base_title = os.path.basename(path)
            tab.set_saved()
            self.refresh_tab_title(tab)
            self.flash_status("Note saved")
            return True
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e))
            return False

    def save_file(self):
        tab = self.current_tab()
        if not tab:
            return
        if tab.file_path:
            self.write_tab_to_path(tab, tab.file_path)
        else:
            self.save_as_file()

    def save_as_file(self):
        tab = self.current_tab()
        if not tab:
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save file",
            tab.file_path or "",
            "Rich Text (*.html);;Text Files (*.txt);;Markdown (*.md);;All Files (*.*)",
        )
        if not path:
            return
        self.write_tab_to_path(tab, path)

    def maybe_save(self, tab):
        if not tab or not tab.is_dirty():
            return True

        name = tab.display_name()
        result = QMessageBox.question(
            self,
            "Unsaved changes",
            f"Save changes to {name}?",
            QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
            QMessageBox.Yes,
        )

        if result == QMessageBox.Cancel:
            return False
        if result == QMessageBox.Yes:
            current = self.tabs.currentWidget()
            self.tabs.setCurrentWidget(tab)
            if tab.file_path:
                ok = self.write_tab_to_path(tab, tab.file_path)
            else:
                self.save_as_file()
                ok = not tab.is_dirty()
            self.tabs.setCurrentWidget(current)
            return ok
        return True

    def close_current_tab(self):
        tab = self.current_tab()
        if not tab:
            return
        if not self.maybe_save(tab):
            return
        index = self.tabs.indexOf(tab)
        self.tabs.removeTab(index)
        tab.deleteLater()
        if self.tabs.count() == 0:
            self.new_tab()
        self.update_status("Tab closed")

    def flash_status(self, message, duration=1400):
        self.status_label.setText(message)
        self.status_timer.start(duration)

    def sync_style_combo(self):
        editor = self.current_editor()
        if not editor:
            return

        size = editor.currentFont().pointSizeF()
        weight = editor.fontWeight()

        self.style_combo.blockSignals(True)
        if weight >= QFont.Bold and size >= 20:
            self.style_combo.setCurrentText("Header 1")
        elif weight >= QFont.Bold and size >= 16:
            self.style_combo.setCurrentText("Header 2")
        elif weight >= QFont.Bold and size >= 13:
            self.style_combo.setCurrentText("Header 3")
        elif size <= 9.5:
            self.style_combo.setCurrentText("Small")
        else:
            self.style_combo.setCurrentText("Normal")
        self.style_combo.blockSignals(False)

    def apply_text_style(self, style_name):
        editor = self.current_editor()
        if not editor:
            return

        style_map = {
            "Normal": (10.5, QFont.Normal),
            "Header 1": (22, QFont.Bold),
            "Header 2": (18, QFont.Bold),
            "Header 3": (14, QFont.Bold),
            "Small": (9, QFont.Normal),
        }
        size, weight = style_map.get(style_name, (10.5, QFont.Normal))

        cursor = editor.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.BlockUnderCursor)
            editor.setTextCursor(cursor)

        fmt = cursor.charFormat()
        fmt.setFontPointSize(size)
        fmt.setFontWeight(weight)
        cursor.mergeCharFormat(fmt)
        editor.mergeCurrentCharFormat(fmt)

    def apply_list_format(self, list_style):
        editor = self.current_editor()
        if not editor:
            return

        cursor = editor.textCursor()
        cursor.beginEditBlock()

        list_fmt = QTextListFormat()
        list_fmt.setStyle(list_style)
        list_fmt.setIndent(1)
        cursor.createList(list_fmt)

        cursor.endEditBlock()

    def apply_bullets(self):
        self.apply_list_format(QTextListFormat.ListDisc)

    def apply_numbers(self):
        self.apply_list_format(QTextListFormat.ListDecimal)

    def insert_checkbox(self):
        editor = self.current_editor()
        if not editor:
            return

        cursor = editor.textCursor()

        if cursor.hasSelection():
            start = cursor.selectionStart()
            end = cursor.selectionEnd()

            temp = QTextCursor(editor.document())
            temp.setPosition(start)
            first_block = temp.blockNumber()

            temp.setPosition(end)
            last_block = temp.blockNumber()

            cursor.beginEditBlock()
            doc = editor.document()

            for block_num in range(first_block, last_block + 1):
                block = doc.findBlockByNumber(block_num)
                if not block.isValid():
                    continue
                text = block.text()
                stripped = text.lstrip()
                if not stripped.startswith(f"{CHECKBOX_OFF} ") and not stripped.startswith(f"{CHECKBOX_ON} "):
                    line_cursor = QTextCursor(block)
                    line_cursor.insertText(f"{CHECKBOX_OFF} ")
            cursor.endEditBlock()
        else:
            cursor.insertText(f"{CHECKBOX_OFF} ")

    def resize_edges_at(self, pos):
        x = pos.x()
        y = pos.y()
        w = self.width()
        h = self.height()
        m = self.RESIZE_MARGIN

        left = x <= m
        right = x >= w - m
        top = y <= m
        bottom = y >= h - m

        if top and left:
            return "top_left"
        if top and right:
            return "top_right"
        if bottom and left:
            return "bottom_left"
        if bottom and right:
            return "bottom_right"
        if left:
            return "left"
        if right:
            return "right"
        if top:
            return "top"
        if bottom:
            return "bottom"
        return None

    def update_cursor_for_edge(self, edge):
        if self.isMaximized():
            self.unsetCursor()
            return
        cursors = {
            "left": Qt.SizeHorCursor,
            "right": Qt.SizeHorCursor,
            "top": Qt.SizeVerCursor,
            "bottom": Qt.SizeVerCursor,
            "top_left": Qt.SizeFDiagCursor,
            "bottom_right": Qt.SizeFDiagCursor,
            "top_right": Qt.SizeBDiagCursor,
            "bottom_left": Qt.SizeBDiagCursor,
        }
        if edge:
            self.setCursor(QCursor(cursors[edge]))
        else:
            self.unsetCursor()

    def handle_resize_press(self, global_pos, local_pos):
        if self.isMaximized():
            return False
        edge = self.resize_edges_at(local_pos)
        if not edge:
            return False
        self._resize_edge = edge
        self._resizing = True
        self._drag_start_pos = global_pos
        self._start_geometry = self.geometry()
        self.update_cursor_for_edge(edge)
        return True

    def handle_resize_move(self, global_pos, local_pos):
        if self._resizing and self._resize_edge and self._drag_start_pos and self._start_geometry:
            delta = global_pos - self._drag_start_pos
            geo = QRect(self._start_geometry)
            min_w = self.minimumWidth()
            min_h = self.minimumHeight()

            if "left" in self._resize_edge:
                new_left = self._start_geometry.left() + delta.x()
                max_left = self._start_geometry.right() - min_w + 1
                geo.setLeft(min(new_left, max_left))
            if "right" in self._resize_edge:
                geo.setWidth(max(min_w, self._start_geometry.width() + delta.x()))
            if "top" in self._resize_edge:
                new_top = self._start_geometry.top() + delta.y()
                max_top = self._start_geometry.bottom() - min_h + 1
                geo.setTop(min(new_top, max_top))
            if "bottom" in self._resize_edge:
                geo.setHeight(max(min_h, self._start_geometry.height() + delta.y()))

            self.setGeometry(geo)
            return True

        self.update_cursor_for_edge(self.resize_edges_at(local_pos))
        return False

    def finish_resize(self, local_pos=None):
        self._resizing = False
        self._resize_edge = None
        self._drag_start_pos = None
        self._start_geometry = None
        if local_pos is None:
            self.unsetCursor()
        else:
            self.update_cursor_for_edge(self.resize_edges_at(local_pos))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.handle_resize_press(
            event.globalPosition().toPoint(), event.position().toPoint()
        ):
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.handle_resize_move(event.globalPosition().toPoint(), event.position().toPoint()):
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.finish_resize(event.position().toPoint())
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):
        if not self._resizing:
            self.unsetCursor()
        super().leaveEvent(event)

    def eventFilter(self, obj, event):
        if obj in (self._central, self.card):
            if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                local_pos = obj.mapTo(self, event.position().toPoint())
                if self.handle_resize_press(event.globalPosition().toPoint(), local_pos):
                    event.accept()
                    return True
            elif event.type() == QEvent.MouseMove:
                local_pos = obj.mapTo(self, event.position().toPoint())
                if self.handle_resize_move(event.globalPosition().toPoint(), local_pos):
                    event.accept()
                    return True
            elif event.type() == QEvent.MouseButtonRelease:
                local_pos = obj.mapTo(self, event.position().toPoint())
                self.finish_resize(local_pos)
        return super().eventFilter(obj, event)

    def update_status(self, message=None):
        if message:
            self.status_label.setText(message)
            return
        tab = self.current_tab()
        if not tab:
            self.status_label.setText("Ready")
            return
        state = "Unsaved changes" if tab.is_dirty() else "Saved"
        self.status_label.setText(f"{tab.display_name()}  •  {state}")

    def closeEvent(self, event):
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            if not self.maybe_save(tab):
                event.ignore()
                return
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(QIcon("darkpad.ico"))
    app.setStyleSheet(STYLE)

    palette = app.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#121417"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#0f1215"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#e8eaed"))
    app.setPalette(palette)

    window = DarkPad()
    window.show()
    sys.exit(app.exec())