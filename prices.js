// Tara vizitatorului (de la /geo, adica din IP, prin Netlify) decide:
//  1. preturile Premium: pagina are deja scris pretul monedei ei; scriptul il schimba doar daca tara
//     vizitatorului are alta moneda. Tari necunoscute -> ramane pretul paginii.
//  2. butoanele de magazin: App Store se deschide pe magazinul tarii (altfel ramane cel ales de pagina
//     dupa limba browserului), Google Play primeste gl=<tara> si hl=<limba paginii>.
// Regula: limba dupa om, banii dupa tara.
// Test: adauga ?country=CH (sau HU, CA, RO ...) la URL.
(function () {
  // moneda: [lunar, anual, % economisit la anual (ca in pagini)]
  var PRICES = {
    RON: [19.99, 179.99, 25],
    EUR: [3.99, 39.99, 16],
    SEK: [49, 499, 15],
    DKK: [39, 299, 36],
    PLN: [17.99, 149.99, 30],
    CZK: [99, 999, 16],
    HUF: [1490, 14990, 16],
    CHF: [4.5, 45, 16],
    CAD: [5.99, 59.99, 16]
  };
  var EURO = 'AT BE BG HR CY EE FI FR DE GR IE IT LV LT LU MT NL PT SK SI ES';
  var COUNTRY = { RO: 'RON', SE: 'SEK', DK: 'DKK', PL: 'PLN', CZ: 'CZK', HU: 'HUF', CH: 'CHF', CA: 'CAD' };
  EURO.split(' ').forEach(function (c) { COUNTRY[c] = 'EUR'; });
  // moneda in care e scrisa fiecare pagina
  var PAGE = { ro: 'RON', sv: 'SEK', da: 'DKK', pl: 'PLN', cs: 'CZK', hu: 'HUF' };

  var lang = document.documentElement.lang || 'en';
  var pageCur = PAGE[lang] || 'EUR';
  function play(cc) {
    document.querySelectorAll('a[href*="play.google.com/store/apps/details"]').forEach(function (a) {
      var u = new URL(a.href);
      u.searchParams.set('hl', lang);
      if (cc) u.searchParams.set('gl', cc);
      a.href = u.toString();
    });
  }
  play(null);

  function apply(country) {
    var cc = (country || '').toUpperCase();
    var cur = COUNTRY[cc];
    if (!cur) return;  // tara unde aplicatia nu e disponibila / necunoscuta: totul ramane ca in pagina
    document.querySelectorAll('a[href*="apps.apple.com"]').forEach(function (a) {
      a.href = a.href.replace(/apps\.apple\.com\/(?:[a-z]{2}\/)?app\//, 'apps.apple.com/' + cc.toLowerCase() + '/app/');
    });
    play(cc);
    if (cur === pageCur) return;
    var p = PRICES[cur];
    var dec = (p[0] % 1 || p[1] % 1) ? 2 : 0;
    var fmt = function (v, d) {
      try {
        return new Intl.NumberFormat(lang, { style: 'currency', currency: cur, minimumFractionDigits: d, maximumFractionDigits: d }).format(v);
      } catch (e) { return v + ' ' + cur; }
    };
    var vals = { '0': fmt(0, 0), m: fmt(p[0], dec), y: fmt(p[1], dec), s: String(p[2]) };
    document.querySelectorAll('[data-p]').forEach(function (el) {
      var v = vals[el.getAttribute('data-p')];
      if (v != null) el.textContent = v;
    });
  }

  var forced = new URLSearchParams(location.search).get('country');
  if (forced) return apply(forced);
  fetch('/geo', { cache: 'no-store' })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) { if (d) apply(d.country); })
    .catch(function () {});
})();
