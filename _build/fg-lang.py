#!/usr/bin/env python3
"""Feature Graphic (Google Play, 1024x500) pentru cele 16 limbi noi.

Pornim de la cel englezesc din `_backup Feature Graphic 2026-11-20/`, cu logo-ul Rispy pus de fg-logo.py:
  - textul din stanga (titlu, subtitlu, cele 3 pastile) se sterge si se redeseneaza: titlu Poppins Bold ~40
    negru, subtitlu Poppins Medium 32 gri, pastile Poppins Medium 14 albe pe albastru #0980FF, inaltime 26,
    12-13px margine, 9px intre ele (masurate pe pozele engleza/romana). Bulgara: Montserrat, greaca:
    Commissioner (ca in store-shots-lang.py). Malteza: ħ = h + bara.
  - telefoanele sunt aceleasi machete ca in poza 1 de Android ("Android Phone - 1.0.jpg"), micsorate la
    0.3667 (omografiile HR / HL, potrivite prin minimizarea diferentei de imagine, eroare mediana < 1 nivel
    de gri). Telefonul din dreapta (Previzualizare) se copiaza din poza 1 de Android a limbii. Telefonul din
    stanga e acoperit in poza de Android de cel din dreapta mai mult decat aici, asa ca ecranul lui se face
    din captura nativa a limbii (exact ca in store-shots-lang.py: aceeasi omografie scan_H, aceeasi
    eticheta "Total" rescrisa), compusa cu HL.

Utilizare: fg-lang.py [cod ...]   (implicit toate 16)  [--out <dir>]
"""
import argparse
import importlib.util
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fl = load('fg_logo', 'fg-logo.py')
sl = load('store_shots_lang', 'store-shots-lang.py')
fp = load('fg_phones', 'fg-phones.py')
FONTS_DIR = os.path.join(HERE, 'fonts')
FINISHED = os.path.join(fl.DOCS, 'fridgy finished')

# (titlu, subtitlu, pastila 1, pastila 2, pastila 3); sensul: Stop Food Waste / Save Money /
# Receipt scanning / Smart recipes / Expiry alerts. Scrise ca text nativ, verificate de un al doilea model.
TEXTS = {
    'es': ('Di adiós al desperdicio', 'Ahorra dinero', 'Escaneo de tickets', 'Recetas inteligentes', 'Avisos de caducidad'),
    'it': ('Basta sprechi in cucina', 'Risparmia sulla spesa', 'Scansione scontrini', 'Ricette smart', 'Avvisi di scadenza'),
    'pt': ('Acaba com o desperdício', 'Poupa dinheiro', 'Leitura de talões', 'Receitas inteligentes', 'Alertas de validade'),
    'pl': ('Nie marnuj jedzenia', 'Oszczędzaj pieniądze', 'Skanowanie paragonów', 'Sprytne przepisy', 'Alerty terminu ważności'),
    'cs': ('Konec plýtvání jídlem', 'Ušetři peníze', 'Skenování účtenek', 'Chytré recepty', 'Hlídání trvanlivosti'),
    'sk': ('Koniec plytvania jedlom', 'Ušetri peniaze', 'Skenovanie bločkov', 'Chytré recepty', 'Upozornenia na trvanlivosť'),
    'bg': ('Спри разхищението на храна', 'Спести пари', 'Сканиране на бележки', 'Умни рецепти', 'Напомняния за срока'),
    'el': ('Τέλος στη σπατάλη φαγητού', 'Γλίτωσε χρήματα', 'Σάρωση αποδείξεων', 'Έξυπνες συνταγές', 'Ειδοποιήσεις λήξης'),
    'fi': ('Vähemmän ruokahävikkiä', 'Säästä rahaa', 'Kuittien skannaus', 'Älykkäät reseptit', 'Päiväysmuistutukset'),
    'et': ('Lõpeta toidu raiskamine', 'Hoia raha kokku', 'Tšekkide skannimine', 'Nutikad retseptid', 'Säilivusaja teavitused'),
    'lv': ('Beidz izšķērdēt pārtiku', 'Ietaupi naudu', 'Čeku skenēšana', 'Gudras receptes', 'Atgādinājumi par termiņiem'),
    'lt': ('Nebešvaistyk maisto', 'Taupyk pinigus', 'Čekių skenavimas', 'Išmanūs receptai', 'Galiojimo priminimai'),
    'hr': ('Stop bacanju hrane', 'Uštedi novac', 'Skeniranje računa', 'Pametni recepti', 'Upozorenja o isteku roka'),
    'sl': ('Nič več zavržene hrane', 'Prihrani denar', 'Skeniranje računov', 'Pametni recepti', 'Opozorila o roku uporabe'),
    'ga': ('Ná cuir bia amú', 'Sábháil airgead', 'Admhálacha a scanadh', 'Oidis chliste', 'Foláirimh dáta éaga'),
    'mt': ('Ieqaf il-ħela tal-ikel', 'Iffranka l-flus', 'Skennjar tal-irċevuti', 'Riċetti għaqlin', 'Twissijiet tal-iskadenza'),
}

