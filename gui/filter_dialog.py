from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QPushButton,
    QLabel,
    QMessageBox,
    QListWidgetItem,
    QGroupBox,
    QFrame,
    QProgressDialog,
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
import locale

import database
import filter_engine
import config
import scanner


class SyncThread(QThread):
    finished = pyqtSignal()

    def __init__(self, parent_path, buffer_path):
        super().__init__()
        self.parent_path = parent_path
        self.buffer_path = buffer_path

    def run(self):
        scanner.sync_buffer(self.parent_path, self.buffer_path)
        scanner.scan_library(self.parent_path)
        scanner.sync_buffer_structure(self.parent_path, self.buffer_path)
        self.finished.emit()


class FilterDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("筛选图片")
        self.setMinimumSize(640, 520)
        self.selected_tags = []
        self._sync_dots = 0
        self._sync_timer = QTimer(self)
        self._sync_timer.timeout.connect(self._update_sync_animation)
        self._build_ui()
        self._start_sync()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("筛选图片")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #89b4fa; background: transparent;")
        layout.addWidget(title)

        hint = QLabel("选择标签（可多选），同时选择多级标签取交集")
        hint.setStyleSheet("color: #a6adc8; font-size: 12px; background: transparent;")
        layout.addWidget(hint)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #45475a; background: transparent;")
        layout.addWidget(line)

        row = QHBoxLayout()
        row.setSpacing(12)

        grp1 = QGroupBox("一级标签")
        lay1 = QVBoxLayout(grp1)
        self.list_depth1 = QListWidget()
        self.list_depth1.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        lay1.addWidget(self.list_depth1)
        row.addWidget(grp1)

        grp2 = QGroupBox("二级标签")
        lay2 = QVBoxLayout(grp2)
        self.list_depth2 = QListWidget()
        self.list_depth2.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        lay2.addWidget(self.list_depth2)
        row.addWidget(grp2)

        grp3 = QGroupBox("三级标签")
        lay3 = QVBoxLayout(grp3)
        self.list_depth3 = QListWidget()
        self.list_depth3.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        lay3.addWidget(self.list_depth3)
        row.addWidget(grp3)

        layout.addLayout(row, 1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_select_all = QPushButton("全选")
        btn_select_all.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_select_all.clicked.connect(self._select_all)
        btn_deselect_all = QPushButton("全不选")
        btn_deselect_all.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_deselect_all.clicked.connect(self._deselect_all)
        btn_row.addWidget(btn_select_all)
        btn_row.addWidget(btn_deselect_all)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.result_label = QLabel("")
        self.result_label.setStyleSheet("color: #a6e3a1; font-size: 13px; background: transparent; padding: 4px 0;")
        layout.addWidget(self.result_label)

        line2 = QFrame()
        line2.setFrameShape(QFrame.Shape.HLine)
        line2.setStyleSheet("color: #45475a; background: transparent;")
        layout.addWidget(line2)

        btn_row2 = QHBoxLayout()
        btn_row2.setSpacing(12)

        btn_back = QPushButton("返回")
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.clicked.connect(self.reject)
        btn_row2.addWidget(btn_back)

        btn_reset = QPushButton("重置已访问")
        btn_reset.setObjectName("dangerBtn")
        btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset.clicked.connect(self._reset_visited)
        btn_row2.addWidget(btn_reset)

        btn_row2.addStretch()

        btn_filter = QPushButton("开始筛选")
        btn_filter.setObjectName("primaryBtn")
        btn_filter.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_filter.clicked.connect(self._do_filter)
        btn_row2.addWidget(btn_filter)

        layout.addLayout(btn_row2)

        self.sync_overlay = QLabel("正在同步图片库")
        self.sync_overlay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sync_overlay.setStyleSheet(
            "background-color: rgba(30,30,46,220); color: #89b4fa; font-size: 16px; "
            "font-weight: bold; border-radius: 12px; padding: 24px;"
        )
        self.sync_overlay.setParent(self)
        self.sync_overlay.hide()

    def _start_sync(self):
        cfg = config.load_config()
        parent_path = cfg.get("parent_path", "")
        buffer_path = cfg.get("img_buffer_path", "")
        self.sync_overlay.raise_()
        self.sync_overlay.show()
        self._sync_dots = 0
        self._sync_timer.start(300)
        self._sync_thread = SyncThread(parent_path, buffer_path)
        self._sync_thread.finished.connect(self._on_sync_done)
        self._sync_thread.start()

    def _update_sync_animation(self):
        self._sync_dots = (self._sync_dots + 1) % 4
        dots = "." * self._sync_dots
        self.sync_overlay.setText(f"正在同步图片库{dots}")
        self.sync_overlay.adjustSize()
        x = (self.width() - self.sync_overlay.width()) // 2
        y = (self.height() - self.sync_overlay.height()) // 2
        self.sync_overlay.move(x, y)

    def _on_sync_done(self):
        self._sync_timer.stop()
        self.sync_overlay.hide()
        self._load_tags()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.sync_overlay.isVisible():
            self.sync_overlay.adjustSize()
            x = (self.width() - self.sync_overlay.width()) // 2
            y = (self.height() - self.sync_overlay.height()) // 2
            self.sync_overlay.move(x, y)

    def _load_tags(self):
        self.list_depth1.clear()
        self.list_depth2.clear()
        self.list_depth3.clear()
        tags = database.get_all_tags()
        try:
            locale.setlocale(locale.LC_COLLATE, "chs")
        except locale.Error:
            pass
        tags_sorted = sorted(tags, key=lambda t: (t[1], locale.strxfrm(t[0])))
        for name, depth in tags_sorted:
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, name)
            if depth == 1:
                self.list_depth1.addItem(item)
            elif depth == 2:
                self.list_depth2.addItem(item)
            else:
                self.list_depth3.addItem(item)

    def _select_all(self):
        for lw in (self.list_depth1, self.list_depth2, self.list_depth3):
            for i in range(lw.count()):
                lw.item(i).setSelected(True)

    def _deselect_all(self):
        for lw in (self.list_depth1, self.list_depth2, self.list_depth3):
            for i in range(lw.count()):
                lw.item(i).setSelected(False)

    def _collect_selected_tags(self):
        tags = []
        for lw in (self.list_depth1, self.list_depth2, self.list_depth3):
            for item in lw.selectedItems():
                tag = item.data(Qt.ItemDataRole.UserRole)
                if tag:
                    tags.append(tag)
        return list(set(tags))

    def _reset_visited(self):
        reply = QMessageBox.question(
            self, "确认重置", "确定要将所有图片重置为未访问状态吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            database.reset_visited()
            self.result_label.setText("已重置所有图片为未访问状态")

    def _do_filter(self):
        self.selected_tags = self._collect_selected_tags()
        if not self.selected_tags:
            QMessageBox.warning(self, "提示", "请至少选择一个标签")
            return
        cfg = config.load_config()
        batch_size = cfg.get("batch_size", 200)
        ext_len = cfg.get("extension_length", 2)

        progress = QProgressDialog("正在筛选...", None, 0, 0, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.show()

        list_file, count = filter_engine.filter_images(
            self.selected_tags, batch_size, ext_len
        )

        progress.close()

        if list_file:
            self.result_label.setText(f"筛选完成：{count} 张图片，列表已保存至 {list_file}")
        else:
            self.result_label.setStyleSheet("color: #f38ba8; font-size: 13px; background: transparent; padding: 4px 0;")
            self.result_label.setText("未找到符合条件的未访问图片")
            QMessageBox.information(self, "提示", "未找到符合条件的未访问图片")
