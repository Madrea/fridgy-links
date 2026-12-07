#!/usr/bin/env python3
"""Capturile noi ale aplicatiei (2026-12-05) in pozele de magazin, pe iPhone si pe Android, in toate cele 24 de limbi.

  ecran     folderul cu capturi                 iPhone  Android  efect
  fridge    Z_NEW_FRIDGE_SCREEN                 2       2        cardul cu paine ridicat
  recipes   Z_NEW_RECIPE_SCREEN                 3       3        prima reteta ridicata
  list      Z_NEW_SHOPPING_LIST_SCREEN          4       4        doar ecranul
  budget    Z_NEW_BUDGET_OVER_SCREEN            6       6        ecranul intunecat, cardul galben ridicat
  stats     Z_NEW_PROFILE_STATISTICS_SCREEN     7       7        vezi mai jos
  family    Z_NEW_KITCHENS_SCREEN               10      8        doar ecranul
(numerele din ordinea aleasa pe 2026-12-05; iPhone 5 = notificarea, 8/9 = obiceiuri/risipa, Android 5 = notificarea)

stats: ecranul din spate e captura de buget (antetul mare cu rata de salvare), in care cardul galben e inlocuit
cu cardul alb de cheltuieli din captura de statistici a aceleiasi limbi; dedesubt continua captura de statistici.
Bara de navigare e cea din captura de statistici, pe locul ei. Ecranul se intuneca (DIM), iar cardul de statistici
(perioada, cele 4 casute, "Mai multe statistici") se ridica putin peste cardul de cheltuieli, oprindu-se deasupra
barei de navigare, care ramane vizibila.

Limba fiecarei capturi a fost detectata cu OCR (tesseract) si comparata cu capturile de referinta pe limbi
(frigider/, invitatii/, folderele limbilor), apoi verificata vizual; rezultatul e in FILES.

Rama telefonului = poza 8 romaneasca (ecranul ei se acopera in intregime). Antetul cu titlu se pastreaza din
poza existenta. Originalele sunt in `Documente/_backup Ecrane noi 2026-12-05/`, iar antetul si rama se citesc
de acolo, deci scriptul se poate rula de mai multe ori. Bara de stare se sterge din capturi (clean_status).

Utilizare: new-screens.py [--out <dir>] [--screens fridge,recipes,...] [Limba ...]   (implicit: toate)
"""
import argparse
import importlib.util
import os
import shutil
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sw = load('swap_fridge_family', 'swap-fridge-family.py')
sl = sw.sl
ss, sa = sl.ss, sl.sa
fm, rm, pm = ss.fm, ss.rm, ss.pm
FINISHED = ss.FINISHED
# in afara folderului "fridgy finished" (proprietarul a sters de acolo folderele _backup, 2026-12-05)
BACKUP = os.path.join(ss.DOCS, '_backup Ecrane noi 2026-12-05')
ORDER = sw.ORDER

FOLDERS = {'fridge': 'Z_NEW_FRIDGE_SCREEN', 'recipes': 'Z_NEW_RECIPE_SCREEN', 'stats': 'Z_NEW_PROFILE_STATISTICS_SCREEN',
           'family': 'Z_NEW_KITCHENS_SCREEN', 'list': 'Z_NEW_SHOPPING_LIST_SCREEN', 'budget': 'Z_NEW_BUDGET_OVER_SCREEN'}
# ordinea din magazin aleasa de proprietar (2026-12-05): scan fridge recipes list notify budget stats ...
SHOTS = {'iphone': {'fridge': 2, 'recipes': 3, 'list': 4, 'budget': 6, 'stats': 7, 'family': 10},
         'android': {'fridge': 2, 'recipes': 3, 'list': 4, 'budget': 6, 'stats': 7, 'family': 8}}
# ordinea in care proprietarul a facut capturile, in folderele cu numerotare continua
_SEQ = ['German', 'English', 'Romanian', 'Holland', 'Hungarian', 'French', 'Spanish', 'Swedish', 'Danish', 'Portuguese',
        'Polish', 'Italian', 'Finnish', 'Greek', 'Czech', 'Croatian', 'Bulgarian', 'Slovak', 'Latvian', 'Lithuanian',
        'Slovenian', 'Maltese', 'Irish', 'Estonian']
