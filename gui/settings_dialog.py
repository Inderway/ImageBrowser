import os

from PyQt6.QtWidgets import (
    QDialog,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QHBoxLayout,
    QWidget,
    QProgressDialog,
    QVBoxLayout,
    QLabel,
    QFrame,
)
from PyQt6.QtCore import Qt

import config
import database
import scanner


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置")
        self.setMinimumWidth(560)
        self.cfg = config.load_config()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("设置")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #89b4fa; background: transparent;")
        layout.addWidget(title)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #45475a; background: transparent;")
        layout.addWidget(line)

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.parent_path_edit = QLineEdit(self.cfg.get("parent_path", ""))
        btn_parent = QPushButton("浏览...")
        btn_parent.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_parent.clicked.connect(self._choose_parent)
        row_parent = QHBoxLayout()
        row_parent.addWidget(self.parent_path_edit, 1)
        row_parent.addWidget(btn_parent)
        w_parent = QWidget()
        w_parent.setLayout(row_parent)
        form.addRow("图片库文件夹:", w_parent)

        self.buffer_path_edit = QLineEdit(self.cfg.get("img_buffer_path", ""))
        btn_buffer = QPushButton("浏览...")
        btn_buffer.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_buffer.clicked.connect(self._choose_buffer)
        row_buffer = QHBoxLayout()
        row_buffer.addWidget(self.buffer_path_edit, 1)
        row_buffer.addWidget(btn_buffer)
        w_buffer = QWidget()
        w_buffer.setLayout(row_buffer)
        form.addRow("缓冲区路径:", w_buffer)

        self.xnview_path_edit = QLineEdit(self.cfg.get("xnview_path", ""))
        btn_xnview = QPushButton("浏览...")
        btn_xnview.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_xnview.clicked.connect(self._choose_xnview)
        row_xnview = QHBoxLayout()
        row_xnview.addWidget(self.xnview_path_edit, 1)
        row_xnview.addWidget(btn_xnview)
        w_xnview = QWidget()
        w_xnview.setLayout(row_xnview)
        form.addRow("XnView路径:", w_xnview)

        self.batch_spin = QSpinBox()
        self.batch_spin.setRange(1, 10000)
        self.batch_spin.setValue(self.cfg.get("batch_size", 200))
        form.addRow("单次筛选量:", self.batch_spin)

        self.ext_spin = QSpinBox()
        self.ext_spin.setRange(1, 100)
        self.ext_spin.setValue(self.cfg.get("extension_length", 2))
        form.addRow("扩展长度:", self.ext_spin)

        layout.addLayout(form)

        line2 = QFrame()
        line2.setFrameShape(QFrame.Shape.HLine)
        line2.setStyleSheet("color: #45475a; background: transparent;")
        layout.addWidget(line2)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        btn_back = QPushButton("返回")
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.clicked.connect(self.reject)
        btn_row.addWidget(btn_back)

        btn_reset = QPushButton("重置图片库")
        btn_reset.setObjectName("dangerBtn")
        btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset.clicked.connect(self._reset_library)
        btn_row.addWidget(btn_reset)

        btn_row.addStretch()

        btn_save = QPushButton("保存")
        btn_save.setObjectName("primaryBtn")
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.clicked.connect(self._save)
        btn_row.addWidget(btn_save)

        layout.addLayout(btn_row)

    def _choose_parent(self):
        d = QFileDialog.getExistingDirectory(self, "选择图片库文件夹")
        if d:
            self.parent_path_edit.setText(d)

    def _choose_buffer(self):
        d = QFileDialog.getExistingDirectory(self, "选择图片缓冲区路径")
        if d:
            self.buffer_path_edit.setText(d)

    def _choose_xnview(self):
        d = QFileDialog.getExistingDirectory(self, "选择XnView路径")
        if d:
            self.xnview_path_edit.setText(d)

    def _reset_library(self):
        reply = QMessageBox.question(
            self,
            "确认重置",
            "重置将同步图片库目录结构至缓冲区并刷新图片库记录，是否继续？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        parent_path = self.parent_path_edit.text().strip()
        buffer_path = self.buffer_path_edit.text().strip()
        if not parent_path or not os.path.isdir(parent_path):
            QMessageBox.warning(self, "错误", "图片库文件夹路径无效")
            return

        progress = QProgressDialog("正在重置图片库...", None, 0, 0, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.show()

        scanner.sync_buffer(parent_path, buffer_path)
        scanner.scan_library(parent_path)
        scanner.sync_buffer_structure(parent_path, buffer_path)

        progress.close()
        QMessageBox.information(self, "完成", "图片库重置完成！")

    def _save(self):
        self.cfg["parent_path"] = self.parent_path_edit.text().strip()
        self.cfg["img_buffer_path"] = self.buffer_path_edit.text().strip()
        self.cfg["xnview_path"] = self.xnview_path_edit.text().strip()
        self.cfg["batch_size"] = self.batch_spin.value()
        self.cfg["extension_length"] = self.ext_spin.value()
        config.save_config(self.cfg)
        self.accept()