INK, GREY, BLUE, WHITE = (0, 0, 0), (108, 120, 132), (9, 128, 255), (255, 255, 255)
X0 = 82                      # marginea stanga a textului (cerneala)
TITLE = {'size': 40, 'base': 270, 'max_w': 545, 'min': 30}
SUB = {'size': 32, 'base': 311, 'max_w': 545}
PILL = {'size': 14, 'top': 360, 'h': 26, 'pad': 13, 'gap': 9, 'x': 80, 'max_w': 560}
CLEAN = (40, 215, 640, 400)  # zona cu text de sters (fara telefoane)

# Android 1.0 -> Feature Graphic, pentru telefonul din dreapta (HR) si cel din stanga (HL)
HR = np.array([[0.366644648, -0.00004263, 609.49253212], [0.00004263, 0.366644648, -172.998674046],
               [-0.000000064, -0.000000009, 1.0]])
HL = np.array([[0.366671603, 0.000153231, 589.625809806], [-0.000153231, 0.366671603, -192.9791646],
               [-0.00000208, 0.000000256, 1.0]])
RIGHT_SEED, RIGHT_BOX = (900, 440), (795, 25, 945, 460)
LEFT_SEED, LEFT_BOX = (700, 300), (650, 45, 800, 480)


def fonts_for(code):
    bold, medium, _ = sl.FONTS.get(code, sl.POPPINS)
    return os.path.join(FONTS_DIR, bold), os.path.join(FONTS_DIR, medium)


def clean_text(img):
    """Sterge textul din CLEAN: pixelii de text (si o margine) se refac dintr-un polinom 2D pe gradient."""
    a = np.asarray(img).copy()
    x0, y0, x1, y1 = CLEAN
    sub = a[y0:y1, x0:x1].astype(float)
    ink = (sub.max(-1) - sub.min(-1) > 70) | (sub.sum(-1) < 640)
    hole = ndi.binary_dilation(ink, iterations=4)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    X = fl.poly_terms((xx - 340) / 300.0, (yy - 307) / 92.0, deg=5)
    out = sub.copy()
    for c in range(3):
        coef, *_ = np.linalg.lstsq(X[~hole], sub[..., c][~hole], rcond=None)
        out[..., c][hole] = X[hole] @ coef
    a[y0:y1, x0:x1] = np.clip(np.round(out), 0, 255).astype(np.uint8)
    return Image.fromarray(a)


def text_mask(size, text, font, x, base, k=4):
    """Masca (la 1x) a textului cu cerneala incepand la x, linia de baza `base`; ħ sintetizat."""
    W, H = size
    big = font.font_variant(size=font.size * k)
    plain = text
    for c, b in sl.SYNTH.items():
        if big.getmask(c).size == big.getmask('￿').size:
            plain = plain.replace(c, b)
    m = Image.new('L', (W * k, H * k), 0)
    d = ImageDraw.Draw(m)
    left = x * k - big.getbbox(plain, anchor='ls')[0]
    d.text((left, base * k), plain, font=big, fill=255, anchor='ls')
    for j, ch in enumerate(text):
        if ch != plain[j]:
            hx = left + big.getlength(plain[:j])
            bx0, by0, bx1, by1 = sl.synth_bar(big, plain[j])
            d.rectangle((hx + bx0, base * k + by0, hx + bx1, base * k + by1), fill=255)
    return m.resize(size, Image.LANCZOS)


def ink_width(font, text):
    plain = text
    for c, b in sl.SYNTH.items():
        plain = plain.replace(c, b)
    bb = font.getbbox(plain, anchor='ls')
    return bb[2] - bb[0]


