import time
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal


class CaptureWorker(QThread):
    hand_ready = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, recognizer, region, interval_ms=1000, parent=None):
        super().__init__(parent)
        self.recognizer = recognizer
        self.region = region
        self.interval_ms = interval_ms
        self.running = True

    def set_region(self, region):
        self.region = region

    def stop(self):
        self.running = False
        self.wait(1000)

    def run(self):
        try:
            import mss
            import cv2
        except ImportError as e:
            self.error.emit(f"缺少依赖: {e}")
            return

        with mss.mss() as sct:
            while self.running:
                if self.region is None or self.region.get("width", 0) <= 0 or self.region.get("height", 0) <= 0:
                    self.msleep(200)
                    continue
                try:
                    img = sct.grab(self.region)
                    arr = np.array(img)
                    # mss returns BGRA, convert to RGB for recognizer
                    rgb = cv2.cvtColor(arr, cv2.COLOR_BGRA2RGB)
                    detections = self.recognizer.recognize_region(rgb)
                    self.hand_ready.emit(detections)
                except Exception as e:
                    self.error.emit(str(e))
                self.msleep(self.interval_ms)
