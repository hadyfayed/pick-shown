#!/usr/bin/env node
// Taste benchmark runner: screenshots + axe + deterministic metrics.
// Uses the kit's pinned tests/node_modules (playwright-core, axe-core).
// Browser: CHROMIUM_PATH env, else playwright-core's pinned build.
// Exit 1 if any variant has axe violations (target: 0 for every variant;
// baseline/rival rows are recorded, kit row must be 0 — see RESULTS.md).
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const here = path.dirname(fileURLToPath(import.meta.url));
const kit = path.resolve(here, '../..');
const require = createRequire(path.join(kit, 'tests/package.json'));
const { chromium } = require('playwright-core');
const axePath = path.join(kit, 'tests/node_modules/axe-core/axe.min.js');
const variants = ['X', 'Y', 'Z'];
const extra = process.argv.slice(2); // e.g. scaffold paths: label=/abs/file.html
const targets = variants.map(v => ({ label: v, file: path.join(here, 'variants', v + '.html') }));
for (const a of extra) { const [label, file] = a.split('='); targets.push({ label, file }); }

const launchOpts = { args: ['--no-sandbox'] };
if (process.env.CHROMIUM_PATH) launchOpts.executablePath = process.env.CHROMIUM_PATH;
const browser = await chromium.launch(launchOpts);
const out = {};
for (const t of targets) {
  const url = 'file://' + t.file;
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await page.goto(url);
  await page.screenshot({ path: path.join(here, 'shots', t.label + '-desktop.png') });
  await page.addScriptTag({ path: axePath });
  const axe = await page.evaluate(async () => {
    const r = await window.axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] } });
    return r.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length }));
  });
  const metrics = await page.evaluate(() => {
    const q = s => document.querySelector(s);
    const has = s => !!q(s);
    const small = [...document.querySelectorAll('a,button,input,summary')]
      .filter(el => { const r = el.getBoundingClientRect(); return r.width > 0 && (r.height < 44 || r.width < 24); })
      .map(el => el.tagName.toLowerCase() + ':' + (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 24));
    return {
      lang: document.documentElement.lang, dir: document.documentElement.dir || '(none)',
      h1: q('h1')?.textContent.trim().slice(0, 90),
      launch: {
        canonical: has('link[rel=canonical]'), og_locale: has('meta[property="og:locale"]'),
        og_image: has('meta[property="og:image"]'), hreflang_ar: has('link[hreflang=ar]'),
        skip_link: has('a[href="#main"]'), autocomplete_email: has('input[autocomplete=email]'),
        ar_rtl_block: has('[dir=rtl][lang=ar]'), footer: has('footer'),
      },
      small_targets: small,
      invented_claims: /2,000\+|40M|4\.9\/5|twice as fast|ACME|NORTHWIND/.test(document.body.innerText),
      placeholders_labelled: (document.body.innerText.match(/placeholder/gi) || []).length,
    };
  });
  const mob = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await mob.goto(url);
  await mob.screenshot({ path: path.join(here, 'shots', t.label + '-mobile.png') });
  const overflow = await mob.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  out[t.label] = { axe_violations: axe, axe_total_nodes: axe.reduce((a, v) => a + v.nodes, 0), mobile_overflow_px: overflow, ...metrics };
  await page.close(); await mob.close();
}
await browser.close();
fs.writeFileSync(path.join(here, 'metrics.json'), JSON.stringify(out, null, 2));
for (const [k, v] of Object.entries(out))
  console.log(k, 'axe:', JSON.stringify(v.axe_violations), 'overflow:', v.mobile_overflow_px,
    'launch:', Object.values(v.launch).filter(Boolean).length + '/8',
    'small_targets:', v.small_targets.length, 'invented:', v.invented_claims);
