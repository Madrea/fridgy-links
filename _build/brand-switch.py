#!/usr/bin/env python3
"""Switch de brand pentru site: afiseaza Fridgy sau Rispy.

Pana apare in magazine aplicatia redenumita, site-ul arata "Fridgy" (nume + logo), ca sa nu fie
neconcordante cu ce descarca lumea. Dupa lansarea Rispy se ruleaza `rispy` si totul revine.

Ce se schimba (in toate paginile .html publicate, nu in _build/):
  - numele "Rispy" <-> "Fridgy" (titluri, meta/og, JSON-LD, texte, footer, privacy, terms,
    inclusiv forme cu sufix: "Rispy-App", "Rispyben" etc.)
  - logo-ul /rispy-logo.png <-> /fridgy-logo.png (favicon, header, footer)
Ce NU se schimba: domeniul rispy.app, contact@rispy.app, linkurile din magazine, pozele
(mockup-urile, notificarea si og-*.jpg arata deja Fridgy).

Inlocuirea e reversibila pentru ca in pagini nu exista alt "Fridgy" scris cu majuscula
(id-ul pachetului si api.fridgy.org sunt cu litere mici si nu sunt atinse).

Utilizare:  python3 _build/brand-switch.py fridgy | rispy | status
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (cand e Rispy, cand e Fridgy)
PAIRS = [
    ('/rispy-logo.png', '/fridgy-logo.png'),
    ('Rispy', 'Fridgy'),  # case-sensitive: rispy.app / contact@rispy.app raman neatinse
]


def pages():
    out = subprocess.run(['git', 'ls-files', '*.html'], cwd=ROOT, capture_output=True, text=True, check=True)
    return [p for p in out.stdout.split() if not p.startswith('_build/')]


def count(text, word):
    return len(re.findall(re.escape(word), text))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'status'
    if mode not in ('fridgy', 'rispy', 'status'):
        sys.exit(__doc__)

    totals = {'Rispy': 0, 'Fridgy': 0}
    changed = 0
    for rel in pages():
        path = os.path.join(ROOT, rel)
        with open(path, encoding='utf-8') as f:
            text = f.read()
        totals['Rispy'] += count(text, 'Rispy')
        totals['Fridgy'] += count(text, 'Fridgy')
        if mode == 'status':
            continue
        new = text
        for rispy, fridgy in PAIRS:
            src, dst = (rispy, fridgy) if mode == 'fridgy' else (fridgy, rispy)
            new = new.replace(src, dst)
        if new != text:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(new)
            changed += 1

    if mode == 'status':
        state = 'Fridgy' if totals['Fridgy'] and not totals['Rispy'] else \
                'Rispy' if totals['Rispy'] and not totals['Fridgy'] else 'AMESTECAT'
        print(f"Site-ul arata acum: {state}  (Rispy: {totals['Rispy']}, Fridgy: {totals['Fridgy']})")
    else:
        print(f"{changed} fisiere modificate -> site-ul arata acum {mode.capitalize()}")


if __name__ == '__main__':
    main()
