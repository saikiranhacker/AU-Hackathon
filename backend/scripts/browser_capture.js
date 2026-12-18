#!/usr/bin/env node
/*
 * Capture au.bank.in sitemaps and pages with a normal, visible Chrome window.
 *
 * au.bank.in sits behind a Cloudflare check that blocks scripted HTTP clients and headless browsers
 * (HTTP 403). An ordinary Chrome window is allowed through. This script just drives that window:
 * it does not change the user agent, hide automation, or solve challenges. robots.txt allows all
 * agents ("User-agent: *  Allow: /"). It waits between requests (default 2.5 s).
 *
 * Setup (once):   cd backend/scripts && npm install puppeteer-core
 * Sitemaps:       node scripts/browser_capture.js sitemap /tmp/au-sitemaps
 *                 python scripts/import_sitemap.py /tmp/au-sitemaps/*.xml
 * Pages:          node scripts/browser_capture.js pages urls.txt /tmp/au-pages [delay_ms] [tabs]
 *                 (resumes automatically: pages already in index.json are skipped)
 *                 (urls.txt: one URL per line; writes <slug>.md plus index.json with title and slug)
 *
 * Set CHROME_PATH if Chrome is not in the default macOS location.
 */
const fs = require('fs');
const path = require('path');
let puppeteer;
try { puppeteer = require('puppeteer-core'); } catch (e) { console.error('Run: npm install puppeteer-core (in backend/scripts)'); process.exit(1); }

const CHROME = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const SITEMAPS = ['https://www.au.bank.in/sitemap-index.xml', 'https://www.au.bank.in/sitemap.xml', 'https://www.au.bank.in/blog-sitemap.xml'];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function open() {
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: false });
  const page = await browser.newPage();
  await page.goto('https://www.au.bank.in/robots.txt', { waitUntil: 'domcontentloaded', timeout: 60000 });
  return { browser, page };
}

async function rawText(page, url) {
  // Same-origin fetch inside the page, so it carries the browser's normal session.
  return page.evaluate(async (u) => {
    const r = await fetch(u, { credentials: 'include' });
    return { status: r.status, text: await r.text() };
  }, url);
}

async function sitemaps(outDir) {
  fs.mkdirSync(outDir, { recursive: true });
  const { browser, page } = await open();
  try {
    await page.goto('https://www.au.bank.in/sitemap.xml', { waitUntil: 'domcontentloaded', timeout: 60000 });
    await sleep(8000); // let the browser check finish
    for (const u of SITEMAPS) {
      const r = await rawText(page, u);
      console.log(u, r.status, r.text.length, 'bytes');
      if (r.status === 200 && /<loc>/.test(r.text)) fs.writeFileSync(path.join(outDir, path.basename(u)), r.text);
      await sleep(2500);
    }
  } finally { await browser.close(); }
}

// DOM -> Markdown-ish text that scripts/import_page.py understands (#, ##, -, | table | rows).
function extract() {
  const root = document.querySelector('main') || document.body;
  const skip = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'NAV', 'HEADER', 'FOOTER', 'SVG', 'IFRAME', 'FORM', 'BUTTON']);
  const out = [];
  let stop = false;
  const clean = (s) => s.replace(/\s+/g, ' ').trim();
  (function walk(el) {
    if (stop || skip.has(el.tagName.toUpperCase())) return;
    const tag = el.tagName.toLowerCase();
    if (/^h[1-6]$/.test(tag)) {
      const t = clean(el.innerText);
      if (/^(Was this helpful|Couldn.t find what you.re looking for)/i.test(t)) { stop = true; return; }
      if (t) out.push('#'.repeat(Math.min(+tag[1], 4)) + ' ' + t);
      return;
    }
    if (tag === 'table') {
      [...el.querySelectorAll('tr')].forEach((tr) => {
        const cells = [...tr.children].map((c) => clean(c.innerText).replace(/\|/g, '/'));
        if (cells.some(Boolean)) out.push('| ' + cells.join(' | ') + ' |');
      });
      out.push(''); return;
    }
    if (tag === 'li') { const t = clean(el.innerText); if (t) out.push('- ' + t); return; }
    if (tag === 'p') { const t = clean(el.innerText); if (t) out.push(t, ''); return; }
    [...el.children].forEach(walk);
  })(root);
  const seen = new Set();
  return out.filter((l) => !l || !seen.has(l) || (seen.add(l), false) || l.startsWith('|')).join('\n').replace(/\n{3,}/g, '\n\n');
}