FILES = {
    'budget': {l: f'image{101 + i:05d}.png' for i, l in enumerate(_SEQ)},
    'stats': {l: f'image{125 + i:05d}.png' for i, l in enumerate(_SEQ)},
    'family': {l: f'image{77 + i:05d}.png' for i, l in enumerate(_SEQ)},
    'list': {l: f'image{53 + i:05d}.png' for i, l in enumerate(_SEQ)},
    'fridge': {l: f'image{n:05d}.png' for l, n in zip(
        ['Romanian', 'English', 'German', 'Holland', 'Hungarian', 'French', 'Danish', 'Italian', 'Spanish', 'Swedish',
         'Czech', 'Portuguese', 'Polish', 'Slovak', 'Finnish', 'Greek', 'Slovenian', 'Croatian', 'Bulgarian',
         'Estonian', 'Latvian', 'Lithuanian', 'Maltese', 'Irish'], [*range(1, 23), 24, 25])},
    'recipes': {l: f'IMG_{4410 + i}.png' for i, l in enumerate(
        ['Romanian', 'English', 'German', 'French', 'Hungarian', 'Holland', 'Danish', 'Swedish', 'Spanish', 'Italian',
         'Polish', 'Portuguese', 'Czech', 'Greek', 'Finnish', 'Slovak', 'Bulgarian', 'Croatian', 'Slovenian',
         'Lithuanian', 'Latvian', 'Estonian', 'Irish', 'Maltese'])},
}

BG = np.array([228, 240, 251])   # fundalul ecranelor (sub antetul albastru)
F = 1290 / 945                   # captura nativa -> coordonatele 945x2048 folosite de store-shots
# latimea cardului ridicat in poza finala (ca in pozele de pana acum) si umbra, in unitati de mockup
WIDTH = {'iphone': {'fridge': 923, 'recipes': 930, 'stats': 800, 'budget': 922},
         'android': {'fridge': 680, 'recipes': 680, 'stats': 576, 'budget': 680}}
SHADOW = {'fridge': (fm.SH_DY, fm.SH_BLUR, fm.SH_OP), 'recipes': rm.SHADOW, 'stats': pm.SHADOW,
          'budget': (fm.SH_DY, fm.SH_BLUR, fm.SH_OP)}
R = {'fridge': 32, 'recipes': 33, 'stats': 41, 'budget': 41}   # raza colturilor, in 945x2048
NAV_TOP = 2479 / F               # bara de navigare (pastila) in 945x2048: y 2479..2668, x 50..1239 nativ
STATUS_H = 124                   # bara de stare, in captura nativa (titlurile incep sub y=230)
NAV_BOX, NAV_R = (50, 2479, 1239, 2668), 95
STATS_GAP = 18                   # spatiul dintre cardul de statistici ridicat si bara de navigare (945x2048)
HEADER_DIM = 1.0                 # antetul albastru din ecranul de statistici: 1 = neintunecat, DIM = ca restul
CARD_LIFT = 0.15                 # cat de mult se deschid culorile cardului de statistici
GLOW = (26, 0.0)                 # haloul din jurul lui (raza, intensitate); scos la cererea proprietarului, 2026-12-05
STATS_ENLARGE = 1.0              # cardul de statistici, fata de scara ecranului


