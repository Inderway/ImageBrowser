from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QGroupBox,
    QFormLayout,
    QFrame,
    QPushButton,
    QMessageBox,
)
from PyQt6.QtCore import Qt

import statistics
import database


class StatsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("统计信息")
        self.setMinimumWidth(440)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("统计信息")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #89b4fa; background: transparent;")
        layout.addWidget(title)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #45475a; background: transparent;")
        layout.addWidget(line)

        stats = statistics.get_statistics()

        grp = QGroupBox("图片库统计")
        form = QFormLayout()
        form.setSpacing(10)

        stat_items = [
            ("图片库文件数量:", str(stats["total_images"])),
            ("已筛选图片数量:", str(stats["filtered_images"])),
            ("已浏览图片数量:", str(stats["browsed_images"])),
            ("浏览次数:", str(stats["browse_sessions"])),
            ("标签数量:", str(stats["tag_count"])),
        ]

        self.stat_labels = []
        for label_text, value_text in stat_items:
            val = QLabel(value_text)
            val.setStyleSheet("color: #89b4fa; font-weight: bold; font-size: 15px; background: transparent;")
            form.addRow(label_text, val)
            self.stat_labels.append(val)

        grp.setLayout(form)
        layout.addWidget(grp)

        layout.addStretch()

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        btn_back = QPushButton("返回")
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.clicked.connect(self.reject)
        btn_row.addWidget(btn_back)

        btn_reset = QPushButton("重置统计数据")
        btn_reset.setObjectName("dangerBtn")
        btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset.clicked.connect(self._reset_stats)
        btn_row.addWidget(btn_reset)

        btn_row.addStretch()

        btn_close = QPushButton("关闭")
        btn_close.setObjectName("primaryBtn")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.accept)
        btn_row.addWidget(btn_close)

        layout.addLayout(btn_row)

    def _reset_stats(self):
        reply = QMessageBox.question(
            self, "确认重置", "确定要清除所有浏览记录和已访问状态吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            database.reset_visited()
            conn = database.get_conn()
            conn.execute("DELETE FROM browse_log")
            conn.commit()
            conn.close()
            self._refresh_stats()

    def _refresh_stats(self):
        stats = statistics.get_statistics()
        self.stat_labels[0].setText(str(stats["total_images"]))
        self.stat_labels[1].setText(str(stats["filtered_images"]))
        self.stat_labels[2].setText(str(stats["browsed_images"]))
        self.stat_labels[3].setText(str(stats["browse_sessions"]))
        self.stat_labels[4].setText(str(stats["tag_count"]))