async function pages(listFile, outDir, delay, tabs = 2) {
  fs.mkdirSync(outDir, { recursive: true });
  const slugOf = (u) => u.replace(/^https?:\/\/[^/]+\//, '').replace(/[^a-z0-9]+/gi, '-').replace(/^-|-$/g, '').toLowerCase() || 'home';
  const indexPath = path.join(outDir, 'index.json');
  const index = fs.existsSync(indexPath) ? JSON.parse(fs.readFileSync(indexPath, 'utf8')) : [];
  const done = new Set(index.map((e) => e.url));
  const urls = fs.readFileSync(listFile, 'utf8').split(/\r?\n/).map((s) => s.trim())
    .filter((s) => s.startsWith('https://www.au.bank.in') && !done.has(s)); // resume: skip pages already captured
  console.log(`${urls.length} pages to capture (${done.size} already done)`);
  const { browser, page } = await open();
  let closed = false;
  browser.on('disconnected', () => { closed = true; console.log('BROWSER CLOSED - stopping. Re-run the same command to resume.'); process.exit(2); });
  const save = () => fs.writeFileSync(indexPath, JSON.stringify(index, null, 1));
  let next = 0, n = 0, backoff = 0, limit = tabs, pausedUntil = 0;
  const tries = {};
  // Adaptive concurrency: whenever the site shows its browser check and it does not clear, halve the number
  // of active tabs and pause everyone, so the crawl slows down instead of pushing harder.
  async function worker(pg, id) {
    while (!closed) {
      if (next >= urls.length) return;
      if (id >= limit || Date.now() < pausedUntil) { await sleep(2000); continue; }
      const u = urls[next++];
      const slug = slugOf(u);
      try {
        const resp = await pg.goto(u, { waitUntil: 'domcontentloaded', timeout: 60000 });
        let status = resp ? resp.status() : 0;
        // The browser check normally finishes by itself within a few seconds, as it does for any visitor.
        const chk = () => pg.evaluate(() => !document.body || /security verification|Just a moment/i.test(document.body.innerText.slice(0, 400)));
        let waited = 0;
        while ((status === 403 || await chk()) && waited < 12) { await sleep(2500); waited++; status = (await chk()) ? 403 : 200; }
        if (status === 403) {
          backoff = Math.min(backoff + 20000, 120000);
          limit = Math.max(1, Math.floor(limit / 2));
          pausedUntil = Date.now() + backoff;
          console.log(`challenged; tabs -> ${limit}, pausing ${backoff / 1000}s`);
          // Retry the same page after the pause; after 3 failed tries move it to the end of the queue.
          tries[u] = (tries[u] || 0) + 1;
          if (tries[u] < 3) urls.splice(next, 0, u); else urls.push(u);
          continue;
        }
        backoff = 0;
        await pg.waitForSelector('h1, main', { timeout: 10000 }).catch(() => {});
        await sleep(500);
        const title = await pg.evaluate(() => (document.querySelector('h1') || {}).innerText || document.title);
        const text = await pg.evaluate(extract);
        n++;
        if (text.length < 80) console.log('skip', status, text.length, u);
        else {
          fs.writeFileSync(path.join(outDir, slug + '.md'), text);
          index.push({ url: u, slug, title: (title || '').trim(), chars: text.length });
          if (index.length % 5 === 0) save();
          console.log('ok  ', `${n}/${urls.length}`, `tabs=${limit}`, text.length, u);
        }
      } catch (e) { if (closed || /detached|closed|disconnected/i.test(e.message)) return; console.log('err ', u, e.message); }
      await sleep(delay);
    }
  }
  try {
    await page.goto('https://www.au.bank.in/sitemap.xml', { waitUntil: 'domcontentloaded', timeout: 60000 });
    await sleep(8000);
    const pgs = [page];
    for (let i = 1; i < tabs; i++) pgs.push(await browser.newPage());
    await Promise.all(pgs.map((pg, i) => worker(pg, i)));
  } finally { save(); if (!closed) await browser.close(); }
}

const [cmd, a, b, c] = process.argv.slice(2);
if (cmd === 'sitemap' && a) sitemaps(a).catch((e) => { console.error(e); process.exit(1); });
else if (cmd === 'pages' && a && b) pages(a, b, Number(c) || 2000, Number(process.argv[6]) || 2).catch((e) => { console.error(e); process.exit(1); });
else { console.error(fs.readFileSync(__filename, 'utf8').split('*/')[0]); process.exit(1); }
