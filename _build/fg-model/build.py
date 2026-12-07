#!/usr/bin/env python3
"""Feature Graphic Google Play (1024x500), varianta noua "Bonul de azi / cina de mâine" (2026-12-05), 24 de limbi.

Layout-ul e cel aprobat de proprietar pe romana (template.html). Per limba:
  - cardul de reteta e decupat 1:1 din captura de retete a limbii (Z_NEW_RECIPE_SCREEN, maparea din new-screens.FILES);
  - cardul cu pieptul de pui e desenat ca cardurile cu un singur lot din aplicatie, cu numele si "4 zile" exact ca in
    captura de frigider a limbii (Z_NEW_FRIDGE_SCREEN);
  - textele (titlu, subtitlu, butoane, bon) sunt in texts.json, traduse nativ (Fable), nu cuvant cu cuvant.
Randare la scala 2 cu chromium, apoi micsorare Lanczos la 1024x500 (PNG). Iesire: Documente/Rispy Feature Graphic (Nou)/.

Utilizare: build.py [cod ...]   (implicit: toate)
"""
import html, importlib.util, json, os, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('new_screens', os.path.join(BUILD, 'new-screens.py'))
ns = importlib.util.module_from_spec(spec); spec.loader.exec_module(ns)
NAME = {'ro': 'Romanian', 'en': 'English', 'de': 'German', 'fr': 'French', 'hu': 'Hungarian', 'nl': 'Holland',
        'da': 'Danish', 'sv': 'Swedish', 'es': 'Spanish', 'it': 'Italian', 'pl': 'Polish', 'pt': 'Portuguese',
        'cs': 'Czech', 'el': 'Greek', 'fi': 'Finnish', 'sk': 'Slovak', 'bg': 'Bulgarian', 'hr': 'Croatian',
        'sl': 'Slovenian', 'lt': 'Lithuanian', 'lv': 'Latvian', 'et': 'Estonian', 'ga': 'Irish', 'mt': 'Maltese'}
# din capturile de frigider ale fiecarei limbi (numele produsului si eticheta "4 zile", exact ca in aplicatie)
APP = {'ro': ('Piept de pui', '4 zile'), 'en': ('Chicken breast', '4 days'), 'de': ('Hähnchenbrust', '4 Tage'),
       'fr': ('Blanc de poulet', '4 jours'), 'hu': ('Csirkemell', '4 nap'), 'nl': ('Kipfilet', '4 dagen'),
       'da': ('Kyllingebryst', '4 dage'), 'sv': ('Kycklingfilé', '4 dagar'), 'es': ('Pechuga de pollo', '4 días'),
       'it': ('Petto di pollo', '4 giorni'), 'pl': ('Pierś z kurczaka', '4 dni'), 'pt': ('Peito de frango', '4 dias'),
       'cs': ('Kuřecí prsa', '4 dny'), 'el': ('Στήθος κοτόπουλο', '4 μέρες'), 'fi': ('Broilerin rintafilee', '4 päivää'),
       'sk': ('Kuracie prsia', '4 dni'), 'bg': ('Пилешко филе', '4 дни'), 'hr': ('Pileća prsa', '4 dana'),
       'sl': ('Piščančje prsi', '4 dni'), 'lt': ('Vištienos krūtinėlė', '4 dienos'), 'lv': ('Vistas krūtiņa', '4 dienas'),
       'et': ('Kanafilee', '4 päeva'), 'ga': ('Brollach sicín', '4 lá'), 'mt': ('Sider tat-tiġieġ', '4 ijiem')}
OUT = os.path.join(ns.ss.DOCS, 'Rispy Feature Graphic (Nou)')
RECIPE_BOX = (48, 785, 1242, 1810)   # cardul primei retete in captura (1290x2796), acelasi in toate limbile
CHROME = os.path.expanduser('~/.cache/ms-playwright/chromium-1134/chrome-linux/chrome')
TMP = '/tmp/claude-1000/s/222908796049/scratchpad'


def num(v, fmt):
    if fmt == 'int_space_suffix':
        return f'{round(v):,}'.replace(',', ' ')
    s = f'{v:.2f}'
    return s if fmt == 'dec_dot_prefix' else s.replace('.', ',')


def money(v, t):
    n = num(v, t['price_fmt'])
    return t['currency'] + n if t['price_fmt'] == 'dec_dot_prefix' else f"{n} {t['currency']}"


def head(s):
    """Titlul: apostrof tipografic, iar semnele de punctuatie in Inter (in Plus Jakarta Sans au spatii mari, arata urat)."""
    s = html.escape(s.replace("'", '\u2019'), quote=False)
    return ''.join(f'<i class="p">{c}</i>' if c in '\u2019-,.:' else c for c in s)


def page(code, t):
    e = html.escape
    name, days = APP[code]
    rows = '\n'.join(f'<div class="r{" hl" if i == 1 else ""}"><span>{e(n)}</span><span>{num(p, t["price_fmt"])}</span></div>'
                     for i, (n, p) in enumerate(t['items']))
    total = sum(p for _, p in t['items'])
    return open(os.path.join(HERE, 'template.html')).read().format(
        lang=code, h1a=head(t['h1a']), h1b=head(t['h1b']), sub=e(t['sub']),
        pills=''.join(f'<div class="pill">{e(p)}</div>' for p in t['pills']),
        rtitle=e(t['receipt_title']), rows=rows, total_label=e(t['total_label']), total=num(total, t['price_fmt']),
        chicken=e(name), cprice=e(money(t['items'][1][1], t)), days=e(days))


def main():
    texts = json.load(open(os.path.join(HERE, 'texts.json')))
    codes = sys.argv[1:] or list(NAME)
    os.makedirs(os.path.join(HERE, 'cards'), exist_ok=True); os.makedirs(OUT, exist_ok=True)
    for code in codes:
        lang = NAME[code]
        src = os.path.join(ns.FINISHED, ns.FOLDERS['recipes'], ns.FILES['recipes'][lang])
        im = Image.open(src).convert('RGB').crop(RECIPE_BOX)
        im.resize((520, round(im.height * 520 / im.width)), Image.LANCZOS).save(os.path.join(HERE, 'cards', f'recipe-{code}.png'))
        with open(os.path.join(HERE, f'{code}.html'), 'w') as f:
            f.write(page(code, texts[code]))
        shot = os.path.join(TMP, f'fg-{code}.png')
        subprocess.run([CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
                        '--force-device-scale-factor=2', '--virtual-time-budget=15000', '--window-size=1024,700',
                        f'--screenshot={shot}', f'http://127.0.0.1:8080/_build/fg-model/{code}.html'],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        big = Image.open(shot).convert('RGB').crop((0, 0, 2048, 1000))
        big.save(os.path.join(HERE, 'out', f'{code}@2x.png')) if os.path.isdir(os.path.join(HERE, 'out')) else None
        dst = os.path.join(OUT, f'Feature Graphic ({lang}).png')
        big.resize((1024, 500), Image.LANCZOS).save(dst)
        print(code, lang, '->', dst)


if __name__ == '__main__':
    main()
