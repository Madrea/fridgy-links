#!/usr/bin/env python3
"""Ecranul nou "Produse scanate" (2026-12-05) pe telefonul din stanga din poza 1 (scanare), iPhone si Android,
in toate cele 24 de limbi. Telefonul din dreapta (Previzualizare), textul si restul pozei raman neatinse.

Capturile sunt in `fridgy finished/Z_NEW_SCANNING_SCREEN/` (IMG_4487..4510), sortate in ordinea ORDER.
Limba a fost detectata cu OCR si verificata vizual. OCR-ul a confundat IMG_4494 cu olandeza; e suedeza
("Skannade produkter", "Sötpotatis"). Aplicatia traduce acum si "Total", deci retitle_total nu mai e necesar.

Ecranul se pune cu omografia din store-shots-lang.py (scan_H), cu masca si cu silueta telefonului din dreapta
(back_mask) de acolo. Pozitia telefonului e aceeasi in toate limbile (masca: IoU >= 0.997 fata de romana).
Bara de stare a capturii se sterge (new-screens.clean_status). Originalele sunt in
`Documente/_backup Ecrane noi 2026-12-05/`, iar scriptul citeste de acolo, deci se poate rula de mai multe ori.

Telefonul din dreapta: antetul albastru ia culoarea antetului din stanga (gradientul masurat pe captura noua), iar
butonul "Proceseaza bonul" ia culoarea butonului "Salveaza" (recolor_preview). Textul alb ramane.

Utilizare: new-scan-screen.py [--out <dir>] [--devices iphone,android] [Limba ...]
"""
import argparse
import importlib.util
import os
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('new_screens', os.path.join(HERE, 'new-screens.py'))
ns = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ns)
sl, ORDER, FINISHED = ns.sl, ns.ORDER, ns.FINISHED
SRC = os.path.join(FINISHED, 'Z_NEW_SCANNING_SCREEN')


# telefonul din dreapta (Previzualizare), in coordonatele capturii (1290x2796): antetul albastru si butonul
# "Proceseaza bonul". Se recoloreaza ca antetul din stanga si ca butonul "Salveaza" (cerinta proprietarului).
HEADER_V = 410                       # antetul: v < 410 (sub el e fotografia bonului, de la v ~ 450)
BUTTON_BOX = (634, 2450, 1290, 2700)  # butonul din dreapta jos (u0, v0, u1, v1); "Anuleaza" se termina la u ~ 630
FEATHER = 14
BUTTON_RGB = np.array([59, 123, 247], np.float32)   # "Salveaza", masurat pe captura noua (uniform)


def header_gradient(scan):
    """Culoarea antetului din captura noua, ca functie de (u, v): plan potrivit pe pixelii albastri (fara text)."""
    a = np.asarray(scan).astype(np.float32)
    v, u = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    m = (a.max(2) - a.min(2) > 120) & (v > 130) & (v < 330)
    X = np.stack([np.ones(m.sum()), u[m], v[m]], 1)
    return np.stack([np.linalg.lstsq(X, a[..., c][m], rcond=None)[0] for c in range(3)], 1)   # 3x3


def recolor(img, screen, Mx, coef, box, target=None, sat_min=90):
    """Fundalul albastru din `box` (coordonatele capturii) primeste culoarea noua; textul si iconitele albe raman.
    Fiecare pixel = fundal_vechi + a * (alb - fundal_vechi); acelasi `a` se pastreaza pe fundalul nou."""
    a = np.asarray(img).astype(np.float32)
    H, W = a.shape[:2]
    y, x = np.mgrid[0:H, 0:W]
    inv = np.linalg.inv(Mx)
    q = inv @ np.stack([x.ravel(), y.ravel(), np.ones(x.size)])
    u, v = (q[0] / q[2]).reshape(H, W), (q[1] / q[2]).reshape(H, W)
    u0, v0, u1, v1 = box
    # caseta cu margini moi (FEATHER px de captura), ca trecerea la pixelii neatinsi sa nu se vada
    edge = np.minimum.reduce([u - u0, u1 - u, v - v0, v1 - v])
    soft = np.clip(edge / FEATHER, 0, 1)
    region = (soft > 0) & (screen > 0)
    sat = a.max(2) - a.min(2)
    bgm = (region & (sat > sat_min)).astype(np.float32)
    num = np.stack([ndi.gaussian_filter(a[..., c] * bgm, 6) for c in range(3)], 2)
    den = ndi.gaussian_filter(bgm, 6)[..., None]
    old = num / np.maximum(den, 1e-4)
    old = np.where(den > 0.02, old, a)
    # a = proiectia pixelului pe dreapta fundal_vechi -> alb; restul (ce nu se potriveste modelului) se pastreaza
    d = 255 - old
    alpha = np.clip((((a - old) * d).sum(2) / np.maximum((d * d).sum(2), 1)), 0, 1)[..., None]
    rest = a - (old + alpha * d)
    new_bg = (np.stack([np.ones_like(u), u, v], 2) @ coef) if target is None else target
    new = new_bg + alpha * (255 - new_bg) + rest
    # unde nu e fundal albastru in apropiere (colturile casetei, in afara butonului rotunjit) pixelul ramane
    k = (np.asarray(screen, np.float32) / 255 * soft * region * np.clip((den[..., 0] - 0.02) / 0.04, 0, 1))[..., None]
    return Image.fromarray((a * (1 - k) + new * k).clip(0, 255).round().astype(np.uint8))


def recolor_preview(out, base, dev, scan):
    screen = np.asarray(sl.screen_mask(base, dev['preview_seed'], dev['preview_H']))
    out = recolor(out, screen, dev['preview_H'], header_gradient(scan), (-FEATHER, -FEATHER, 1290 + FEATHER, HEADER_V + 20))
    return recolor(out, screen, dev['preview_H'], None, BUTTON_BOX, BUTTON_RGB)


def files():
    names = sorted(f for f in os.listdir(SRC) if f.lower().endswith('.png'))
    if len(names) != len(ORDER):
        raise ValueError(f'{len(names)} capturi in {SRC}, astept {len(ORDER)}')
    return dict(zip(ORDER, names))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('langs', nargs='*', default=ORDER)
    ap.add_argument('--out')
    ap.add_argument('--devices', default='iphone,android')
    a = ap.parse_args()
    src = files()
    with tempfile.TemporaryDirectory() as tmp:
        for name in a.devices.split(','):
            dev = sl.DEVICES[name]
            for lang in a.langs:
                shot = Image.open(ns.clean_status(os.path.join(SRC, src[lang]), tmp, 'scan')).convert('RGB')
                base = Image.open(ns.backup(lang, dev, 1)[1]).convert('RGB')
                out = sl.swap_screen(base, base, shot, dev['scan_H'], dev['scan_seed'], grey=175,
                                     limit=dev['scan_box'], occluder=sl.back_mask(base.size, dev['scan_back']))
                out = recolor_preview(out, base, dev, shot)
                dst = os.path.join(a.out or FINISHED, lang, dev['dir'], dev['name'].format(n=1))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                out.save(dst, 'JPEG', quality=98, subsampling=0, optimize=True)
                print(lang.ljust(11), name.ljust(8), ' 1 scan', src[lang])


if __name__ == '__main__':
    main()