def draw_texts(img, code):
    title, sub, *pills = TEXTS[code]
    bold_p, medium_p = fonts_for(code)
    size = TITLE['size']
    font = ImageFont.truetype(bold_p, size)
    while ink_width(font, title) > TITLE['max_w']:
        size -= 0.5
        if size < TITLE['min']:
            raise ValueError(f'{code}: titlu prea lung: {title}')
        font = ImageFont.truetype(bold_p, size)
    img.paste(INK, (0, 0), text_mask(img.size, title, font, X0, TITLE['base']))
    font = ImageFont.truetype(medium_p, SUB['size'])
    if ink_width(font, sub) > SUB['max_w']:
        raise ValueError(f'{code}: subtitlu prea lung: {sub}')
    img.paste(GREY, (0, 0), text_mask(img.size, sub, font, X0, SUB['base']))

    psize = PILL['size']
    while True:
        font = ImageFont.truetype(medium_p, psize)
        widths = [ink_width(font, p) + 2 * PILL['pad'] for p in pills]
        if sum(widths) + 2 * PILL['gap'] <= PILL['max_w'] or psize <= 12:
            break
        psize -= 0.5
    if sum(widths) + 2 * PILL['gap'] > PILL['max_w']:
        raise ValueError(f'{code}: pastilele nu incap: {pills}')
    k = 4
    W, H = img.size
    pm = Image.new('L', (W * k, H * k), 0)
    x = PILL['x']
    boxes = []
    for w in widths:
        ImageDraw.Draw(pm).rounded_rectangle((x * k, PILL['top'] * k, (x + w) * k, (PILL['top'] + PILL['h']) * k),
                                             radius=PILL['h'] * k // 2, fill=255)
        boxes.append(x)
        x += w + PILL['gap']
    img.paste(BLUE, (0, 0), pm.resize(img.size, Image.LANCZOS))
    # linia de baza: centrul vertical al majusculelor in pastila (ca in original: 367..377 -> 372.5)
    cap = font.getbbox('H', anchor='ls')
    base = PILL['top'] + PILL['h'] / 2 - (cap[1] + cap[3]) / 2
    for bx, p in zip(boxes, pills):
        img.paste(WHITE, (0, 0), text_mask(img.size, p, font, bx + PILL['pad'], round(base * 4) / 4))
    return img


def phone_mask(ref, seed, box, M):
    return sl.screen_mask(ref, seed, M, grey=175, limit=box)


def swap_phones(img, ref, code):
    folder = sl.FOLDERS[code]
    dev = sl.DEVICES['android']
    # dreapta: din poza 1 de Android a limbii (are deja Previzualizarea limbii, cu bonul romanesc)
    android1 = Image.open(os.path.join(FINISHED, folder, 'Android Phone', 'Android Phone - 1.0.jpg')).convert('RGB')
    mask_r = phone_mask(ref, RIGHT_SEED, RIGHT_BOX, HR @ dev['preview_H'])
    img.paste(sl.warp(android1, HR, img.size), (0, 0), mask_r)
    # stanga: captura nativa a limbii, ca in store-shots-lang (scan_H), apoi HL
    cfg = sl.lang_config(code)
    raw = os.path.join(FINISHED, folder)
    shot = sl.strip_native(sl.native(Image.open(os.path.join(raw, cfg['shots']['scan'])).convert('RGB')))
    if cfg.get('scan_total'):
        shot = sl.retitle_total(shot, cfg['scan_total'], FONTS_DIR)
    M = HL @ dev['scan_H']
    mask_l = np.asarray(phone_mask(ref, LEFT_SEED, LEFT_BOX, M), float)
    mask_l *= 1 - np.asarray(mask_r, float) / 255          # nu intra peste telefonul din dreapta
    img.paste(sl.warp(shot, M, img.size), (0, 0), Image.fromarray(mask_l.astype(np.uint8)))
    return img


def build(code):
    ref = Image.open(os.path.join(fl.BACKUP, 'Feature Graphic (English).jpg')).convert('RGB')
    img = fp.clean_old_phones(fl.replace_logo(ref))   # intai telefoanele, ca stergerea lor sa nu atinga textul
    img = clean_text(img)
    img = draw_texts(img, code)
    # telefoanele: perechea intreaga din poza 1 de Android a limbii (fg-phones.py)
    return fp.paste_pair(img, os.path.join(FINISHED, sl.FOLDERS[code], 'Android Phone', 'Android Phone - 1.0.jpg'), clean=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('codes', nargs='*')
    ap.add_argument('--out', default=fl.OUT)
    args = ap.parse_args()
    for code in args.codes or list(TEXTS):
        out = build(code)
        dst = os.path.join(args.out, f'Feature Graphic ({sl.FOLDERS[code]}).jpg')
        out.save(dst, quality=95, subsampling=0)
        print('scris', dst)


if __name__ == '__main__':
    main()
