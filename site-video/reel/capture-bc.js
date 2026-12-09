#!/usr/bin/env node
// Full-page phone captures for the Beyond Conversation before/after, plus where each section starts on the new site.
const { chromium, devices } = require('playwright'); const { execSync } = require('child_process'); const fs = require('fs'), path = require('path');
const ca = '/root/.ccr/agent-proxy-ca.crt'; const a = fs.existsSync(ca) ? ['--ignore-certificate-errors-spki-list=' + execSync(`openssl x509 -in ${ca} -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64`).toString().trim()] : [];
(async () => { let b; try { b = await chromium.launch({ channel: 'chromium', args: a }); } catch (e) { b = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || '/opt/pw-browsers/chromium', args: a }); }
  for (const [n, u] of [['bc_old', 'https://beyond-conversation.com/'], ['bc_new', 'https://the-sane-side.vercel.app/']]) {
    const ctx = await b.newContext({ userAgent: devices['iPhone 13'].userAgent, viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
    const p = await ctx.newPage(); await p.goto(u, { waitUntil: 'load', timeout: 90000 }).catch(e => console.log(n, e.message.slice(0, 60)));
    await p.waitForTimeout(4000); const H = await p.evaluate(() => document.documentElement.scrollHeight);
    for (let y = 0; y < H; y += 400) { await p.evaluate(y => scrollTo(0, y), y); await p.waitForTimeout(350); }
    await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(2000);
    await p.evaluate(() => { for (const el of document.querySelectorAll('body *')) { const c = getComputedStyle(el); if (c.position === 'fixed' && el.getBoundingClientRect().top > 100) el.style.display = 'none'; } });
    await p.screenshot({ path: path.join(__dirname, 'assets', n, 'm_full.jpg'), type: 'jpeg', quality: 90, fullPage: true });
    const secs = await p.evaluate(() => [...document.querySelectorAll('section, header, footer, main > div')].map(s => [Math.round(s.getBoundingClientRect().top + scrollY), Math.round(s.offsetHeight), (s.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 50)]).filter(s => s[1] > 200));
    console.log('=====', n, H); secs.forEach(s => console.log(s.join(' | ')));
    await ctx.close(); }
  await b.close(); })();
