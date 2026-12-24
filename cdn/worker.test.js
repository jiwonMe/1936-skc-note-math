// node --test cdn/worker.test.js
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { beforeEach, test } from 'node:test';
import worker, { siteOf } from './worker.js';

const CDN = 'https://cdn.example.com';
let db, env;

beforeEach(() => {
  db = new DatabaseSync(':memory:');
  db.exec(readFileSync(new URL('schema.sql', import.meta.url), 'utf8'));
  const statement = (sql, values = []) => ({
    bind: (...next) => statement(sql, next),
    run: async () => db.prepare(sql).run(...values),
    all: async () => ({ results: db.prepare(sql).all(...values) }),
  });
  env = { DB: { prepare: sql => statement(sql) }, USAGE_KEY: '긴 key' };
});

async function get(path, headers = {}, method = 'GET') {
  const waiting = [];
  const answer = await worker.fetch(new Request(CDN + path, { headers, method }), env, { waitUntil: job => waiting.push(job) });
  await Promise.all(waiting);
  return answer;
}
const uses = () => db.prepare('SELECT place, kind, version, count FROM uses ORDER BY place').all().map(row => ({ ...row }));
const login = key => ({ authorization: `Basic ${Buffer.from(`me:${key}`).toString('base64')}` });

test('writes down the site in Origin, and in Referer when there is no Origin', async () => {
  const font = await get('/v1.028/note.woff2', { origin: 'https://blog.example.com', referer: 'https://cdn.jsdelivr.net/style.css' });
  assert.equal(font.status, 302);
  assert.equal(font.headers.get('location'), 'https://cdn.jsdelivr.net/gh/jiwonMe/1936-skc-note-math@v1.028/docs/assets/note.woff2');
  assert.equal(font.headers.get('access-control-allow-origin'), '*');
  assert.equal(font.headers.get('cross-origin-resource-policy'), 'cross-origin');
  assert.equal(font.headers.get('cache-control'), 'public, max-age=2592000');
  await get('/v1.028/note.woff2', { referer: 'https://blog.example.com/' });
  assert.deepEqual(uses(), [{ place: 'blog.example.com', kind: 'font', version: 'v1.028', count: 2 }]);
});

test('counts neither a page without a name nor a look at the headers, and keeps the path of a font to itself', async () => {
  await get('/v1.028/note.woff2');
  await get('/v1.028/note.woff2', { origin: 'null' });
  await get('/v1.028/note.woff2', { origin: 'https://b.example.com' }, 'HEAD');
  await get('/v1.028/note.woff2', { referer: 'https://a.example.com/members/kim?x=1' });
  assert.deepEqual(uses().map(use => use.place), ['a.example.com']);
});

test('the badge names the page without its query', async () => {
  const badge = await get('/badge.svg', { referer: 'https://velog.io/@note/%EC%A0%81%EB%B6%84?token=secret#top' });
  assert.deepEqual(uses(), [{ place: 'velog.io/@note/적분', kind: 'badge', version: '', count: 1 }]);
  assert.equal(badge.headers.get('location'), 'https://jiwonme.github.io/1936-skc-note-math/assets/badge.svg');
  assert.equal(badge.headers.get('cache-control'), 'public, max-age=86400');
});

test('leaves out private machines and networks', () => {
  const own = new URL(CDN);
  for (const address of [null, '', 'null', 'http://localhost:3000', 'http://192.168.0.2', 'http://[::1]:80', 'https://wiki.corp', 'http://nas.local', 'http://intranet', 'file:///a.html', CDN]) {
    assert.equal(siteOf(address, own), null, String(address));
  }
  assert.equal(siteOf(`https://${'a'.repeat(300)}.com`, own), null);
  assert.equal(siteOf('https://xn--bj0bj06e.kr:8443/a', own), 'xn--bj0bj06e.kr');
  assert.equal(siteOf('https://a.com/%E0%A4%A', own, true), 'a.com/%E0%A4%A');
});

test('serves the font even when the record fails', async () => {
  env.DB = { prepare() { throw new Error('down'); } };
  assert.equal((await get('/v1.028/note.woff2', { origin: 'https://a.example.com' })).status, 302);
});

test('serves nothing else', async () => {
  const from = { origin: 'https://a.example.com', referer: 'https://a.example.com/' };
  for (const path of ['/v1.028/note-math.css', '/v1.028/other.js', '/v1.028/../note.woff2', `/v${'1'.repeat(99)}.1/note.woff2`, '/@main/note.woff2', '/usage/']) assert.equal((await get(path, from)).status, 404, path);
  assert.equal((await get('/v1.028/note.woff2', from, 'POST')).status, 405);
  assert.deepEqual(uses(), []);
});

test('shows the list only with the key, and as text', async () => {
  await get('/v1.028/note.woff2', { origin: 'https://a.example.com' });
  await get('/badge.svg', { referer: 'https://b.example.com/%3Cscript%3Ealert(1)%3C/script%3E' });
  for (const headers of [{}, login('wrong'), { authorization: 'Basic %%%' }, { authorization: 'Bearer x' }]) assert.equal((await get('/usage', headers)).status, 401);
  const page = await get('/usage?sort=total', login('긴 key'));
  const text = await page.text();
  assert.equal(page.status, 200);
  assert.match(text, /사용처 2곳/);
  assert.match(text, /a\.example\.com/);
  assert.doesNotMatch(text, /<script/);
  assert.equal((await get('/usage?sort=constructor', login('긴 key'))).status, 200);
  env.USAGE_KEY = undefined;
  assert.equal((await get('/usage', login('undefined'))).status, 401);
});

test('counts days in Korean time, sorts, and takes pages of one site as one place', async () => {
  const ago = days => new Date(Date.now() + 9 * 3600e3 - days * 864e5).toISOString().slice(0, 10);
  await get('/v1.028/note.woff2', { origin: 'https://now.example.com' });
  await get('/badge.svg', { referer: 'https://now.example.com/post/1' });
  assert.equal(db.prepare('SELECT day FROM uses').get().day, ago(0));
  const add = db.prepare("INSERT INTO uses VALUES ('old.example.com', 'font', 'v1.020', ?, ?)");
  add.run(ago(30), 7);
  add.run(ago(29), 5);
  const list = async sort => (await get(`/usage?sort=${sort}`, login('긴 key'))).text();
  const first = await list('first'), total = await list('total');
  assert.match(first, /사용처 2곳/);
  assert.match(first, /<td>5<\/td><td>12<\/td>/);
  assert.ok(first.indexOf('now.example.com') < first.indexOf('old.example.com'));
  assert.ok(total.indexOf('old.example.com') < total.indexOf('now.example.com'));
});
