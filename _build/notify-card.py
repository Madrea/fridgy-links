#!/usr/bin/env python3
"""Decupeaza cardul de notificare (cu iconita Rispy) direct din poza de store 4.0, pentru toate limbile.

Inlocuieste refresh-shot.py notify + fix-notify.py: acelea erau facute pentru iconita veche Fridgy
(alba, cu contur) si taiau iconita noua albastra pe stanga. Aici cardul alb se gaseste pe fiecare poza
(la greaca e mai inalt), se decupeaza 1:1 si primeste colturi rotunjite transparente (raza masurata 38px).

    python3 _build/notify-card.py [ro de ...]
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = '/mnt/c/Users/User/OneDrive/Documente/fridgy finished'
LANGS = {'da': 'Danish', 'de': 'German', 'en': 'English', 'fr': 'French', 'hu': 'Hungarian',
         'nl': 'Holland', 'ro': 'Romanian', 'sv': 'Swedish', 'bg': 'Bulgarian', 'es': 'Spanish',
         'it': 'Italian', 'pl': 'Polish', 'pt': 'Portuguese', 'cs': 'Czech', 'el': 'Greek',
         'fi': 'Finnish', 'sk': 'Slovak', 'hr': 'Croatian', 'sl': 'Slovenian', 'lt': 'Lithuanian',
         'lv': 'Latvian', 'et': 'Estonian', 'ga': 'Irish', 'mt': 'Maltese'}
X0, X1 = 230, 1070          # zona ecranului in care se cauta cardul
Y0, Y1 = 1950, 2450
R = 38                      # raza colturilor cardului, in pixeli de store
SS = 4                      # supersampling pentru marginea alfa


def card_box(g):
    sub = g[Y0:Y1, X0:X1] > 250
    rows = np.nonzero(sub.sum(1) > 400)[0]
    cols = np.nonzero(sub.sum(0) > 100)[0]
    return cols.min() + X0, rows.min() + Y0, cols.max() + X0 + 1, rows.max() + Y0 + 1


def alpha(w, h):
    ys, xs = np.mgrid[0:h * SS, 0:w * SS].astype(float)
    xs, ys = (xs + .5) / SS, (ys + .5) / SS
    qx = np.abs(xs - w / 2) - w / 2 + R
    qy = np.abs(ys - h / 2) - h / 2 + R
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - R
    a = (d <= 0).astype(float).reshape(h, SS, w, SS).mean((1, 3))
    return Image.fromarray(np.round(a * 255).astype(np.uint8))


for lang in sys.argv[1:] or sorted(LANGS):
    img = Image.open(os.path.join(SRC, LANGS[lang], 'iPhone 6.9', 'iPhone 6.9_ - 4.0.jpg')).convert('RGB')
    box = card_box(np.asarray(img.convert('L')).astype(int))
    out = img.crop(box).convert('RGBA')
    out.putalpha(alpha(*out.size))
    out.save(os.path.join(ROOT, '_build', 'img-original', lang, 'notify.webp'), 'WEBP', quality=95, method=6)
    out.save(os.path.join(ROOT, 'img', lang, 'notify.webp'), 'WEBP', quality=90, method=6)
    print(lang, box, out.size)
