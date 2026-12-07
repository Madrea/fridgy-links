#!/usr/bin/env python3
"""Ecranele noi de statistici (2026-12-05) in pozele cu telefoanele inclinate: obiceiuri (habits) si risipa
(waste), adica iPhone 8 si 9 si Android 9 si 10 (ordinea din 2026-12-05), in toate cele 24 de limbi.

Capturile sunt in `fridgy finished/Z_NEW_STATISTICS_SCREENS/`, cate o pereche pe limba, in ordinea ORDER:
intai habits (antetul mare albastru, cu graficul), apoi waste (categoriile). Limba si tipul fiecarei capturi au
fost detectate cu OCR, respectiv dupa antet, si verificate vizual.

Se pastreaza poza existenta a fiecarei limbi (textul, rama, umbra) si se inlocuieste doar continutul ecranelor,
cu omografiile din store-shots-lang.py: telefonul din poza si bucata telefonului vecin care intra in ea.
Exceptie: pe Android, in engleza, telefoanele au alta asezare. Omografiile lor (EN_ANDROID) au fost calibrate
cu SIFT, intre ecranul existent si captura veche romaneasca refacuta din poza iPhone. Pe romana, aceeasi
metoda reproduce omografiile cunoscute la mai putin de 3px. Acolo telefoanele nu trec dintr-o poza in alta.

Bara de stare a capturilor (ora, insula cu WeTransfer, bateria) se sterge, ca in new-screens.py.
Originalele sunt in `Documente/_backup Ecrane noi 2026-12-05/` si scriptul citeste de acolo, deci se poate
rula de mai multe ori.

Utilizare: new-stats-screens.py [--out <dir>] [--devices iphone,android] [Limba ...]
"""
import argparse
import importlib.util
import os
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ns = load('new_screens', 'new-screens.py')
sl = ns.sl
ORDER = ns.ORDER
FINISHED = ns.FINISHED
SRC = os.path.join(FINISHED, 'Z_NEW_STATISTICS_SCREENS')
SHOTS = {'iphone': {'habits': 8, 'waste': 9}, 'android': {'habits': 9, 'waste': 10}}
STATUS_H = 170   # insula cu WeTransfer coboara pana la y=145; butonul inapoi incepe la y=205

# Android, engleza: captura (1290x2796) -> poza finala
EN_ANDROID = {
    'habits': np.array([[0.391449565, 0.174366111, 245.620761818], [-0.141613585, 0.430540333, 685.30263657],
                        [0.000022331, 0.000006245, 1.0]]),
    'waste': np.array([[0.355192837, -0.158798456, 347.752328527], [0.143667562, 0.413828731, 47.95608281],
                       [-0.000028747, 0.000003812, 1.0]]),
}


def files():
    names = sorted(f for f in os.listdir(SRC) if f.lower().endswith('.png'))
    if len(names) != 2 * len(ORDER):
        raise ValueError(f'{len(names)} capturi in {SRC}, astept {2 * len(ORDER)}')
    return {lang: {'habits': names[2 * i], 'waste': names[2 * i + 1]} for i, lang in enumerate(ORDER)}


def seed_of(Mx):
    """Un punct din mijlocul ecranului, in poza finala."""
    p = Mx @ (645, 1400, 1)
    return round(p[0] / p[2]), round(p[1] / p[2])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('langs', nargs='*', default=ORDER)
    ap.add_argument('--out')
    ap.add_argument('--devices', default='iphone,android')
    a = ap.parse_args()
    src = files()
    ns.STATUS_H = STATUS_H
    with tempfile.TemporaryDirectory() as tmp:
        for name in a.devices.split(','):
            dev = sl.DEVICES[name]
            for lang in a.langs:
                shot = {k: Image.open(ns.clean_status(os.path.join(SRC, f), tmp, k)).convert('RGB')
                        for k, f in src[lang].items()}
                base = {k: Image.open(ns.backup(lang, dev, n)[1]).convert('RGB') for k, n in SHOTS[name].items()}
                en = name == 'android' and lang == 'English'
                for key, other in (('habits', 'waste'), ('waste', 'habits')):
                    Mx = EN_ANDROID[key] if en else dev[key + '_H']
                    seed = seed_of(Mx) if en else dev[key + '_seed']
                    out = sl.swap_screen(base[key], base[key], shot[key], Mx, seed)
                    if not en:   # bucata telefonului vecin, care intra in aceasta poza
                        d, s = dev[f'{other}_in_{key}']
                        out = sl.swap_screen(out, base[key], shot[other], sl.shift(dev[other + '_H'], d), s)
                    n = SHOTS[name][key]
                    dst = os.path.join(FINISHED, lang, dev['dir'], dev['name'].format(n=n))
                    if a.out:
                        dst = os.path.join(a.out, lang, dev['dir'], dev['name'].format(n=n))
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                    out.save(dst, 'JPEG', quality=98, subsampling=0, optimize=True)
                    print(lang.ljust(11), name.ljust(8), str(n).rjust(2), key.ljust(7), src[lang][key])


if __name__ == '__main__':
    main()
