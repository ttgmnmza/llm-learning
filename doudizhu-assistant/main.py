import sys
import os

from PyQt6 import QtWidgets, QtCore, QtGui
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QComboBox,
    QGroupBox, QFileDialog, QMessageBox, QSpinBox, QTableWidget,
    QTableWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt
import numpy as np

from recognizer import CardRecognizer
from ai import DouDizhuAI, parse_cards, cards_to_str
from region_selector import RegionSelector
from capture_worker import CaptureWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("斗地主AI助手")
        self.resize(900, 700)

        self.ai = DouDizhuAI()
        self.recognizer = CardRecognizer(prefix="m")
        self.capture_worker = None
        self.play_history = []

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        role_layout = QHBoxLayout()
        role_layout.addWidget(QLabel("角色:"))
        self.role_combo = QComboBox()
        self.role_combo.addItems(["landlord", "landlord_up", "landlord_down"])
        self.role_combo.currentTextChanged.connect(self._update_last_move_field)
        role_layout.addWidget(self.role_combo)
        role_layout.addStretch()
        layout.addLayout(role_layout)

        hand_group = QGroupBox("我的手牌")
        hand_layout = QVBoxLayout(hand_group)
        self.hand_edit = QLineEdit()
        self.hand_edit.setPlaceholderText("例如: 3 4 5 6 7 10 10 J Q K A 2 X D")
        hand_layout.addWidget(self.hand_edit)
        layout.addWidget(hand_group)

        cap_group = QGroupBox("截图识别手牌")
        cap_layout = QVBoxLayout(cap_group)
        coord_layout = QHBoxLayout()
        coord_layout.addWidget(QLabel("区域 x,y,w,h:"))
        self.cap_x = QSpinBox(); self.cap_x.setRange(0, 9999); self.cap_x.setValue(100)
        self.cap_y = QSpinBox(); self.cap_y.setRange(0, 9999); self.cap_y.setValue(100)
        self.cap_w = QSpinBox(); self.cap_w.setRange(0, 9999); self.cap_w.setValue(800)
        self.cap_h = QSpinBox(); self.cap_h.setRange(0, 9999); self.cap_h.setValue(150)
        for w in [self.cap_x, self.cap_y, self.cap_w, self.cap_h]:
            coord_layout.addWidget(w)
        self.btn_pick = QPushButton("框选识别区域")
        self.btn_pick.clicked.connect(self.pick_region)
        coord_layout.addWidget(self.btn_pick)
        coord_layout.addStretch()
        cap_layout.addLayout(coord_layout)

        btn_layout = QHBoxLayout()
        self.btn_file = QPushButton("从图片文件识别")
        self.btn_file.clicked.connect(self.recognize_from_file)
        self.btn_screen = QPushButton("截取屏幕区域识别")
        self.btn_screen.clicked.connect(self.recognize_from_screen)
        self.btn_live = QPushButton("开始实时识别")
        self.btn_live.setCheckable(True)
        self.btn_live.toggled.connect(self.toggle_live_capture)
        self.combo_prefix = QComboBox()
        self.combo_prefix.addItems(["m", "c", "o", "z"])
        self.combo_prefix.setCurrentText("m")
        self.combo_prefix.currentTextChanged.connect(self.on_prefix_changed)
        btn_layout.addWidget(self.btn_file)
        btn_layout.addWidget(self.btn_screen)
        btn_layout.addWidget(self.btn_live)
        btn_layout.addWidget(QLabel("模板前缀:"))
        btn_layout.addWidget(self.combo_prefix)
        btn_layout.addStretch()
        cap_layout.addLayout(btn_layout)
        layout.addWidget(cap_group)

        last_group = QGroupBox("当前要打的牌 (上家出的牌，留空表示当前轮次你出牌)")
        last_layout = QVBoxLayout(last_group)
        self.last_edit = QLineEdit()
        self.last_edit.setPlaceholderText("例如: 10 10  (有出牌历史时自动填充)")
        last_layout.addWidget(self.last_edit)
        layout.addWidget(last_group)

        hist_group = QGroupBox("出牌历史 (逐轮记录，提升AI精度)")
        hist_layout = QVBoxLayout(hist_group)
        hist_input_layout = QHBoxLayout()
        hist_input_layout.addWidget(QLabel("角色:"))
        self.hist_role = QComboBox()
        self.hist_role.addItems(["地主", "地主上家", "地主下家"])
        hist_input_layout.addWidget(self.hist_role)
        self.hist_edit = QLineEdit()
        self.hist_edit.setPlaceholderText("出的牌，例如: 10 10  或  不出")
        self.hist_edit.returnPressed.connect(self.add_history)
        hist_input_layout.addWidget(self.hist_edit)
        self.btn_add_hist = QPushButton("添加")
        self.btn_add_hist.clicked.connect(self.add_history)
        hist_input_layout.addWidget(self.btn_add_hist)
        self.btn_undo_hist = QPushButton("撤销")
        self.btn_undo_hist.clicked.connect(self.undo_history)
        hist_input_layout.addWidget(self.btn_undo_hist)
        self.btn_clear_hist = QPushButton("清空")
        self.btn_clear_hist.clicked.connect(self.clear_history)
        hist_input_layout.addWidget(self.btn_clear_hist)
        hist_layout.addLayout(hist_input_layout)

        self.hist_table = QTableWidget()
        self.hist_table.setColumnCount(3)
        self.hist_table.setHorizontalHeaderLabels(["序号", "角色", "出牌"])
        self.hist_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        hist_layout.addWidget(self.hist_table)
        layout.addWidget(hist_group)

        opt_group = QGroupBox("牌局信息（可选）")
        opt_layout = QHBoxLayout(opt_group)
        opt_layout.addWidget(QLabel("炸弹数:"))
        self.bomb_spin = QSpinBox(); self.bomb_spin.setRange(0, 99); self.bomb_spin.setValue(0)
        opt_layout.addWidget(self.bomb_spin)
        opt_layout.addWidget(QLabel("剩余牌 地主/上家/下家:"))
        self.left_landlord = QSpinBox(); self.left_landlord.setRange(0, 20); self.left_landlord.setValue(20)
        self.left_up = QSpinBox(); self.left_up.setRange(0, 17); self.left_up.setValue(17)
        self.left_down = QSpinBox(); self.left_down.setRange(0, 17); self.left_down.setValue(17)
        for w in [self.left_landlord, self.left_up, self.left_down]:
            opt_layout.addWidget(w)
        opt_layout.addStretch()
        layout.addWidget(opt_group)

        action_layout = QHBoxLayout()
        self.btn_advise = QPushButton("获取AI推荐")
        self.btn_advise.clicked.connect(self.get_advice)
        action_layout.addWidget(self.btn_advise)
        action_layout.addStretch()
        layout.addLayout(action_layout)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        layout.addWidget(self.result_text)

        self.top_table = QTableWidget()
        self.top_table.setColumnCount(3)
        self.top_table.setHorizontalHeaderLabels(["排名", "推荐出牌", "AI评分"])
        self.top_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.top_table)

        self.statusBar().showMessage("就绪")

    def on_prefix_changed(self, prefix):
        self.recognizer.set_prefix(prefix)

    def pick_region(self):
        """打开全屏遮罩，让用户用鼠标框选识别区域"""
        self._region_selector = RegionSelector()
        self._region_selector.selected.connect(self._on_region_selected)
        self._region_selector.cancelled.connect(lambda: self.statusBar().showMessage("已取消框选"))
        self._region_selector.show()
        self.statusBar().showMessage("请在屏幕上拖拽框选手牌区域，按 Esc 取消")

    def _on_region_selected(self, rect):
        self.cap_x.setValue(rect.x())
        self.cap_y.setValue(rect.y())
        self.cap_w.setValue(rect.width())
        self.cap_h.setValue(rect.height())
        self.statusBar().showMessage(
            f"区域已设置: ({rect.x()}, {rect.y()}, {rect.width()}, {rect.height()})")

    def toggle_live_capture(self, checked):
        if checked:
            region = {
                "left": self.cap_x.value(),
                "top": self.cap_y.value(),
                "width": self.cap_w.value(),
                "height": self.cap_h.value(),
            }
            if region["width"] <= 0 or region["height"] <= 0:
                QMessageBox.warning(self, "错误", "请先设置有效的识别区域")
                self.btn_live.setChecked(False)
                return
            self.capture_worker = CaptureWorker(
                self.recognizer, region, interval_ms=2000)
            self.capture_worker.hand_ready.connect(self._on_hand_ready)
            self.capture_worker.error.connect(self._on_capture_error)
            self.capture_worker.start()
            self.btn_live.setText("停止实时识别")
            self.statusBar().showMessage("实时识别已启动（每2秒刷新一次）")
        else:
            if self.capture_worker:
                self.capture_worker.stop()
                self.capture_worker = None
            self.btn_live.setText("开始实时识别")
            self.statusBar().showMessage("实时识别已停止")

    def _on_hand_ready(self, detections):
        hand = self._detections_to_hand(detections)
        self.hand_edit.setText(cards_to_str(hand))
        self.result_text.append(f"[实时] 识别到 {len(hand)} 张牌: {cards_to_str(hand)}")

    def _on_capture_error(self, msg):
        self.statusBar().showMessage(f"识别错误: {msg}")

    # ---------- 出牌历史 ----------

    POSITION_MAP = {
        "地主": "landlord",
        "地主上家": "landlord_up",
        "地主下家": "landlord_down",
    }
    POSITION_LABEL = {v: k for k, v in POSITION_MAP.items()}

    def add_history(self):
        text = self.hist_edit.text().strip()
        if not text:
            return
        position = self.POSITION_MAP[self.hist_role.currentText()]
        if text in ("不出", "pass", "Pass", "PASS", "不要"):
            move = []
        else:
            try:
                move = parse_cards(text)
            except ValueError as e:
                QMessageBox.warning(self, "输入错误", str(e))
                return
        self.play_history.append((position, move))
        self.hist_edit.clear()
        self._update_history_ui()
        self.statusBar().showMessage(f"已记录: {self.POSITION_LABEL[position]} → {cards_to_str(move) if move else '不出'}")

    def undo_history(self):
        if self.play_history:
            removed = self.play_history.pop()
            self._update_history_ui()
            self.statusBar().showMessage(
                f"已撤销: {self.POSITION_LABEL[removed[0]]} → {cards_to_str(removed[1]) if removed[1] else '不出'}")

    def clear_history(self):
        self.play_history.clear()
        self._update_history_ui()
        self.statusBar().showMessage("出牌历史已清空")

    def _update_history_ui(self):
        """刷新历史表格、剩余牌数、炸弹数、上家出牌"""
        # 历史表格
        self.hist_table.setRowCount(len(self.play_history))
        for i, (pos, move) in enumerate(self.play_history):
            self.hist_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.hist_table.setItem(i, 1, QTableWidgetItem(self.POSITION_LABEL[pos]))
            self.hist_table.setItem(i, 2, QTableWidgetItem(
                cards_to_str(move) if move else "不出"))

        # 自动更新剩余牌数
        counts = {"landlord": 20, "landlord_up": 17, "landlord_down": 17}
        for pos, move in self.play_history:
            counts[pos] -= len(move)
        self.left_landlord.setValue(max(0, counts["landlord"]))
        self.left_up.setValue(max(0, counts["landlord_up"]))
        self.left_down.setValue(max(0, counts["landlord_down"]))

        # 自动更新炸弹数
        bomb_num = 0
        for _, move in self.play_history:
            if len(move) == 4 and len(set(move)) == 1:
                bomb_num += 1
            elif 20 in move and 30 in move:
                bomb_num += 1
        self.bomb_spin.setValue(bomb_num)

        # 自动填充"上家出牌"
        self._update_last_move_field()

    def _update_last_move_field(self):
        """根据历史和当前角色，自动推算要接的牌"""
        my_position = self.role_combo.currentText()
        last_move = self._compute_last_move(my_position)
        self.last_edit.setText(cards_to_str(last_move) if last_move else "")

    def _compute_last_move(self, my_position):
        """从历史倒序扫描，找到上一个非自己出的非pass牌"""
        for pos, move in reversed(self.play_history):
            if not move:
                continue
            if pos == my_position:
                return []
            return list(move)
        return []

    def closeEvent(self, event):
        if self.capture_worker:
            self.capture_worker.stop()
            self.capture_worker = None
        event.accept()

    def _detections_to_hand(self, detections):
        return sorted([d["value"] for d in detections])

    def _load_image_bgr(self, path):
        import cv2
        # cv2.imread 不支持非 ASCII 路径，用 fromfile + imdecode 替代
        data = np.fromfile(path, dtype=np.uint8)
        if data.size == 0:
            return None
        img = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
        if img is None:
            return None
        if img.shape[2] == 4:
            b, g, r, a = cv2.split(img)
            alpha = a.astype(float) / 255.0
            white = np.full_like(b, 255)
            b = (b * alpha + white * (1 - alpha)).astype(np.uint8)
            g = (g * alpha + white * (1 - alpha)).astype(np.uint8)
            r = (r * alpha + white * (1 - alpha)).astype(np.uint8)
            img = cv2.merge([b, g, r])
        return img

    def recognize_from_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择截图", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if not path:
            return
        img_bgr = self._load_image_bgr(path)
        if img_bgr is None:
            QMessageBox.warning(self, "错误", "无法读取图片")
            return
        detections = self.recognizer.recognize(img_bgr)
        self._apply_recognized(detections)

    def recognize_from_screen(self):
        try:
            import mss
            import numpy as np
            import cv2
        except ImportError as e:
            QMessageBox.warning(self, "错误", f"缺少依赖: {e}")
            return
        region = {
            "left": self.cap_x.value(),
            "top": self.cap_y.value(),
            "width": self.cap_w.value(),
            "height": self.cap_h.value(),
        }
        with mss.mss() as sct:
            img = sct.grab(region)
            arr = np.array(img)
            rgb = cv2.cvtColor(arr, cv2.COLOR_BGRA2RGB)
            detections = self.recognizer.recognize_region(rgb)
            self._apply_recognized(detections)

    def _apply_recognized(self, detections):
        hand = self._detections_to_hand(detections)
        self.hand_edit.setText(cards_to_str(hand))
        self.result_text.append(f"识别到 {len(hand)} 张牌: {cards_to_str(hand)}")

    def get_advice(self):
        try:
            hand = parse_cards(self.hand_edit.text())
        except ValueError as e:
            QMessageBox.warning(self, "输入错误", str(e))
            return
        try:
            last_move = parse_cards(self.last_edit.text())
        except ValueError as e:
            QMessageBox.warning(self, "输入错误", str(e))
            return

        position = self.role_combo.currentText()
        cards_left = {
            "landlord": self.left_landlord.value(),
            "landlord_up": self.left_up.value(),
            "landlord_down": self.left_down.value(),
        }
        bomb_num = self.bomb_spin.value()

        self.statusBar().showMessage("AI思考中...")
        QApplication.processEvents()
        try:
            # 从历史构建 played_cards
            played_cards = {"landlord": [], "landlord_up": [], "landlord_down": []}
            for pos, move in self.play_history:
                played_cards[pos].extend(move)

            result = self.ai.advise(
                position, hand, last_move=last_move,
                played_cards=played_cards,
                history=list(self.play_history),
                cards_left=cards_left, bomb_num=bomb_num
            )
        except Exception as e:
            QMessageBox.critical(self, "AI错误", str(e))
            self.statusBar().showMessage("AI出错")
            return

        self.result_text.clear()
        self.result_text.append(f"<b>最佳出牌:</b> {cards_to_str(result['best_action'])}")
        self.result_text.append(f"<b>AI评分:</b> {result['best_value']:.4f}")

        top = result["top_actions"]
        self.top_table.setRowCount(len(top))
        for i, (action, value) in enumerate(top):
            self.top_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.top_table.setItem(i, 1, QTableWidgetItem(cards_to_str(action)))
            self.top_table.setItem(i, 2, QTableWidgetItem(f"{value:.4f}"))
        self.statusBar().showMessage("推荐完成")


def main():
    app = QApplication(sys.argv)
    if sys.platform == "win32":
        app.setStyle("fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
