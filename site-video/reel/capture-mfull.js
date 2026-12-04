#!/usr/bin/env node
// Full-page phone screenshots (iPhone, 3x) for smooth scrolling inside a phone: assets/<name>/m_full.jpg
//   node reel/capture-mfull.js meji bibire
const { chromium, devices } = require('playwright'); const { execSync } = require('child_process'); const fs = require('fs'), path = require('path');
const SITES = { meji: 'https://meji-eight.vercel.app/', bibire: 'https://bibire-six.vercel.app/', throne: 'https://the-throneroom.vercel.app/', crib: 'https://www.getyourcrib.app/', moodring: 'https://moodring-five.vercel.app/' };
const spki = () => { const ca = '/root/.ccr/agent-proxy-ca.crt'; return fs.existsSync(ca) ? ['--ignore-certificate-errors-spki-list=' + execSync(`openssl x509 -in ${ca} -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64`).toString().trim()] : []; };
(async () => {
  let b; try { b = await chromium.launch({ channel: 'chromium', args: spki() }); } catch (e) { b = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || '/opt/pw-browsers/chromium', args: spki() }); }
  for (const n of process.argv.slice(2)) {
    const ctx = await b.newContext({ userAgent: devices['iPhone 13'].userAgent, viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
    const pg = await ctx.newPage(); await pg.goto(SITES[n], { waitUntil: 'networkidle', timeout: 90000 }).catch(() => {});
    await pg.waitForTimeout(3500);
    const close = async () => { await pg.getByText(/not right now|no thanks|maybe later/i).first().click({ timeout: 1000 }).catch(() => {}); await pg.keyboard.press('Escape'); };
    await close();
    const H = await pg.evaluate(() => document.documentElement.scrollHeight);
    for (let y = 0; y < H; y += 500) { await pg.evaluate(y => scrollTo(0, y), y); await pg.waitForTimeout(350); await close(); }
    await pg.evaluate(() => scrollTo(0, 0)); await pg.waitForTimeout(1500); await close();
    // hide fixed/sticky bars that would repeat or float mid-page in a full-page shot (keep the top header)
    await pg.evaluate(() => { for (const el of document.querySelectorAll('body *')) { const c = getComputedStyle(el); if (c.position === 'fixed' && el.getBoundingClientRect().top > 100) el.style.display = 'none'; } });
    await pg.screenshot({ path: path.join(__dirname, 'assets', n, 'm_full.jpg'), type: 'jpeg', quality: 90, fullPage: true });
    console.log(n, 'done', H); await ctx.close();
  }
  await b.close();
})();
