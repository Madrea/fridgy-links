#!/usr/bin/env python3
"""Pozele de pe site (img/<cod>/*.webp) refacute din capturile noi (2026-12-05), in toate cele 24 de limbi.
budget.webp si notify.webp raman neschimbate (cerinta proprietarului).

  fridge    Z_NEW_FRIDGE_SCREEN, cardul cu paine ridicat (fridge-mockups.lift_card, cardul masurat pe captura)
  recipes   Z_NEW_RECIPE_SCREEN, prima reteta ridicata
  shopping  Z_NEW_SHOPPING_LIST_SCREEN (shopping-mockups.build)
  family    Z_NEW_KITCHENS_SCREEN
  profile   ca poza de magazin 7: captura de buget cu cardul alb de cheltuieli, ecranul intunecat, antetul
            albastru neintunecat, cardul de statistici ridicat deasupra barei de navigare
  scan      cut-scan.py pe poza de magazin iPhone 1 (care are deja ecranul nou si culorile noi in dreapta)
  habits, waste  decupate din pozele de magazin iPhone 8 si 9 (ca en-mockups.py), cu alfa din poza veche
  history   doar antetul recolorat in albastrul aplicatiei (gradientul antetului din captura de scanare)

Coordonatele de site: x = DX + SCALE * x945 (shopping-mockups.py), rama = family.webp din backup.
Bara de stare a capturilor se sterge cu new-screens.clean_status. Originalele: Documente/_backup Site 2026-12-05/<cod>/,
de unde citeste scriptul, deci se poate rula din nou.

Utilizare: site-new-screens.py [cod ...]   (implicit: toate)
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ns = load('new_screens', 'new-screens.py')
sc = load('new_scan_screen', 'new-scan-screen.py')
sl, sw = ns.sl, ns.sw
sm, fm, rm, pm = sl.sm, sl.fm, sl.rm, sl.pm
FINISHED = ns.FINISHED
BACKUP = os.path.join(ns.ss.DOCS, '_backup Site 2026-12-05')
CODES = sw.CODES                                     # limba -> cod
NAMES = ['fridge', 'recipes', 'shopping', 'family', 'profile', 'scan', 'habits', 'waste', 'history']
# decupajul pozelor inclinate din poza de magazin iPhone (en-mockups.py), cu numerele noi
TILT = {'habits': (8, (29.66, 877.63, 1116.67, 1595.59)), 'waste': (9, (0.00, 243.63, 1237.50, 1593.62))}
F = ns.F


class SiteGeo:   # pentru ns.bright_header: x = DX + SCALE * x945
    class mod:
        DX, DY, SCALE = sm.DX, sm.DY, sm.SCALE


def capture(key, lang, tmp):
    return ns.clean_status(os.path.join(FINISHED, ns.FOLDERS[key], ns.FILES[key][lang]), tmp, key)


def lift_on(base, shot_path, card, r, k, top, shadow, cx):
    """fridge-mockups.lift_card, dar peste o imagine data (RGBA), nu peste sm.build."""
    W, H = base.size
    x0, y0, x1, y1 = card
    ox, oy = cx - k * (x0 + x1) / 2, top - k * y0
    shot = Image.open(shot_path).convert('RGB')
    f = shot.size[0] / 945
    lifted = shot.transform((W, H), Image.AFFINE, (f / k, 0, -ox * f / k, 0, f / k, -oy * f / k), Image.BICUBIC)
    box = (ox + k * x0, oy + k * y0, ox + k * x1, oy + k * y1)
    m = Image.new('L', (W * sm.SS, H * sm.SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([v * sm.SS for v in box], k * r * sm.SS, fill=255)
    mask = m.resize((W, H), Image.LANCZOS)
    sh_dy, sh_blur, sh_op = shadow
    sh = Image.new('L', (W, H), 0)
    sh.paste(mask, (0, sh_dy))
    sh = sh.filter(ImageFilter.GaussianBlur(sh_blur)).point(lambda v: int(v * sh_op))
    rgb = np.asarray(base.convert('RGB')).astype(float) * (1 - np.asarray(sh, float)[:, :, None] / 255)
    out = Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).convert('RGBA')
    out.paste(lifted.convert('RGBA'), (0, 0), mask)
    out.putalpha(ImageChops.lighter(base.getchannel('A'), mask))
    return out


def build_fridge(lang, frame, out, tmp):
    src = capture('fridge', lang, tmp)
    a = ns.arr(src)
    card = ns.card_box(a, 645, round(990 * F))
    above = ns.card_box(a, 645, round(740 * F))[3]
    below = ns.card_box(a, 645, round((card[3] + 40) * F))[1]
    ns.check('paine', card, (22.5, 902.5, 921.5, 1077.5))
    mid = sm.SCALE * (above + below) / 2 + sm.DY + fm.LIFT_DY
    top = mid - fm.K * (card[3] - card[1]) / 2
    fm.lift_card(src, frame, out, card, fm.R_CARD, fm.K, top, (fm.SH_DY, fm.SH_BLUR, fm.SH_OP))


def build_recipes(lang, frame, out, tmp):
    src = capture('recipes', lang, tmp)
    card = ns.card_box(ns.arr(src), 645, round(1200 * F))
    ns.check('reteta', card, (35, 575, 909.5, 1325), 8)
    fm.lift_card(src, frame, out, card, rm.R_CARD, rm.K, sm.SCALE * card[1] + sm.DY - rm.RAISE, rm.SHADOW, rm.CX)


def build_profile(lang, frame, out, tmp):
    src = capture('stats', lang, tmp)
    budget_src = os.path.join(FINISHED, ns.FOLDERS['budget'], ns.FILES['budget'][lang])
    base, _ = ns.splice_stats(budget_src, src, tmp)
    dim_p, full_p = os.path.join(tmp, 'dim.webp'), os.path.join(tmp, 'full.webp')
    sm.build(base, frame, dim_p, pm.DIM)
    sm.build(base, frame, full_p, ns.HEADER_DIM)
    dim, full = Image.open(dim_p).convert('RGBA'), Image.open(full_p).convert('RGBA')
    back = ns.bright_header(dim.convert('RGB'), full.convert('RGB'), base, SiteGeo).convert('RGBA')
    back.putalpha(dim.getchannel('A'))
    card = ns.card_box(ns.arr(src), 645, round(1200 * F))
    ns.check('statistici', card, (53, 971, 892, 1661), 30)
    k = sm.SCALE * ns.STATS_ENLARGE
    top = sm.DY + sm.SCALE * (ns.NAV_TOP - ns.STATS_GAP) - k * (card[3] - card[1])
    cx = sm.DX + sm.SCALE * (card[0] + card[2]) / 2
    lift_on(back, ns.brighten(src, tmp), card, ns.R['stats'], k, top, pm.SHADOW, cx).save(
        out, 'WEBP', quality=90, method=6)


def build_tilt(name, lang, old, out):
    n, (x, y, w, h) = TILT[name]
    ref = Image.open(old).convert('RGBA')
    src = Image.open(os.path.join(FINISHED, lang, 'iPhone 6.9', f'iPhone 6.9_ - {n}.0.jpg')).convert('RGB')
    rgb = src.resize(ref.size, Image.LANCZOS, box=(x, y, x + w, y + h)).convert('RGBA')
    rgb.putalpha(ref.getchannel('A'))
    rgb.save(out, 'WEBP', quality=90, method=6)


def build_history(lang, old, out):
    im = Image.open(old).convert('RGBA')
    screen = np.asarray(sm.rr_mask(im.size, sm.SCREEN, sm.R_IN)).astype(np.float32)
    screen = screen * (1 - np.asarray(sm.rr_mask(im.size, sm.ISLAND, sm.R_ISL, grow=2)) / 255)
    s = sm.SCALE * 945 / 1290                         # captura nativa -> site
    Mx = np.array([[s, 0, sm.DX], [0, s, sm.DY], [0, 0, 1]])
    scan = Image.open(os.path.join(FINISHED, 'Z_NEW_SCANNING_SCREEN', sc.files()[lang])).convert('RGB')
    rgb = sc.recolor(im.convert('RGB'), screen.astype(np.uint8), Mx, sc.header_gradient(scan),
                     (-sc.FEATHER, -sc.FEATHER, 1290 + sc.FEATHER, 345))
    rgb = rgb.convert('RGBA')
    rgb.putalpha(im.getchannel('A'))
    rgb.save(out, 'WEBP', quality=90, method=6)


def main():
    codes = sys.argv[1:] or [CODES[l] for l in ns.ORDER]
    lang_of = {v: k for k, v in CODES.items()}
    for code in codes:                                # backup intai
        bak = os.path.join(BACKUP, code)
        os.makedirs(bak, exist_ok=True)
        for n in NAMES:
            if not os.path.exists(os.path.join(bak, n + '.webp')):
                shutil.copy2(os.path.join(ROOT, 'img', code, n + '.webp'), os.path.join(bak, n + '.webp'))
    # scan: din poza de magazin 1, pentru toate limbile cerute
    subprocess.run([sys.executable, os.path.join(HERE, 'cut-scan.py'), FINISHED, *codes], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        for code in codes:
            lang = lang_of[code]
            B = lambda n: os.path.join(BACKUP, code, n + '.webp')
            O = lambda n: os.path.join(ROOT, 'img', code, n + '.webp')
            frame = B('family')
            build_fridge(lang, frame, O('fridge'), tmp)
            build_recipes(lang, frame, O('recipes'), tmp)
            sm.build(capture('list', lang, tmp), frame, O('shopping'))
            sm.build(capture('family', lang, tmp), frame, O('family'))
            build_profile(lang, frame, O('profile'), tmp)
            for n in TILT:
                build_tilt(n, lang, B(n), O(n))
            build_history(lang, B('history'), O('history'))
            print(' ', code, lang, 'ok')


if __name__ == '__main__':
    main()
