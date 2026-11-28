# visual_match.py  (VISTA, Stocco/Yandrapally/Mesbah, ESEC/FSE 2018, Sec. 4.3)
# usage: visual_match.py <screenshot of the new page> <template cropped from the old page>   prints "x y" (pixel centre of the match) or exits 1 (element not present)
# 1. presence detection (paper: SIFT+FAST key-points matched with Lowe ratio 0.8, at least 70% must match). OFF by default (VISTA_SIFT_GATE=1 enables it, SIFT only, key-points cached under cache/sift/):
#    on our benchmarks it rejects even a template cropped from the very same screenshot (1 of 15 key-points match), so with it VISTA would never answer.
# 2. template matching: normalised cross-correlation, similarity threshold 0.99 (as in the paper); no match above the threshold = element not found (the caller treats it as silent).
# 3. non-maxima suppression; the best-scoring match is returned as the centre of its box (the paper maps the centre to the DOM element). Without the gate there is no key-point region for the
#    visual filtering and the 'closest match' rule, so the highest score decides.
import os, sys, hashlib
try:
    import cv2
except ImportError:  # launched with a python3 that lacks OpenCV: use the project's virtualenv
    _venv = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", ".venv", "bin", "python")
    if os.path.exists(_venv) and os.path.realpath(sys.prefix) != os.path.realpath(os.path.join(os.path.dirname(_venv), "..")):
        os.execv(_venv, [_venv] + sys.argv)
    raise
import numpy as np

RATIO, PRESENT, THRESHOLD = 0.8, 0.7, 0.99
GATE = os.environ.get('VISTA_SIFT_GATE') == '1'

def fail(msg):
    print("error: " + msg, file=sys.stderr); sys.exit(1)

def page_features(path, img, sift):
    st = os.stat(path)
    key = hashlib.md5(f"{os.path.realpath(path)}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()
    cdir = os.path.join("cache", "sift"); f = os.path.join(cdir, key + ".npz")
    if os.path.exists(f):
        try:
            z = np.load(f); return z["pts"], z["desc"]
        except Exception:
            pass
    kp, desc = sift.detectAndCompute(img, None)
    pts = np.array([k.pt for k in kp], dtype=np.float32).reshape(-1, 2)
    desc = desc if desc is not None else np.zeros((0, 128), dtype=np.float32)
    try:
        os.makedirs(cdir, exist_ok=True); tmp = f + ".%d.tmp.npz" % os.getpid(); np.savez_compressed(tmp, pts=pts, desc=desc); os.replace(tmp, f)
    except Exception:
        pass
    return pts, desc

def main():
    full = cv2.imread(sys.argv[1], cv2.IMREAD_GRAYSCALE); tpl = cv2.imread(sys.argv[2], cv2.IMREAD_GRAYSCALE)
    if full is None or tpl is None: fail("image load failed")
    H, W = full.shape; h, w = tpl.shape
    if h > H or w > W: fail("template larger than the page")
    region = None
    if GATE:
        sift = cv2.SIFT_create()
        kt, dt = sift.detectAndCompute(tpl, None)
        if dt is None or len(kt) == 0: fail("no key-points in the template")
        pts, df = page_features(sys.argv[1], full, sift)
        if len(df) < 2: fail("no key-points on the page")
        knn = cv2.BFMatcher(cv2.NORM_L2).knnMatch(dt, df, k=2)
        good = [m[0] for m in knn if len(m) == 2 and m[0].distance < RATIO * m[1].distance]
        if len(good) < PRESENT * len(kt): fail("element not present (%d of %d key-points)" % (len(good), len(kt)))
        mp = np.array([pts[m.trainIdx] for m in good]); region = (mp.min(axis=0), mp.max(axis=0))
    res = cv2.matchTemplate(full, tpl, cv2.TM_CCOEFF_NORMED)
    ys, xs = np.where(res >= THRESHOLD)
    if len(xs) == 0: fail("no match above the similarity threshold")
    cand = sorted(((float(res[y, x]), int(x), int(y)) for x, y in zip(xs, ys)), reverse=True)
    if region is not None:                                                                                 # visual filtering
        (x0, y0), (x1, y1) = region
        cand = [c for c in cand if x0 - w <= c[1] + w / 2 <= x1 + w and y0 - h <= c[2] + h / 2 <= y1 + h]
    kept = []
    for s_, x, y in cand:                                                                                  # non-maxima suppression
        if all(abs(x - kx) >= w / 2 or abs(y - ky) >= h / 2 for _, kx, ky in kept): kept.append((s_, x, y))
        if len(kept) >= 50: break
    if not kept: fail("no match inside the key-point region")
    if region is not None:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        s_, x, y = min(kept, key=lambda c: (c[1] + w / 2 - cx) ** 2 + (c[2] + h / 2 - cy) ** 2)
    else:
        s_, x, y = kept[0]
    print(f"{int(x + w / 2)} {int(y + h / 2)}")

if __name__ == "__main__":
    main()
