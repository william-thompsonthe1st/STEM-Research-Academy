// Optional browser regression test. Run with Node, Playwright and Flask installed.
// PYTHON points at the dashboard interpreter. All browser requests are intercepted.
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const {chromium} = require('playwright');

async function run() {
  const html = execFileSync(process.env.PYTHON || 'python3', ['-c',
    "from robot_server.app import app; import sys; sys.stdout.buffer.write(app.test_client().get('/').data)"
  ]);
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
  try {
    const page = await browser.newPage({viewport: {width: 1280, height: 800}});
    page.setDefaultTimeout(6000);
    const posts = [], errors = [];
    let polls = 0;
    page.on('pageerror', error => errors.push(error.message));
    await page.addInitScript(() => {
      window.pad = {axes: [0, 0, 0], buttons: [{pressed: false}]};
      navigator.getGamepads = () => [window.pad];
    });
    await page.route('**/*', route => {
      const request = route.request();
      const path = new URL(request.url()).pathname;
      if (request.method() === 'POST') posts.push({path, body: request.postDataJSON()});
      if (path === '/') return route.fulfill({contentType: 'text/html; charset=utf-8', body: html});
      if (path.startsWith('/static/')) return route.fulfill({path: 'robot_server' + path});
      if (path.startsWith('/api/vision/')) {
        polls++;
        const detections = [1, 2].map(number => ({
          number, label: 'person', position: number === 1 ? 'left' : 'right',
          confidence: .8, upper_color: 'blue', lower_color: 'gray', nearby_bags: [],
          x1: 100 * number, x2: 100 * number + 75, y1: 40, y2: 340
        }));
        return route.fulfill({json: {enabled: true, available: true, updated_at_ms: Date.now(),
          frame_width: 640, frame_height: 480, detections}});
      }
      return route.fulfill({json: {camera_available: true, server_time_ms: Date.now()}});
    });
    await page.goto('http://sahur.test/');
    await page.click('[data-vision-toggle="3tsahur"]');
    const report = page.locator('[data-report="3tsahur"]');
    await report.click();
    const dialog = page.locator('#person-report');
    const person = dialog.locator('#report-person');
    assert(await dialog.locator('#report-download').isDisabled());
    await person.selectOption('1');
    const field = dialog.locator('[data-field="gender"] input');
    const value = 'Test WASD c g r';
    await field.pressSequentially(value);
    assert.equal(await field.inputValue(), value);
    assert.equal(await dialog.locator('form').evaluate(form => form.checkValidity()), false);
    await dialog.locator('[data-field="gender"] select').selectOption('self_reported');
    await dialog.locator('[data-field="ethnicity"] input').fill('Test entry');
    await dialog.locator('[data-field="ethnicity"] select').selectOption('incident_record');
    await person.selectOption('2');
    assert.equal(await field.inputValue(), '');
    await field.fill('Second draft');
    await person.selectOption('1');
    assert.equal(await field.inputValue(), value);
    const stamp = await dialog.locator('#report-frame').textContent();
    const previous = polls;
    await page.evaluate(() => { window.pad.axes[1] = 1; });
    await page.waitForTimeout(750);
    assert(polls > previous);
    await page.keyboard.press('Escape');
    assert(await dialog.isVisible());
    const file = page.waitForEvent('download');
    await dialog.locator('#report-download').click();
    const record = JSON.parse(fs.readFileSync(await (await file).path(), 'utf8'));
    assert.equal(record.camera_estimates.number, 1);
    assert(stamp.includes(record.result_time));
    assert.deepEqual(record.reported_demographics.gender, {value, source: 'self_reported'});
    assert.equal(record.reported_demographics.ethnicity.source, 'incident_record');
    assert.deepEqual(record.reported_demographics.age, {value: null, source: 'unknown'});
    assert(!JSON.stringify(record).includes('Second draft'));
    await dialog.locator('#report-close').click();
    await page.waitForTimeout(250);
    assert(posts.filter(p => p.path === '/api/drive').length >= 2);
    for (const {path, body} of posts) {
      if (path.endsWith('/drive')) {
        for (const axis of ['forward', 'strafe', 'rotate', 'x', 'y']) assert(!body[axis]);
      } else assert.equal(path, '/api/vision/3tsahur');
    }
    assert(!JSON.stringify(posts).includes(value));
    await report.click();
    await person.selectOption('1');
    assert.equal(await field.inputValue(), '');
    await page.setViewportSize({width: 375, height: 720});
    assert(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth));
    assert.deepEqual(errors, []);
    console.log('Report export, draft isolation, controls and mobile width passed.');
  } finally {
    await browser.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
