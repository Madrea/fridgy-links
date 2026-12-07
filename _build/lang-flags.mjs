// Meniul de limbi: ordonat alfabetic dupa numele din limba paginii (Intl.Collator), cu steag rotund
// in dreptul fiecarei limbi si pe buton. Se poate rula de mai multe ori (scoate steagurile vechi).
//   node _build/lang-flags.mjs
import fs from 'fs';
import path from 'path';

const ROOT = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const FLAG = {ro: 'ro', en: 'gb', es: 'es', fr: 'fr', de: 'de', it: 'it', pt: 'pt', nl: 'nl', pl: 'pl', cs: 'cz',
  sk: 'sk', hu: 'hu', sv: 'se', da: 'dk', fi: 'fi', et: 'ee', lv: 'lv', lt: 'lt', el: 'gr', bg: 'bg', hr: 'hr',
  sl: 'si', ga: 'ie', mt: 'mt'};
const flag = (l, cls) => `<img class="${cls}" src="/img/flags/${FLAG[l]}.webp" alt="" width="20" height="20" />`;

const CSS = `
/* meniu limbi: steaguri rotunde, doua coloane */
.lang-btn .flag-b{width:18px;height:18px;border-radius:50%;object-fit:cover;box-shadow:0 0 0 1.5px rgba(255,255,255,.22)}
.lang-btn{gap:7px;padding-left:9px}
.lang-menu{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:repeat(12,auto);grid-auto-flow:column;gap:2px;width:380px;min-width:0;padding:8px;max-height:min(82vh,560px)}
.lang-menu a{display:flex;align-items:center;gap:10px;padding:7px 10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lang-menu .flag{flex:none;width:22px;height:22px;border-radius:50%;object-fit:cover;
  box-shadow:0 0 0 1.5px rgba(255,255,255,.16),0 3px 8px -2px rgba(0,0,0,.6);transition:transform .2s}
.lang-menu a:hover .flag{transform:scale(1.12)}
.lang-menu a.active{background:linear-gradient(135deg,rgba(75,155,255,.2),rgba(124,92,255,.2));box-shadow:inset 0 0 0 1px rgba(120,160,255,.35)}
.lang-menu a.active .flag{box-shadow:0 0 0 2px #7fb2ff}
@media(max-width:960px){.nband-shot{justify-content:center}.nband-shot img{width:min(100%,420px)}}
@media(max-width:600px){.nband-shot img{width:min(100%,330px)}
  .lang{position:static}
  .lang-menu{left:12px;right:12px;width:auto;top:calc(100% + 2px);max-height:min(72vh,560px)}
  .lang-menu a{font-size:13.5px;padding:8px 8px;gap:8px}}
`;
const MARK = '/* meniu limbi: steaguri rotunde, doua coloane */';

const files = fs.readdirSync(ROOT).filter(d => FLAG[d] && fs.existsSync(path.join(ROOT, d, 'index.html')))
  .map(d => path.join(ROOT, d, 'index.html')).concat(path.join(ROOT, 'index.html'));

for (const f of files) {
  let html = fs.readFileSync(f, 'utf8');
  const lang = html.match(/<html lang="([a-z]+)"/)[1];
  const coll = new Intl.Collator(lang, {sensitivity: 'base'});

  html = html.replace(/(<div class="lang-menu">)(.*?)(<\/div>)/s, (m, open, inner, close) => {
    const items = [...inner.matchAll(/<a [^>]*hreflang="([a-z]+)"[^>]*>.*?<\/a>/gs)].map(x => {
      const a = x[0].replace(/<img class="flag"[^>]*>/, '');
      const name = a.replace(/<[^>]+>/g, '');
      return {l: x[1], name, a: a.replace(/(<a [^>]*>)/, `$1${flag(x[1], 'flag')}`)};
    });
    if (items.length !== 24) throw new Error(`${f}: ${items.length} limbi`);
    items.sort((x, y) => coll.compare(x.name, y.name));
    return open + items.map(i => i.a).join('') + close;
  });
  html = html.replace(/(<button class="lang-btn"[^>]*>)(?:<img class="flag-b"[^>]*>)?/, `$1${flag(lang, 'flag-b')}`);

  if (html.includes(MARK)) html = html.replace(new RegExp(`\\n${MARK.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')}[\\s\\S]*?\\n(?=</style>)`), CSS);
  else html = html.replace('</style>', CSS.slice(1) + '</style>');
  fs.writeFileSync(f, html);
  console.log(lang, html.match(/<div class="lang-menu">(.*?)<\/div>/s)[1].replace(/<img[^>]*>/g, '').replace(/<a[^>]*>/g, '').split('</a>').filter(Boolean).join(', '));
}
