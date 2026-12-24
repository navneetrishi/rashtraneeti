"""Put two leaders' photos side by side, for a story about both when no free photo shows them together.

compose() cuts each photo around its main face, so both heads are the same size and at the same height, with a
white line between them: it must always read as two photos, never as one picture of the two together.
The faces sit a little towards the middle, so they also survive the site's square and 4:3 crops.
"""
from PIL import Image

import focus

W, H, GAP = 1200, 675, 8
FACE = 0.36        # height of each face, as a share of the picture
FACE_Y = 0.42      # where the middle of the face goes, from the top
FACE_X = (0.62, 0.38)  # where the middle of the face goes across the left and the right half


def _half(path, x_at, which="only"):
    """The photo at path cut to one half of the picture around one face, or None when it shows no clear face.
    which: "only" (the biggest face), or "left"/"right" of the main faces, for a photo with someone else in it."""
    found = focus.faces(path)
    if not found:
        return None
    size = lambda f: (f[2] - f[0]) * (f[3] - f[1])
    main = sorted((f for f in found if size(f) >= 0.35 * size(found[0])), key=lambda f: f[0])
    if which != "only" and len(main) < 2:
        return None  # cannot tell which of the two people this face is
    face = found[0] if which == "only" else main[0 if which == "left" else -1]
    im = Image.open(path).convert("RGB")
    x0, y0, x1, y1 = face[0] * im.width, face[1] * im.height, face[2] * im.width, face[3] * im.height
    w, h = (W - GAP) // 2, H
    ch = (y1 - y0) / FACE                      # height of the cut, in the photo's own pixels
    ch = min(ch, im.height, im.width * h / w)  # never wider or taller than the photo
    cw = ch * w / h
    left = min(max((x0 + x1) / 2 - cw * x_at, 0), im.width - cw)
    top = min(max((y0 + y1) / 2 - ch * FACE_Y, 0), im.height - ch)
    return im.crop((round(left), round(top), round(left + cw), round(top + ch))).resize((w, h), Image.LANCZOS)


def compose(left_path, right_path, out_path, which=("only", "only")):
    """Write the two photos side by side to out_path. False when either shows no clear face."""
    halves = [_half(p, x, w) for p, x, w in zip((left_path, right_path), FACE_X, which)]
    if None in halves:
        return False
    out = Image.new("RGB", (W, H), "white")
    out.paste(halves[0], (0, 0))
    out.paste(halves[1], (W - halves[1].width, 0))
    out.save(out_path, "JPEG", quality=85, optimize=True, progressive=True)
    return True
