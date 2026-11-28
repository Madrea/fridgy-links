// Intoarce tara vizitatorului (din IP, de la Netlify), ca /prices.js sa afiseze pretul in moneda tarii.
export default (request, context) =>
  new Response(JSON.stringify({ country: context.geo?.country?.code || null }), {
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'private, no-store' },
  });

export const config = { path: '/geo' };
