#!/usr/bin/env python3
"""Feature Graphic: perechea de telefoane se ia intreaga (rama, camera, ecrane, umbra) din
"fridgy finished/<Limba>/Android Phone/Android Phone - 1.0.jpg" si se lipeste peste feature graphic.

  - in poza de Android: telefoanele = tot ce e inchis de rama neagra (umplut); fundalul de sub ele se
    reconstruieste armonic (Laplace) din jur, iar umbra = luminozitatea pozei / luminozitatea fundalului.
  - in feature graphic: telefoanele vechi (si umbra lor) se sterg tot armonic, apoi se pune perechea noua
    la scara 0.3667 (aceeasi marime ca telefoanele vechi), centrata pe vertical, cu centrul pe x la 798.
    Umbra se aplica inmultind fundalul feature graphic-ului.

Utilizare: ca modul (paste_pair), din fg-lang.py; sau fg-phones.py [Limba ...] pentru cele 8 limbi vechi
(citeste backup-ul, pune logo-ul Rispy si telefoanele, scrie in folderul final).
"""
import importlib.util
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('fg_logo', os.path.join(HERE, 'fg-logo.py'))
fl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fl)

FINISHED = os.path.join(fl.DOCS, 'fridgy finished')
SCALE = 0.3667
CENTER_X = 798
OLD = ['Danish', 'English', 'French', 'German', 'Holland', 'Hungarian', 'Romanian', 'Swedish']


def lum(a):
    return (a[..., :3].astype(float) * (0.299, 0.587, 0.114)).sum(-1)


def harmonic_fill(a, hole, k=4):
    """Umple `hole` (bool) din `a` (HxWx3 float) cu solutia ecuatiei Laplace; se rezolva la 1/k."""
    H, W = hole.shape
    h2, w2 = (H + k - 1) // k, (W + k - 1) // k
    small = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((w2, h2), Image.BOX), float)
    hs = np.asarray(Image.fromarray(hole.astype(np.uint8) * 255).resize((w2, h2), Image.BOX)) > 0
    hs = ndi.binary_dilation(hs)
    idx = -np.ones(hs.shape, int)
    ys, xs = np.nonzero(hs)
    idx[ys, xs] = np.arange(len(ys))
    A = lil_matrix((len(ys), len(ys)))
    b = np.zeros((len(ys), 3))
    for n, (y, x) in enumerate(zip(ys, xs)):
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if not (0 <= yy < h2 and 0 <= xx < w2):
                continue            # marginea pozei: fara conditie (Neumann), ca umbra de la margine sa nu intre
            A[n, n] += 1
            if hs[yy, xx]:
                A[n, idx[yy, xx]] = -1
            else:
                b[n] += small[yy, xx]
    sol = spsolve(A.tocsr(), b)
    small[ys, xs] = sol
    big = np.asarray(Image.fromarray(np.clip(small, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), float)
    out = a.copy()
    out[hole] = big[hole]
    return out


def phones_mask(a, top=0, x_min=0):
    """Telefoanele: rama inchisa (neagra/gri inchis), umpluta."""
    L = lum(a)
    sat = a.max(-1).astype(int) - a.min(-1)
    dark = (L < 90) & (sat < 40)
    dark[:top] = False
    dark[:, :x_min] = False
    f = ndi.binary_fill_holes(ndi.binary_closing(dark, np.ones((7, 7))))
    lab, n = ndi.label(f)
    sizes = ndi.sum(f, lab, range(1, n + 1))
    return lab == (np.argmax(sizes) + 1)


def android_pair(path):
    """(rgb, alpha, umbra) decupate din poza 1 de Android; umbra = 1 unde nu e umbra."""
    a = np.asarray(Image.open(path).convert('RGB'), float)
    m = phones_mask(a, top=480)
    ys, xs = np.nonzero(m)
    pad = 90
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, a.shape[1] - 1)
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, a.shape[0] - 1)
    a, m = a[y0:y1 + 1, x0:x1 + 1], m[y0:y1 + 1, x0:x1 + 1]
    ring = ndi.binary_dilation(m, iterations=70)
    bg = harmonic_fill(a, ring)
    shade = np.clip(lum(a) / np.maximum(lum(bg), 1), 0, 1)
    shade[m] = 1
    shade = np.where(shade > 0.985, 1, shade)
    # marginea telefonului: alfa netezit (antialias), din masca la rezolutia mare
    alpha = ndi.gaussian_filter(m.astype(float), 0.6)
    alpha[m] = 1
    return a, alpha, shade, m


def clean_old_phones(img):
    """Sterge telefoanele (si umbra) din feature graphic: fundal reconstruit armonic."""
    a = np.asarray(img.convert('RGB'), float)
    # telefoanele sunt in acelasi loc in toate feature graphic-urile vechi; masca se ia din cel englezesc
    ref = np.asarray(Image.open(os.path.join(fl.BACKUP, 'Feature Graphic (English).jpg')).convert('RGB'), float)
    m = phones_mask(ref, x_min=600)
    hole = ndi.binary_dilation(m, iterations=45)
    hole[:, :600] = False
    return Image.fromarray(np.clip(np.round(harmonic_fill(a, hole, k=2)), 0, 255).astype(np.uint8))


def paste_pair(img, android_path, clean=True):
    if clean:
        img = clean_old_phones(img)
    rgb, alpha, shade, m = android_pair(android_path)
    ys, xs = np.nonzero(m)
    h, w = rgb.shape[:2]
    W2, H2 = round(w * SCALE), round(h * SCALE)
    rs = lambda arr, mode: np.asarray(Image.fromarray(arr).resize((W2, H2), mode))
    rgb_s = rs(np.clip(rgb, 0, 255).astype(np.uint8), Image.LANCZOS).astype(float)
    al_s = rs((alpha * 255).astype(np.uint8), Image.LANCZOS).astype(float) / 255
    sh_s = rs((shade * 255).astype(np.uint8), Image.LANCZOS).astype(float) / 255
    # pozitia: telefoanele (fara umbra) centrate pe vertical, centrul pe x la CENTER_X
    cx = (xs.min() + xs.max()) / 2 * SCALE
    cy = (ys.min() + ys.max()) / 2 * SCALE
    ox, oy = round(CENTER_X - cx), round(img.height / 2 - cy)
    a = np.asarray(img, float).copy()
    X0, Y0 = max(ox, 0), max(oy, 0)
    X1, Y1 = min(ox + W2, img.width), min(oy + H2, img.height)
    sl_img = (slice(Y0, Y1), slice(X0, X1))
    sl_src = (slice(Y0 - oy, Y1 - oy), slice(X0 - ox, X1 - ox))
    base = a[sl_img] * sh_s[sl_src][..., None]
    al = al_s[sl_src][..., None]
    a[sl_img] = base * (1 - al) + rgb_s[sl_src] * al
    return Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8))


def main(langs):
    for lang in langs:
        img = fl.replace_logo(Image.open(os.path.join(fl.BACKUP, f'Feature Graphic ({lang}).jpg')))
        img = paste_pair(img, os.path.join(FINISHED, lang, 'Android Phone', 'Android Phone - 1.0.jpg'))
        dst = os.path.join(fl.OUT, f'Feature Graphic ({lang}).jpg')
        img.save(dst, quality=95, subsampling=0)
        print('scris', dst)


if __name__ == '__main__':
    main(sys.argv[1:] or OLD)
