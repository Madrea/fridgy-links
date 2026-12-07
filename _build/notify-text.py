#!/usr/bin/env python3
"""Rescrie mesajul din cardul de notificare de pe site (img/<lang>/notify.webp) cu textul nou.

Pornește de la cardul decupat de notify-card.py (_build/img-original/<lang>/notify.webp): păstrează
rândul de sus ("Rispy" + ora) și iconița, albește restul și scrie mesajul cu Inter Regular, la aceeași
mărime și pe aceleași linii de bază ca notificarea originală (măsurate în store-shots-lang.py, mutate
în coordonatele cardului). Emoji-urile sunt PNG-uri Noto (Google, Apache 2.0) din fonts/emoji/.
Numele din fiecare limbă e cel din notificarea originală.

    python3 _build/notify-card.py && python3 _build/notify-text.py [ro de ...]
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, '_build', 'fonts', 'Inter-Regular.ttf')
EMOJI_DIR = os.path.join(ROOT, '_build', 'fonts', 'emoji')

MSG = {
    'ro': 'Hei Maria! 🕐 Laptele mai are o zi. Eu n-aș mai amâna 😉',
    'en': "Hey Emma! 🕐 The milk has one day left. I wouldn't put it off 😉",
    'de': 'Hey Anna! 🕐 Die Milch hält nur noch einen Tag. Ich würde nicht länger warten 😉',
    'fr': "Coucou Emma ! 🕐 Le lait n'a plus qu'un jour. Moi, je n'attendrais pas 😉",
    'nl': 'Hé Anne! 🕐 De melk is nog één dag goed. Ik zou niet langer wachten 😉',
    'sv': 'Hej Anna! 🕐 Mjölken håller bara en dag till. Jag skulle inte vänta 😉',
    'da': 'Hej Emma! 🕐 Mælken holder kun én dag mere. Jeg ville ikke vente 😉',
    'hu': 'Szia Anna! 🕐 A tejnek már csak egy napja van. Én nem halogatnám 😉',
    'es': '¡Hola, Lucía! 🕐 A la leche le queda un día. Yo no lo dejaría para luego 😉',
    'it': 'Ehi Luca! 🕐 Il latte ha ancora un giorno. Io non aspetterei oltre 😉',
    'pt': 'Olá, Marta! 🕐 O leite só tem mais um dia. Eu não deixava para depois 😉',
    'pl': 'Hej Anno! 🕐 Mleko ma jeszcze tylko jeden dzień. Lepiej nie zwlekać 😉',
    'cs': 'Ahoj Jane! 🕐 Mléko vydrží už jen jeden den. Radši to neodkládej 😉',
    'sk': 'Ahoj Peter! 🕐 Mlieko vydrží už len jeden deň. Radšej to neodkladaj 😉',
    'fi': 'Hei Mikko! 🕐 Maidolla on enää yksi päivä. Minä en lykkäisi enää 😉',
    'et': 'Hei Kristjan! 🕐 Piimal on jäänud veel üks päev. Mina enam ei viivitaks 😉',
    'lv': 'Sveiks, Jāni! 🕐 Pienam atlikusi tikai viena diena. Es vairs neatliktu 😉',
    'lt': 'Labas, Jonai! 🕐 Pienui liko tik viena diena. Aš nebeatidėliočiau 😉',
    'el': 'Γεια σου Γιώργο! 🕐 Το γάλα έχει μόνο μία μέρα ακόμα. Εγώ δεν θα το ανέβαλλα 😉',
    'bg': 'Здравей, Иване! 🕐 Млякото има още само един ден. По-добре не отлагай 😉',
    'hr': 'Hej Ivane! 🕐 Mlijeko ima još samo jedan dan. Bolje ne odgađaj 😉',
    'sl': 'Živjo Luka! 🕐 Mleko ima samo še en dan. Raje ne odlašaj 😉',
    'ga': 'Haigh, a Sheáin! 🕐 Níl ach lá amháin fágtha ag an mbainne. Ní chuirfinn siar é 😉',
    'mt': 'Ħello Joseph! 🕐 Il-ħalib fadallu ġurnata biss. Jien ma nistennix aktar 😉',
}

SIZE = 28.5                  # Inter Regular, ca în notificarea originală
X, RIGHT = 129, 764          # marginea stângă a textului și cea dreaptă (unde se termină ora)
BASE0, STEP = 84.5, 36.5     # linia de bază a primului rând și distanța dintre rânduri
TITLE_BOT, TITLE_LEFT = 55, 131   # jos și stânga titlului pe cardul românesc
H3 = 188                     # înălțimea cardului cu 3 rânduri
ICON_X = (20, 110)           # coloanele în care stă iconița
EM = 33                      # mărimea emoji-ului (cât flacăra din original)
EM_DROP = 5                  # cât coboară emoji-ul sub linia de bază
R, SS = 38, 4

EMOJI_RE = re.compile('([\U0001F300-\U0001FAFF])')


def emoji_img(ch):
    return Image.open(os.path.join(EMOJI_DIR, '%x.png' % ord(ch))).convert('RGBA')


def tokens(msg):
    out = []
    for part in EMOJI_RE.split(msg):
        if not part:
            continue
        if EMOJI_RE.fullmatch(part):
            out.append(('e', part))
        else:
            out.extend(('t', w) for w in part.split(' ') if w)
    return out


def width(toks, f):
    w, prev = 0.0, None
    for kind, s in toks:
        if prev is not None:
            w += f.getlength(' ')
        w += EM if kind == 'e' else f.getlength(s)
        prev = kind
    return w


def wrap(msg, f):
    lines, cur = [], []
    for t in tokens(msg):
        if cur and width(cur + [t], f) > RIGHT - X:  # aceeași lățime în toate limbile
            lines.append(cur)
            cur = [t]
        else:
            cur.append(t)
    lines.append(cur)
    return lines


def alpha(w, h):
    ys, xs = np.mgrid[0:h * SS, 0:w * SS].astype(float)
    xs, ys = (xs + .5) / SS, (ys + .5) / SS
    qx = np.abs(xs - w / 2) - w / 2 + R
    qy = np.abs(ys - h / 2) - h / 2 + R
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - R
    a = (d <= 0).astype(float).reshape(h, SS, w, SS).mean((1, 3))
    return Image.fromarray(np.round(a * 255).astype(np.uint8))


def render(lang):
    src = Image.open(os.path.join(ROOT, '_build', 'img-original', lang, 'notify.webp')).convert('RGBA')
    W = src.width
    f = ImageFont.truetype(FONT, SIZE)
    lines = wrap(MSG[lang], f)
    H = H3 + round(STEP * (len(lines) - 3))   # cardul se scurtează/lungește cu câte un rând

    # titlul "Rispy": primul grup de rânduri cu text închis; la engleză e cu ~5px mai sus și mai la stânga
    a = np.asarray(src.convert('RGB')).astype(int)
    dark = a[:, ICON_X[1]:W // 2].min(2) < 120
    rows = np.nonzero(dark.any(1))[0]
    t_bot = rows[0]
    while t_bot + 1 in rows:
        t_bot += 1
    t_left = np.nonzero(dark[rows[0]:t_bot + 1].any(0))[0].min() + ICON_X[1]
    dy, dx = t_bot - TITLE_BOT, t_left - TITLE_LEFT

    card = Image.new('RGBA', (W, H), (255, 255, 255, 255))
    card.paste(src.crop((ICON_X[1], 0, W, t_bot + 1)), (ICON_X[1], 0))  # titlul și ora
    # iconița: pătratul albastru găsit pe card, centrat pe verticală
    blue = (a[:, :, 2] - a[:, :, 0]) > 60
    blue[:, ICON_X[1]:] = False
    ys, xs = np.nonzero(blue)
    ib = (xs.min() - 2, ys.min() - 2, xs.max() + 3, ys.max() + 3)
    icon = src.crop(ib)
    card.paste(icon, (ib[0], round(H / 2 - icon.height / 2)))

    k = 4
    big = ImageFont.truetype(FONT, SIZE * k)
    mask = Image.new('L', (W * k, H * k), 0)
    md = ImageDraw.Draw(mask)
    emojis = []
    space = f.getlength(' ')
    for i, line in enumerate(lines):
        x, base = X + dx, BASE0 + dy + i * STEP
        for j, (kind, s) in enumerate(line):
            if j:
                x += space
            if kind == 'e':
                emojis.append((s, x, base))
                x += EM
            else:
                md.text((x * k, base * k), s, font=big, fill=255, anchor='ls')
                x += f.getlength(s)
    card.paste((0, 0, 0, 255), (0, 0), mask.resize((W, H), Image.LANCZOS))
    for s, x, base in emojis:
        e = emoji_img(s).resize((EM, EM), Image.LANCZOS)
        card.alpha_composite(e, (round(x), round(base + EM_DROP - EM)))

    card.putalpha(alpha(W, H))
    card.save(os.path.join(ROOT, 'img', lang, 'notify.webp'), 'WEBP', quality=90, method=6)
    return len(lines), card.size


for lang in sys.argv[1:] or sorted(MSG):
    print(lang, *render(lang))
