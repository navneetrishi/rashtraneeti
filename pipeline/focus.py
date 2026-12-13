"""Find where the faces are in a story photo, so the cropped picture on the site shows them.

The site shows photos in fixed 16:9 (and 4:3) boxes with object-fit:cover. A tall portrait or a standing
leader cropped around the middle shows a chest and no head. focus() runs OpenCV's ResNet-10 SSD face
detector (pipeline/models, from opencv_3rdparty) on the saved photo and returns a CSS object-position such as
"50% 8%" that keeps the main face (and the faces of the same size beside it) in view, a little above the
middle of the box. Without a face it returns the caller's fallback.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_net = None


def _detector():
    global _net
    if _net is None:
        import cv2
        _net = cv2.dnn.readNetFromCaffe(os.path.join(HERE, "models", "face_deploy.prototxt"),
                                        os.path.join(HERE, "models", "face_res10_fp16.caffemodel"))
    return _net


def faces(path, min_conf=0.6):
    """Face boxes (x0, y0, x1, y1, confidence) as fractions of the image, biggest first."""
    import cv2
    img = cv2.imread(path)
    if img is None:
        return []
    h, w = img.shape[:2]
    net = _detector()
    # The detector sees a 300x300 copy, so small faces in wide or group photos are missed on the whole
    # image alone: also look at overlapping square tiles along the long side.
    side = min(w, h)
    tiles = [(0, 0, w, h)]
    if max(w, h) > 1.3 * side:
        n = int(max(w, h) / side + 1)
        for i in range(n + 1):
            o = int(i * (max(w, h) - side) / n)
            tiles.append((o, 0, o + side, h) if w > h else (0, o, w, o + side))
    if side > 500:  # top half of the photo, where heads usually are, at a closer zoom
        tiles.append((0, 0, w, h // 2) if w <= h else (w // 4, 0, w // 4 + w // 2, h // 2))
    small = cv2.resize(img, (64, 64)).astype("int16")
    grey = abs(small[..., 0] - small[..., 1]).mean() + abs(small[..., 1] - small[..., 2]).mean() < 6
    found = []
    for x0, y0, x1, y1 in tiles:
        crop = img[y0:y1, x0:x1]
        blob = cv2.dnn.blobFromImage(cv2.resize(crop, (300, 300)), 1.0, (300, 300), (104.0, 177.0, 123.0))
        net.setInput(blob)
        det = net.forward()
        tw, th = x1 - x0, y1 - y0
        for k in range(det.shape[2]):
            c = float(det[0, 0, k, 2])
            if c < min_conf:
                continue
            bx0, by0, bx1, by1 = det[0, 0, k, 3:7]
            fx0, fy0 = (x0 + max(0.0, bx0) * tw) / w, (y0 + max(0.0, by0) * th) / h
            fx1, fy1 = (x0 + min(1.0, bx1) * tw) / w, (y0 + min(1.0, by1) * th) / h
            fw, fh = fx1 - fx0, fy1 - fy0
            if fw <= 0 or fh <= 0 or fw * w < 24 or not 0.5 < (fh * h) / (fw * w) < 2.2:
                continue
            if not grey and _skin(img, fx0 * w, fy0 * h, fx1 * w, fy1 * h) < 0.25:
                continue  # round shapes that look like eyes (sockets, buttons), not a face
            found.append((fx0, fy0, fx1, fy1, c))
    # merge the same face seen in several tiles
    out = []
    for f in sorted(found, key=lambda f: -(f[2] - f[0]) * (f[3] - f[1]) * f[4]):
        if not any(_overlap(f, g) > 0.3 for g in out):
            out.append(f)
    if len(out) == 1 and (out[0][1] + out[0][3]) / 2 > 0.72:
        return []  # a lone "face" at the bottom of the photo is nearly always a pattern on a desk or a sign
    return out


def _skin(img, x0, y0, x1, y1):
    """Share of skin-coloured pixels (any skin tone, YCrCb rule) in the middle of a face box."""
    import cv2
    import numpy as np
    cx0, cx1 = int(x0 + (x1 - x0) * 0.25), int(x1 - (x1 - x0) * 0.25)
    cy0, cy1 = int(y0 + (y1 - y0) * 0.3), int(y1 - (y1 - y0) * 0.15)
    patch = img[max(0, cy0):max(cy0 + 1, cy1), max(0, cx0):max(cx0 + 1, cx1)]
    if patch.size == 0:
        return 0.0
    ycc = cv2.cvtColor(patch, cv2.COLOR_BGR2YCrCb)
    cr, cb = ycc[..., 1], ycc[..., 2]
    return float(np.mean((cr >= 133) & (cr <= 180) & (cb >= 70) & (cb <= 130)))


def _overlap(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0.0


def position(size, boxes, box_ratio=16 / 9):
    """CSS object-position that shows boxes (fractions) inside a box_ratio window over an image of size."""
    w, h = size
    if not boxes:
        return ""
    big = max((b[2] - b[0]) * (b[3] - b[1]) for b in boxes)
    keep = [b for b in boxes if (b[2] - b[0]) * (b[3] - b[1]) >= 0.35 * big]  # the main people, not the crowd
    x0 = min(b[0] for b in keep)
    y0 = min(b[1] - 0.35 * (b[3] - b[1]) for b in keep)  # the detector's box starts at the brows: add the hair
    x1, y1 = max(b[2] for b in keep), max(b[3] for b in keep)
    px = py = 50.0
    if h / w > 1 / box_ratio + 0.01:          # taller than the window: choose how far down to look
        v = (w / box_ratio) / h               # visible share of the height
        if y1 - y0 > 0.85 * v:                # a close-up: the whole head cannot fit, so centre on the face
            top = (min(b[1] for b in keep) + y1) / 2 - 0.5 * v
        else:
            top = (y0 + y1) / 2 - 0.4 * v     # faces a little above the middle of the window
            top = min(top, y0 - 0.04 * v)     # with a little room above the top head
        top = max(0.0, min(1 - v, top))
        py = 100 * top / (1 - v)
    elif w / h > box_ratio + 0.01:            # wider than the window: choose how far across to look
        u = (h * box_ratio) / w
        left = max(0.0, min(1 - u, (x0 + x1) / 2 - u / 2))
        px = 100 * left / (1 - u)
    else:
        return ""
    return f"{px:.0f}% {py:.0f}%"


def focus(path, fallback=""):
    """object-position for the photo at path that keeps its faces in view; fallback when no face is found."""
    try:
        from PIL import Image
        size = Image.open(path).size
        pos = position(size, faces(path))
    except Exception as e:  # no OpenCV or an unreadable file: keep the old behaviour
        print("  focus failed:", e)
        return fallback
    return pos or fallback


if __name__ == "__main__":
    import sys
    for p in sys.argv[1:]:
        print(p, faces(p)[:3], focus(p))
