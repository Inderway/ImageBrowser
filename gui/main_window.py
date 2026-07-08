import os

from PyQt6.QtWidgets import (
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QMessageBox,
    QFrame,
    QLabel,
    QHBoxLayout,
    QSpacerItem,
    QSizePolicy,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

import config
import database
import scanner
from gui.settings_dialog import SettingsDialog
from gui.filter_dialog import FilterDialog
from gui.browse_dialog import BrowseDialog
from gui.stats_dialog import StatsDialog


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("图片浏览器")
        self.setMinimumSize(480, 540)
        self.resize(480, 540)
        self._build_ui()
        self._check_config()

    def _build_ui(self):
        central = QWidget()
        central.setObjectName("centralWidget")
        layout = QVBoxLayout(central)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(16)

        title = QLabel("ImageBrowser")
        title.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #89b4fa; background: transparent;")
        layout.addWidget(title)

        subtitle = QLabel("图片筛选与浏览工具")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #a6adc8; font-size: 13px; background: transparent;")
        layout.addWidget(subtitle)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #45475a; background: transparent;")
        layout.addWidget(line)

        layout.addSpacerItem(QSpacerItem(0, 8, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        btn_data = [
            ("设置", self._open_settings, "#primaryBtn"),
            ("筛选", self._open_filter, "#primaryBtn"),
            ("浏览", self._open_browse, "#primaryBtn"),
            ("统计", self._open_stats, "#primaryBtn"),
        ]

        for text, slot, obj_name in btn_data:
            btn = QPushButton(text)
            btn.setObjectName(obj_name)
            btn.setMinimumHeight(52)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(slot)
            layout.addWidget(btn)

        layout.addStretch()
        self.setCentralWidget(central)

    def _check_config(self):
        database.init_db()
        cfg = config.load_config()
        issues = config.validate_paths(cfg)

        if issues:
            need_setup = not cfg.get("parent_path")
            if need_setup:
                QMessageBox.information(
                    self, "首次启动", "欢迎使用图片浏览器！请先进行初始配置。"
                )
            else:
                msg = "以下路径已失效，请重新配置：\n"
                labels = {
                    "parent_path": "图片库文件夹",
                    "img_buffer_path": "图片缓冲区路径",
                    "xnview_path": "XnView路径",
                }
                for i in issues:
                    msg += f"  - {labels.get(i, i)}\n"
                if "parent_path" in issues:
                    msg += "\n图片库路径已变更，需要重新扫描图片库。"
                QMessageBox.warning(self, "路径失效", msg)

            dlg = SettingsDialog(self)
            if dlg.exec():
                self._init_library()

    def _init_library(self):
        cfg = config.load_config()
        parent_path = cfg.get("parent_path", "")
        buffer_path = cfg.get("img_buffer_path", "")

        if not parent_path or not os.path.isdir(parent_path):
            return

        from PyQt6.QtWidgets import QProgressDialog

        progress = QProgressDialog("正在扫描图片库...", None, 0, 0, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.show()

        scanner.sync_buffer(parent_path, buffer_path)
        scanner.scan_library(parent_path)
        scanner.sync_buffer_structure(parent_path, buffer_path)

        progress.close()
        QMessageBox.information(self, "完成", "图片库扫描完成！")

    def _open_settings(self):
        dlg = SettingsDialog(self)
        old_parent = config.load_config().get("parent_path", "")
        if dlg.exec():
            new_parent = config.load_config().get("parent_path", "")
            if new_parent != old_parent:
                self._init_library()

    def _open_filter(self):
        cfg = config.load_config()
        issues = config.validate_paths(cfg)
        if issues:
            QMessageBox.warning(
                self, "提示", "请先在设置中配置有效路径"
            )
            return
        dlg = FilterDialog(self)
        dlg.exec()

    def _open_browse(self):
        cfg = config.load_config()
        issues = config.validate_paths(cfg)
        if issues:
            QMessageBox.warning(
                self, "提示", "请先在设置中配置有效路径"
            )
            return
        dlg = BrowseDialog(self)
        dlg.exec()

    def _open_stats(self):
        dlg = StatsDialog(self)
        dlg.exec()
