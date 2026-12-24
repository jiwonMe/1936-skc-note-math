// Hands out the web font and writes down which sites use it: the name of the
// site, the day and a count. Nothing about the visitor is kept.
const FONT = 'https://cdn.jsdelivr.net/gh/jiwonMe/1936-skc-note-math@';
const BADGE = 'https://jiwonme.github.io/1936-skc-note-math/assets/badge.svg';
const DAY = 86400;

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (request.method !== 'GET' && request.method !== 'HEAD') return new Response(null, { status: 405, headers: { allow: 'GET, HEAD' } });
    if (url.pathname === '/usage') return usage(request, env);
    if (url.pathname === '/') return Response.redirect('https://jiwonme.github.io/1936-skc-note-math/#use', 302);

    const [, version] = url.pathname.match(/^\/(v\d+\.\d+)\/note\.woff2$/) ?? [];
    const badge = url.pathname === '/badge.svg';
    if (!version && !badge) return new Response('Not found', { status: 404 });

    const known = request.headers.get('if-none-match');
    const file = await fetch(badge ? BADGE : `${FONT}${version}/docs/assets/note.woff2`, {
      headers: known ? { 'if-none-match': known } : {},
      cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': badge ? DAY : 365 * DAY, '400-599': 60 } },
    });
    if (request.method === 'GET' && (file.ok || file.status === 304)) {
      const place = badge ? siteOf(request.headers.get('referer'), url, true)
        // Chrome and Firefox name the site in Origin, but in Referer the style sheet, if it is a file. Safari sends only Referer.
        : siteOf(request.headers.get('origin') ?? request.headers.get('referer'), url);
      if (place) ctx.waitUntil(record(env.DB, place, badge ? 'badge' : 'font', version ?? ''));
    }
    const headers = new Headers({ 'access-control-allow-origin': '*', 'cross-origin-resource-policy': 'cross-origin', 'x-content-type-options': 'nosniff' });
    for (const key of ['content-type', 'etag']) if (file.headers.has(key)) headers.set(key, file.headers.get(key));
    // A browser asks again once a month, or once a day for the badge, so a site still in use stays on the list.
    headers.set('cache-control', file.ok || file.status === 304 ? `public, max-age=${badge ? DAY : 30 * DAY}` : 'no-store');
    return new Response(file.body, { status: file.status, headers });
  },
};

/** The public site an address belongs to, with its path for a badge if the browser sends one. Never the query, which can hold secrets. */
export function siteOf(address, own, path = false) {
  let page;
  try { page = new URL(address); } catch { return null; }
  const host = page.hostname.replace(/\.$/, '');
  if (!/^https?:$/.test(page.protocol) || host === own.hostname || host.length > 253) return null;
  // Drafts on one's own machine and names inside a company's network are nobody else's business.
  if (!/\.[a-z][a-z0-9-]*$/.test(host) || /\.(local|localhost|localdomain|internal|intranet|lan|home|corp|private|test|invalid|arpa)$/.test(host)) return null;
  if (!path || page.pathname === '/') return host;
  let rest = page.pathname;
  try { rest = decodeURI(rest); } catch {}
  return (host + rest).slice(0, 300);
}

async function record(db, place, kind, version) {
  try {
    await db.prepare(`INSERT INTO uses (place, kind, version, day, count) VALUES (?, ?, ?, date('now', '+9 hours'), 1)
      ON CONFLICT DO UPDATE SET count = count + 1`).bind(place, kind, version).run();
  } catch (error) { console.error(error); }
}

const ORDER = { last: '마지막', first: '처음', month: '최근 30일', total: '전체' };

