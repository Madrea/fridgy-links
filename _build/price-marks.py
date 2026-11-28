#!/usr/bin/env python3
"""Marcheaza sumele din sectiunea de planuri ca /prices.js sa le poata inlocui dupa tara vizitatorului.

  <bdi data-p="0">  pretul planului Free, unde e scris cu moneda (cs, pl, lt)
  <bdi data-p="m">  pretul lunar Premium
  <bdi data-p="y">  pretul anual Premium
  <bdi data-p="s">  procentul economisit (doar numarul)
si adauga <script src="/prices.js" defer> inainte de </body>. Idempotent.
"""
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AMOUNT = r'(?:&euro;\s?|€)?\d[\d ,.]*(?:&nbsp;|\s)?(?:&euro;|€|lei|Kč|kr|Ft|zł)?'


def wrap(m, kind):
    return f'<bdi data-p="{kind}">{m}</bdi>'


def process(html):
    if 'data-p="m"' in html:
        return html

    def price_div(m):
        inner = m.group(1)
        if '<span>' in inner:
            amount, rest = inner.split(' <span>', 1) if ' <span>' in inner else inner.split('<span>', 1)
            sep = ' <span>' if ' <span>' in inner else '<span>'
            return f'<div class="plan-price">{wrap(amount, "m")}{sep}{rest}</div>'
        if re.fullmatch(AMOUNT, inner):
            return f'<div class="plan-price">{wrap(inner, "0")}</div>'
        return m.group(0)

    html, n = re.subn(r'<div class="plan-price">(.*?)</div>', price_div, html)

    def year(m):
        text = m.group(1)
        amt = re.search(r'(?:&euro;\s?)?\d[\d ,.]*\d(?:&nbsp;|\s)?(?:&euro;|€|lei|Kč|kr|Ft|zł)?', text)
        text = text[:amt.start()] + wrap(amt.group(0).rstrip(), 'y') + text[amt.start() + len(amt.group(0).rstrip()):]
        text = re.sub(r'(\d+)((?:&nbsp;)?%)', lambda p: wrap(p.group(1), 's') + p.group(2), text)
        return f'<span class="plan-year">{text}</span>'

    html = re.sub(r'<span class="plan-year">([^<]+)</span>', year, html)
    html = html.replace('</body>', '<script src="/prices.js" defer></script>\n</body>', 1)
    return html


def main():
    out = subprocess.run(['git', 'ls-files', '*index.html'], cwd=ROOT, capture_output=True, text=True, check=True)
    for rel in out.stdout.split():
        if rel.startswith('_build/') or rel == 'app/index.html':
            continue
        path = os.path.join(ROOT, rel)
        with open(path, encoding='utf-8') as f:
            html = f.read()
        if 'plan-price' not in html:
            continue
        new = process(html)
        if new != html:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(new)
            print('ok', rel)


if __name__ == '__main__':
    main()
