import os
import cv2
import numpy as np
from collections import defaultdict
from paths import resource_path

# Mapping from template rank characters to DouZero integer values
RANK_MAP = {
    '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
    'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14, '2': 17,
    'X': 20, 'D': 30,
}

DISPLAY_MAP = {
    3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8', 9: '9',
    10: '10', 11: 'J', 12: 'Q', 13: 'K', 14: 'A', 17: '2',
    20: 'X', 30: 'D',
}


def _imread_unicode(path, flags=cv2.IMREAD_UNCHANGED):
    """cv2.imread 不支持非 ASCII 路径，用 numpy.fromfile + imdecode 替代"""
    data = np.fromfile(path, dtype=np.uint8)
    if data.size == 0:
        return None
    return cv2.imdecode(data, flags)


def load_templates(pics_dir=None, prefix='m'):
    if pics_dir is None:
        pics_dir = resource_path('assets/pics')
    templates = {}
    for fname in os.listdir(pics_dir):
        if not fname.lower().endswith('.png'):
            continue
        name, _ = os.path.splitext(fname)
        if not name.startswith(prefix):
            continue
        rank_char = name[len(prefix):]
        if rank_char not in RANK_MAP:
            continue
        path = os.path.join(pics_dir, fname)
        img = _imread_unicode(path, cv2.IMREAD_UNCHANGED)
        if img is None:
            continue
        # Drop alpha channel if present
        if img.shape[2] == 4:
            # Create a white background for alpha
            b, g, r, a = cv2.split(img)
            alpha = a.astype(float) / 255.0
            white = np.ones_like(b, dtype=np.uint8) * 255
            b = (b * alpha + white * (1 - alpha)).astype(np.uint8)
            g = (g * alpha + white * (1 - alpha)).astype(np.uint8)
            r = (r * alpha + white * (1 - alpha)).astype(np.uint8)
            img = cv2.merge([b, g, r])
        templates[RANK_MAP[rank_char]] = img
    return templates


class CardRecognizer:
    def __init__(self, pics_dir=None, prefix='m', threshold=0.8):
        if pics_dir is None:
            pics_dir = resource_path('assets/pics')
        self.pics_dir = pics_dir
        self.prefix = prefix
        self.threshold = threshold
        self.templates = load_templates(pics_dir, prefix)
        if not self.templates:
            raise ValueError(f'No templates found with prefix {prefix} in {pics_dir}')

    def set_prefix(self, prefix):
        self.prefix = prefix
        self.templates = load_templates(self.pics_dir, prefix)

    def recognize(self, image_bgr):
        """Recognize cards in an OpenCV BGR image.

        Returns a list of dicts: {value, x, y, score}, sorted left-to-right.
        """
        detections = []
        img_h, img_w = image_bgr.shape[:2]
        for value, tmpl in self.templates.items():
            h, w = tmpl.shape[:2]
            if h > img_h or w > img_w:
                continue
            result = cv2.matchTemplate(image_bgr, tmpl, cv2.TM_CCOEFF_NORMED)
            locs = np.where(result >= self.threshold)
            scores = result[locs]
            for y, x, score in zip(locs[0], locs[1], scores):
                detections.append({
                    'value': value,
                    'x': int(x),
                    'y': int(y),
                    'w': w,
                    'h': h,
                    'score': float(score),
                })
        # Keep best-scoring detection in overlapping regions
        detections.sort(key=lambda d: d['score'], reverse=True)
        kept = []
        cx = lambda d: d['x'] + d['w'] / 2
        cy = lambda d: d['y'] + d['h'] / 2
        for d in detections:
            overlap = False
            for k in kept:
                if abs(cx(d) - cx(k)) < min(d['w'], k['w']) * 0.6 and \
                   abs(cy(d) - cy(k)) < min(d['h'], k['h']) * 0.6:
                    overlap = True
                    break
            if not overlap:
                kept.append(d)
        kept.sort(key=lambda d: (d['y'], d['x']))
        return kept

    def recognize_region(self, screenshot_rgb, region=None):
        """screenshot_rgb: PIL Image or numpy RGB. region=(x,y,w,h)."""
        if region is not None:
            x, y, w, h = region
            if hasattr(screenshot_rgb, 'crop'):
                img = screenshot_rgb.crop((x, y, x + w, y + h))
                img = np.array(img)
            else:
                img = screenshot_rgb[y:y + h, x:x + w]
        else:
            if hasattr(screenshot_rgb, 'crop'):
                img = np.array(screenshot_rgb)
            else:
                img = screenshot_rgb
        # Convert RGB -> BGR
        if img.shape[2] == 4:
            img = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
        elif img.shape[2] == 3:
            img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        return self.recognize(img)