def arr(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(int)


def card_box(a, x, y):
    """Cardul care contine punctul (x, y) (nativ): de la punct spre margini pana la fundal. In 945x2048."""
    isbg = lambda px: np.abs(px - BG).sum(-1) <= 10
    l = x
    while l > 0 and not isbg(a[y, l - 1]):
        l -= 1
    r = x
    while r < a.shape[1] - 1 and not isbg(a[y, r + 1]):
        r += 1
    cx = l + 34
    t = y
    while t > 0 and not isbg(a[t - 1, cx]):
        t -= 1
    b = y
    while b < a.shape[0] - 1 and not isbg(a[b + 1, cx]):
        b += 1
    return l / F, t / F, (r + 1) / F, (b + 1) / F


def check(name, box, ref, tol=6):
    if any(abs(u - v) > tol for u, v in zip(box, ref)):
        raise ValueError(f'{name}: card neasteptat {tuple(round(v, 1) for v in box)}, astept ~{ref}')


class Geo:
    """Pixelii finali ai unui punct din captura (945x2048) si apelul lui lift, pe un dispozitiv."""

    def __init__(self, name):
        self.name = name
        self.mod = ss if name == 'iphone' else sa.ss

    def y(self, sy):
        return self.mod.DY + self.mod.SCALE * sy

    def x(self, sx):
        return self.mod.DX + self.mod.SCALE * sx

    def unit(self):   # o unitate de mockup de site, in pixeli finali
        return ss.S if self.name == 'iphone' else sa.UNIT

    def lift(self, base, src, card, key, top=None, k=None, cx=None):
        m = self.mod
        x0, y0, x1, y1 = card
        k = k or WIDTH[self.name][key] / (x1 - x0)
        cx = cx if cx is not None else m.W / 2
        sh = tuple(v * self.unit() / m.S if i < 2 else v for i, v in enumerate(SHADOW[key]))
        return m.lift(base, src, card, R[key], k / m.S, (top - m.OY) / m.S, sh, (cx - m.OX) / m.S)


def splice_stats(budget_src, stats_src, tmpdir):
    """Captura de buget cu cardul galben inlocuit de cardul alb din captura de statistici (vezi docstring)."""
    b, s = arr(budget_src), arr(stats_src)
    yb = card_box(b, 645, round(1200 * F))     # cardul galben
    ys = card_box(s, 645, round(700 * F))      # cardul alb de cheltuieli
    check('buget', yb, (52, 881, 893, 1328), 30)
    check('cheltuieli', ys, (53, 564, 892, 941), 30)
    top_b, top_s = round(yb[1] * F), round(ys[1] * F)
    cut = 20                                   # taietura, in fundalul de deasupra cardurilor
    out = Image.open(budget_src).convert('RGB')
    stats = Image.open(stats_src).convert('RGB')
    out.paste(stats.crop((0, top_s - cut, 1290, 2796 - (top_b - top_s))), (0, top_b - cut))
    # bara de navigare din captura de statistici, pe locul ei
    m = Image.new('L', (1290, 2796), 0)
    x0, y0, x1, y1 = NAV_BOX
    ImageDraw.Draw(m).rounded_rectangle((x0 - 3, y0 - 3, x1 + 3, y1 + 3), NAV_R + 3, fill=255)
    out.paste(stats, (0, 0), m.filter(ImageFilter.GaussianBlur(1)))
    path = os.path.join(tmpdir, 'splice.png')
    out.save(path)
    path = clean_status(path, tmpdir, 'splice_clean')
    shift = (top_b - top_s) / F                # deplasarea cardurilor din captura de statistici, in 945x2048
    return path, shift


def clean_status(path, tmpdir, name):
    """Bara de stare (ora, semnal, baterie) stearsa: randurile 0..STATUS_H refacute din antetul albastru de
    dedesubt, prelungind liniar gradientul. strip_status_bar lasa urme (capatul bateriei) pe antetul nou."""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    y0 = STATUS_H
    ref = a[y0:y0 + 5].mean(0)
    slope = (ref - a[y0 + 16:y0 + 21].mean(0)) / 16
    a[:y0] = (ref + slope * (y0 + 2 - np.arange(y0)[:, None, None])).clip(0, 255)
    out = os.path.join(tmpdir, name + '.png')
    Image.fromarray(a.round().astype(np.uint8)).save(out)
    return out


def brighten(path, tmpdir):
    """Cardul de statistici mai luminos: culorile se apropie de alb cu CARD_LIFT (albul ramane alb, textul inchis
    se schimba foarte putin, casutele colorate si gri se deschid)."""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    lum = a.mean(2, keepdims=True) / 255
    a = a + (255 - a) * CARD_LIFT * lum ** 2      # mai mult pe culorile deschise, aproape deloc pe text
    out = os.path.join(tmpdir, 'stats_bright.png')
    Image.fromarray(a.clip(0, 255).round().astype(np.uint8)).save(out)
    return out


def glow(img, box, r, g):
    """Un halou alb discret in jurul cardului ridicat, peste ecranul intunecat (sub umbra si card)."""
    W, H = img.size
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(GLOW[0] * g.unit()))
    a = np.asarray(img).astype(np.float32)
    k = np.asarray(m, np.float32)[..., None] / 255 * GLOW[1]
    return Image.fromarray((a + (255 - a) * k).clip(0, 255).round().astype(np.uint8))


def bright_header(dim, full, capture, g):
    """Antetul albastru (cu bara de stare) ramane neintunecat in ecranul de statistici (cerinta proprietarului,
    2026-12-05): masca = tot ce nu e fundal deschis, legat de marginea de sus a capturii, cu golurile umplute."""
    a = arr(capture)
    hero = np.abs(a - BG).sum(-1) > 24
    hero[:, [0, -1]] = True
    lab, _ = ndi.label(hero)
    hero = ndi.binary_fill_holes(lab == lab[5, 645])
    hero[2000:] = False                              # bara de navigare nu face parte din antet
    m = g.mod
    mask = Image.fromarray((hero * 255).astype(np.uint8)).resize((945, 2048), Image.LANCZOS)
    # 945x2048 -> poza finala: x = DX + SCALE * sx, y = DY + SCALE * sy
    s = 1 / m.SCALE
    mask = mask.transform(full.size, Image.AFFINE, (s, 0, -m.DX * s, 0, s, -m.DY * s), Image.BILINEAR)
    out = dim.copy()
    out.paste(full, (0, 0), mask.filter(ImageFilter.GaussianBlur(0.6)))
    return out