async function usage(request, env) {
  if (!await allowed(request, env.USAGE_KEY)) {
    return new Response('Password needed', { status: 401, headers: { 'www-authenticate': 'Basic realm="usage", charset="UTF-8"', 'cache-control': 'no-store' } });
  }
  const asked = new URL(request.url).searchParams.get('sort');
  const sort = Object.hasOwn(ORDER, asked) ? asked : 'last';
  const { results } = await env.DB.prepare(`SELECT place, group_concat(DISTINCT kind) AS kinds, max(version) AS version,
      min(day) AS first, max(day) AS last, sum(count) AS total,
      sum(CASE WHEN day > date('now', '+9 hours', '-30 days') THEN count ELSE 0 END) AS month
    FROM uses GROUP BY place ORDER BY ${sort} DESC, total DESC LIMIT 1000`).all();
  const rows = results.map(use => `<tr><td><a href="https://${safe(use.place)}" rel="noreferrer">${safe(use.place)}</a></td>
    <td>${use.kinds.includes('font') ? '폰트' : ''}${use.kinds === 'font' || use.kinds === 'badge' ? '' : ', '}${use.kinds.includes('badge') ? '배지' : ''}</td>
    <td>${safe(use.version)}</td><td>${use.first}</td><td>${use.last}</td><td>${use.month}</td><td>${use.total}</td></tr>`);
  const heads = Object.entries(ORDER).map(([key, name]) => `<th scope="col"${key === sort ? ' aria-sort="descending"' : ''}><a href="?sort=${key}">${name}</a></th>`).join('');
  return new Response(`<!doctype html>
<html lang="ko">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>폰트 사용처</title>
<style>
  body { margin: 0; padding: 64px clamp(24px, 7vw, 112px); font: 16px/1.6 system-ui, sans-serif; color: light-dark(#111, #e8e8e8); background: light-dark(#fff, #0e0e0e) }
  h1 { margin: 0 0 32px; font-size: 26px; font-weight: 500 }
  p { max-width: 44em; margin: 32px 0 0; word-break: keep-all; color: light-dark(#4a4a4a, #a3a3a3); font-size: 15px }
  div { overflow-x: auto }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums }
  th, td { padding: 12px 24px 12px 0; border-bottom: 1px solid light-dark(#11111126, #e8e8e824); text-align: left; white-space: nowrap }
  th { font-weight: 400; color: light-dark(#4a4a4a, #a3a3a3) }
  td:first-child { white-space: normal; overflow-wrap: anywhere; min-width: 14em }
  :is(th, td):nth-last-child(-n+2) { text-align: right }
  a { color: inherit; text-decoration-color: #8888; text-underline-offset: 4px }
  [aria-sort] a { color: light-dark(#111, #e8e8e8); text-decoration: underline 2px light-dark(#ff3600, #ff4416) }
</style>
<h1>폰트 사용처 ${new Set(results.map(use => use.place.split('/')[0])).size}곳</h1>
<div><table><thead><tr><th scope="col">사이트</th><th scope="col">방법</th><th scope="col">버전</th>${heads}</tr></thead>
<tbody>${rows.join('\n') || '<tr><td colspan="7">아직 기록이 없습니다.</td></tr>'}</tbody></table></div>
<p>방문자 한 명이 같은 사이트에서 폰트는 30일에 한 번, 배지는 하루에 한 번쯤 셉니다. Safari와 Firefox는 배지를 단 페이지 대신 도메인만 알려 줍니다. 요청 헤더는 꾸며 낼 수 있어 사이트 이름은 틀릴 수 있고 횟수는 어림값입니다. 배지 없이 폰트를 내려받아 쓰는 곳, GitHub README에 단 배지, PDF와 그림은 잡히지 않습니다.</p>
</html>`, { headers: {
    'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex',
    'content-security-policy': "default-src 'none'; style-src 'unsafe-inline'", 'referrer-policy': 'no-referrer', 'x-content-type-options': 'nosniff',
  } });
}

const safe = text => String(text).replace(/[&<>"']/g, c => `&#${c.charCodeAt()};`);

async function allowed(request, key) {
  const [scheme, code] = (request.headers.get('authorization') ?? '').split(' ');
  if (!key || scheme !== 'Basic') return false;
  let given;
  try { given = new TextDecoder().decode(Uint8Array.from(atob(code ?? ''), c => c.charCodeAt())); } catch { return false; }
  // Digests are compared, so the time it takes tells nothing about the key.
  const digest = async text => new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))).join();
  return await digest(given.slice(given.indexOf(':') + 1)) === await digest(key);
}
