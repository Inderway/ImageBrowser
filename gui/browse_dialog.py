import os
import subprocess

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QListWidget,
    QPushButton,
    QLabel,
    QMessageBox,
    QListWidgetItem,
    QFrame,
    QHBoxLayout,
)
from PyQt6.QtCore import Qt

import config
import filter_engine
import database


class BrowseDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("浏览图片")
        self.setMinimumSize(520, 440)
        self._build_ui()
        self._load_results()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("浏览图片")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #89b4fa; background: transparent;")
        layout.addWidget(title)

        hint = QLabel("选择筛选结果，使用 XnView 打开浏览")
        hint.setStyleSheet("color: #a6adc8; font-size: 12px; background: transparent;")
        layout.addWidget(hint)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #45475a; background: transparent;")
        layout.addWidget(line)

        self.result_list = QListWidget()
        self.result_list.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.result_list, 1)

        self.info_label = QLabel("")
        self.info_label.setStyleSheet("color: #a6adc8; font-size: 12px; background: transparent; padding: 4px 0;")
        layout.addWidget(self.info_label)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        btn_back = QPushButton("返回")
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.clicked.connect(self.reject)
        btn_row.addWidget(btn_back)

        btn_row.addStretch()

        btn_browse = QPushButton("使用 XnView 浏览")
        btn_browse.setObjectName("primaryBtn")
        btn_browse.setMinimumHeight(44)
        btn_browse.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_browse.clicked.connect(self._do_browse)
        btn_row.addWidget(btn_browse)

        layout.addLayout(btn_row)

        self.result_list.currentItemChanged.connect(self._on_item_changed)
        self.result_list.itemDoubleClicked.connect(self._on_double_click)

    def _load_results(self):
        self.results = filter_engine.get_filter_results()
        self.result_list.clear()
        for fn, fp, count in self.results:
            item = QListWidgetItem(f"{fn}  ({count} 张)")
            item.setData(Qt.ItemDataRole.UserRole, (fn, fp, count))
            self.result_list.addItem(item)

    def _on_item_changed(self, current, previous):
        if current:
            data = current.data(Qt.ItemDataRole.UserRole)
            self.info_label.setText(f"共 {data[2]} 张图片")

    def _on_double_click(self, item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if data:
            os.startfile(data[1])

    def _do_browse(self):
        current = self.result_list.currentItem()
        if not current:
            QMessageBox.warning(self, "提示", "请先选择一个筛选结果")
            return
        fn, fp, count = current.data(Qt.ItemDataRole.UserRole)

        cfg = config.load_config()
        xnview_path = cfg.get("xnview_path", "")
        xnview_exe = os.path.join(xnview_path, "xnviewmp.exe")
        if not os.path.isfile(xnview_exe):
            QMessageBox.critical(self, "错误", f"XnView未找到：{xnview_exe}\n请检查设置")
            return

        subprocess.Popen([xnview_exe, "-filelist", fp])
        database.log_browse(fn, count)
        self.info_label.setStyleSheet("color: #a6e3a1; font-size: 12px; background: transparent; padding: 4px 0;")
        self.info_label.setText(f"已浏览：{fn}")
