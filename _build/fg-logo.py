#!/usr/bin/env python3
"""Feature Graphic (Google Play, 1024x500): logo-ul Fridgy (frigider + "Fridgy") devine rispy-logo.png.

Se citesc originalele din `_backup Feature Graphic 2026-11-20/` (deci se poate rula din nou) si se scriu in
`Fridgy Feature Graphic (Updated)/`. Fundalul de sub logo-ul vechi se reface dintr-un polinom 2D potrivit pe
gradientul din jur; logo-ul nou are aceeasi inaltime totala (y 84..191) si acelasi centru pe x (140.5).

Utilizare: fg-logo.py [Limba ...]   (implicit toate cele 8 din backup)
Ca modul: replace_logo(img) -> img, folosit si de fg-lang.py.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = '/mnt/c/Users/User/OneDrive/Documente'
BACKUP = os.path.join(DOCS, '_backup Feature Graphic 2026-11-20')
OUT = os.path.join(DOCS, 'Fridgy Feature Graphic (Updated)')

OLD_BOX = (92, 84, 189, 191)       # x0, y0, x1, y1 inclusiv, logo-ul vechi
FIT_BOX = (30, 40, 300, 240)       # zona pe care se potriveste gradientul
LOGO = Image.open(os.path.join(ROOT, 'rispy-logo.png')).convert('RGBA')
LOGO = LOGO.crop(LOGO.getbbox())


def poly_terms(x, y, deg=4):
    return np.stack([x ** i * y ** j for i in range(deg + 1) for j in range(deg + 1 - i)], -1)


def fill_background(a, hole):
    """Inlocuieste pixelii din `hole` (masca booleana pe FIT_BOX) cu gradientul potrivit pe restul."""
    x0, y0, x1, y1 = FIT_BOX
    sub = a[y0:y1, x0:x1].astype(float)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    X = poly_terms((xx - 165) / 135.0, (yy - 140) / 100.0)
    keep = ~hole
    out = a.copy()
    filled = sub.copy()
    for c in range(3):
        coef, *_ = np.linalg.lstsq(X[keep], sub[..., c][keep], rcond=None)
        filled[..., c][hole] = X[hole] @ coef
    out[y0:y1, x0:x1] = np.clip(np.round(filled), 0, 255).astype(np.uint8)
    return out


def replace_logo(img):
    a = np.asarray(img.convert('RGB')).copy()
    x0, y0, x1, y1 = FIT_BOX
    sub = a[y0:y1, x0:x1].astype(int)
    # tot ce e mai albastru/inchis decat fundalul (logo + antialias), cu o margine
    ink = (sub[..., 2] - sub[..., 0] > 30) | (sub.sum(-1) < 600)
    bx0, by0, bx1, by1 = OLD_BOX
    box = np.zeros_like(ink)
    box[by0 - y0 - 3:by1 - y0 + 4, bx0 - x0 - 3:bx1 - x0 + 4] = True
    hole = ndi.binary_dilation(ink & box, iterations=3) | box
    a = fill_background(a, hole)
    out = Image.fromarray(a)
    h = by1 - by0 + 1
    w = round(LOGO.width * h / LOGO.height)
    logo = LOGO.resize((w * 4, h * 4), Image.LANCZOS).resize((w, h), Image.LANCZOS)
    cx = (bx0 + bx1 + 1) / 2
    out.paste(logo, (round(cx - w / 2), by0), logo)
    return out


def main(langs):
    for lang in langs:
        src = os.path.join(BACKUP, f'Feature Graphic ({lang}).jpg')
        out = replace_logo(Image.open(src))
        dst = os.path.join(OUT, f'Feature Graphic ({lang}).jpg')
        out.save(dst, quality=95, subsampling=0)
        print('scris', dst)


if __name__ == '__main__':
    langs = sys.argv[1:] or sorted(f[len('Feature Graphic ('):-len(').jpg')] for f in os.listdir(BACKUP)
                                   if f.startswith('Feature Graphic ('))
    main(langs)
