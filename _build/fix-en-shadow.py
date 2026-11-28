#!/usr/bin/env python3
"""Android 1 (scan) in engleza: fara umbra puternica a telefoanelor, care apare doar la engleza.

Rama, fundalul si pozitia telefoanelor sunt identice cu poza spaniola (doar umbra difera). Asa ca:
  - sub antet, fundalul din afara telefoanelor vine din poza spaniola (acolo e umbra normala);
  - ecranele raman cele englezesti; pe ecranul din stanga, banda umbrita de langa telefonul din fata
    (~4% mai inchisa, x 400..485) se lumineaza cu raportul masurat engleza/spaniola pe pixelii albi;
  - antetul (textul) ramane cel englezesc.
Originalul: fridgy finished/_backup English shadow 2026-11-20/ (scriptul citeste de acolo, deci se poate rula din nou).
"""
import importlib.util
import os

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('sl', os.path.join(HERE, 'store-shots-lang.py'))
sl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sl)
spec = importlib.util.spec_from_file_location('fp', os.path.join(HERE, 'fg-phones.py'))
fp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fp)

F = '/mnt/c/Users/User/OneDrive/Documente/fridgy finished'
SRC = os.path.join(F, '_backup English shadow 2026-11-20', 'Android Phone - 1.0.jpg')
PLATE = os.path.join(F, 'Spanish', 'Android Phone', 'Android Phone - 1.0.jpg')
DST = os.path.join(F, 'English', 'Android Phone', 'Android Phone - 1.0.jpg')


def main():
    en = Image.open(SRC).convert('RGB')
    es = Image.open(PLATE).convert('RGB')
    dev = sl.DEVICES['android']
    left = sl.screen_mask(es, dev['scan_seed'], dev['scan_H'], grey=175, limit=dev['scan_box'])
    left = np.asarray(left, float) / 255
    right = np.asarray(sl.screen_mask(es, dev['preview_seed'], dev['preview_H']), float) / 255
    screens = np.clip(left + right, 0, 1)
    screens = ndi.maximum_filter(screens, 3)

    e = np.asarray(en, float)
    s = np.asarray(es, float)
    # umbra de pe ecranul din stanga (pana la ~0.76):
    #  1) banda verticala langa telefonul din fata: raport pe coloane, masurat pe randurile uniforme (benzile
    #     albastre dintre carduri) fata de x 300..420; se aplica pana la y 1690;
    #  2) sub marginea de jos a telefonului din fata (y 1685..1765): fundalul ecranului e alb acolo, deci
    #     luminozitatea / 255 e chiar umbra.
    r = e[..., 0]
    rows = [y for y in range(700, 1680, 2) if r[y, 300:420].std() < 1.5 and r[y, 300:420].mean() < 238]
    norm = r[rows] / r[rows, 300:420].mean(1, keepdims=True)
    field = np.ones(e.shape[1])
    field[400:500] = np.median(norm[:, 400:500], 0)
    field = np.clip(ndi.gaussian_filter1d(field, 1.5), 0.5, 1)
    field[:400] = 1
    H = e.shape[0]
    shade = np.ones(L_shape := e.shape[:2]) * field[None, :]
    yy = np.arange(H)[:, None]
    shade = np.where(yy < 1690, shade, 1.0)
    L = e.mean(-1)
    zone = np.zeros(L_shape, bool)
    zone[1680:1768, 400:620] = True
    zone &= left > 0.5
    # fundal alb (neutru): umbra = L/255; butonul "Save" (albastru saturat): umbra = L / L-ul butonului neumbrit
    # (x 380, y 1745); pixelii de margine (antialias, text) iau umbra celui mai apropiat pixel cunoscut
    sat = e.max(-1) - e.min(-1)
    btn_ref = L[1745, 380]
    bgm = zone & (sat < 25) & (L > 150)
    btn = zone & (sat > 90)
    known = np.ones(L_shape)
    known[bgm] = (L / 255)[bgm]
    known[btn] = (L / btn_ref)[btn]
    _, (iy, ix) = ndi.distance_transform_edt(~(bgm | btn), return_indices=True)
    loc = np.clip(known[iy, ix], 0.7, 1)
    loc = np.where(zone, loc, 1)
    loc = ndi.gaussian_filter(loc, 1)
    shade = np.minimum(shade, np.where(yy >= 1684, loc, 1))
    e_fix = np.clip(e / shade[..., None], 0, 255)
    e = e * (1 - left[..., None]) + e_fix * left[..., None]

    # din poza spaniola: doar fundalul din afara telefoanelor (acolo e umbra), telefoanele raman englezesti
    phones = fp.phones_mask(s, top=480)
    phones = ndi.gaussian_filter(phones.astype(float), 0.7)
    below = np.clip((np.arange(e.shape[0]) - 460) / 20, 0, 1)[:, None]
    take_es = below * (1 - phones)
    out = e * (1 - take_es[..., None]) + s * take_es[..., None]
    Image.fromarray(np.round(out).astype(np.uint8)).save(DST, quality=95, subsampling=0)
    print('scris', DST)


if __name__ == '__main__':
    main()