def build(key, g, plate, lang, tmpdir):
    src = clean_status(os.path.join(FINISHED, FOLDERS[key], FILES[key][lang]), tmpdir, key)
    m = g.mod
    if key in ('family', 'list'):
        return m.phone(plate, src)
    a = arr(src)
    if key == 'fridge':
        card = card_box(a, 645, round(990 * F))          # painea, al doilea card
        above = card_box(a, 645, round(740 * F))[3]     # marginea de jos a cardului de deasupra
        below = card_box(a, 645, round((card[3] + 40) * F))[1]
        check('paine', card, (22.5, 902.5, 921.5, 1077.5))
        k = WIDTH[g.name][key] / (card[2] - card[0])
        mid = g.y((above + below) / 2) + fm.LIFT_DY * g.unit()
        return g.lift(m.phone(plate, src), src, card, key, top=mid - k * (card[3] - card[1]) / 2)
    if key == 'recipes':
        card = card_box(a, 645, round(1200 * F))
        check('reteta', card, (35, 575, 909.5, 1325), 8)
        return g.lift(m.phone(plate, src), src, card, key, top=g.y(card[1]) - rm.RAISE * g.unit())
    if key == 'budget':
        card = card_box(a, 645, round(1200 * F))
        check('buget', card, (52, 881, 893, 1328), 30)
        k = WIDTH[g.name][key] / (card[2] - card[0])
        mid = g.y((card[1] + card[3]) / 2)
        return g.lift(m.phone(plate, src, pm.DIM), src, card, key, top=mid - k * (card[3] - card[1]) / 2)
    if key == 'stats':
        budget_src = os.path.join(FINISHED, FOLDERS['budget'], FILES['budget'][lang])
        base, shift = splice_stats(budget_src, src, tmpdir)
        card = card_box(a, 645, round(1200 * F))        # cardul de statistici, in captura de statistici
        check('statistici', card, (53, 971, 892, 1661), 30)
        k = m.SCALE * STATS_ENLARGE
        top = g.y(NAV_TOP - STATS_GAP) - k * (card[3] - card[1])
        back = bright_header(m.phone(plate, base, pm.DIM), m.phone(plate, base, HEADER_DIM), base, g)
        cx = g.x((card[0] + card[2]) / 2)
        w, h = k * (card[2] - card[0]), k * (card[3] - card[1])
        back = glow(back, (cx - w / 2, top, cx + w / 2, top + h), k * R[key], g)
        out = g.lift(back, brighten(src, tmpdir), card, key, top=top, k=k, cx=cx)
        over = (card[1] + shift) - (top - m.DY) / m.SCALE
        print(f'    statistici: urca {over:.0f}px (945) peste cardul de cheltuieli')
        return out
    raise ValueError(key)


def backup(lang, dev, n):
    dst = os.path.join(FINISHED, lang, dev['dir'], dev['name'].format(n=n))
    bak = os.path.join(BACKUP, lang, dev['dir'], dev['name'].format(n=n))
    if not os.path.exists(bak):
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(dst, bak)
    return dst, bak


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('langs', nargs='*', default=ORDER)
    ap.add_argument('--out', help='scrie aici (<out>/<Limba>/<dispozitiv>/...) in loc de pozele finale')
    ap.add_argument('--screens', default=','.join(FOLDERS))
    ap.add_argument('--devices', default='iphone,android')
    a = ap.parse_args()
    screens = a.screens.split(',')
    for lang in ORDER:   # backup intai, pentru toate limbile
        for name in ('iphone', 'android'):
            for n in SHOTS[name].values():
                backup(lang, sl.DEVICES[name], n)
    with tempfile.TemporaryDirectory() as tmpdir:
        for name in a.devices.split(','):
            dev, g = sl.DEVICES[name], Geo(name)
            plate = Image.open(backup('Romanian', dev, SHOTS[name]['family'])[1]).convert('RGB')   # rama si fundalul: poza cu familia (telefon drept)
            for lang in a.langs:
                for key in screens:
                    n = SHOTS[name][key]
                    dst, bak = backup(lang, dev, n)
                    out = build(key, g, plate, lang, tmpdir)
                    out = sw.keep_header(out, Image.open(bak).convert('RGB'), g.mod)
                    if a.out:
                        dst = os.path.join(a.out, lang, dev['dir'], dev['name'].format(n=n))
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                    out.save(dst, 'JPEG', quality=98, subsampling=0, optimize=True)
                    print(lang.ljust(11), name.ljust(8), str(n).rjust(2), key.ljust(8), FILES[key][lang])


if __name__ == '__main__':
    main()
