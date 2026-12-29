import { chromium, expect, test, type Page } from '@playwright/test';

const errors: string[] = [];
const state = (p: Page): Promise<string> => p.evaluate(() => (globalThis as any).__battleworld?.flow.state ?? 'none');
const until = (p: Page, s: string, ms = 40_000): Promise<void> => expect.poll(() => state(p), { timeout: ms, intervals: [100] }).toBe(s);
test.beforeEach(({ page }) => {
  errors.length = 0;
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(e.message));
});
test.afterEach(() => { expect(errors).toEqual([]); });

type Stop = [at: number, ms: number, state: string];
/** Notes every frame that took longer than 100 ms, and when. */
const watch = (): void => { const g: Stop[] = ((globalThis as any).__stops = []); let last = 0; const f = (t: number): void => { if (last && t - last > 100) g.push([performance.timeOrigin + last, t - last, (globalThis as any).__battleworld?.flow.state ?? '']); last = t; requestAnimationFrame(f); }; requestAnimationFrame(f); };
const stops = (p: Page): Promise<Stop[]> => p.evaluate(() => (globalThis as any).__stops);

for (const [name, size, touch] of [['laptop', { width: 1280, height: 720 }, false], ['phone', { width: 390, height: 844 }, true]] as const) {
  test.describe(name, () => {
    // Some computers freeze every window for up to half a second now and then, even an empty one (scripts/dev/stall.mjs shows it).
    // So an empty window in a second Chrome runs beside the app. A stop counts as the computer's only if that window stopped at the same moment
    // and also stops when our app is closed. Otherwise it is ours: it gets another chance, and one that comes back every time fails.
    test.describe.configure({ retries: 2 });
    test.use({ viewport: size, hasTouch: touch, isMobile: touch });

    test('goes from the planet to walking and back, without stalls or errors', async ({ page }) => {
      test.setTimeout(240_000);
      const other = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=d3d11'] }), empty = await other.newPage();
      await empty.goto('about:blank'); await empty.evaluate(watch); await page.addInitScript(watch);
      await page.goto(`?test&quality=${name}`);
      await until(page, 'orbit');
      await expect(page.getByText('Unofficial fan project')).toBeVisible();
      await page.getByRole('button', { name: 'All domains' }).click();
      await page.getByRole('searchbox').fill('greenl');
      await page.getByRole('button', { name: /^Greenland/ }).click();
      await expect(page.getByText('Ruled by the Red King')).toBeVisible();
      await page.getByRole('button', { name: 'Watch the story' }).click();
      await until(page, 'book');
      await expect(page.getByRole('button', { name: 'Skip' })).toBeVisible();
      // turn pages until the last one, however many the guidebook has
      const inside = page.getByRole('button', { name: 'Begin' });
      for (let i = 0; i < 9 && !(await inside.isVisible()); i++) { await page.getByRole('button', { name: 'Next page' }).click(); await page.waitForTimeout(1100); }
      await inside.click();
      await until(page, 'story');
      await expect(page.locator('#story .words')).toHaveText(/This is Greenland/);
      await page.getByRole('button', { name: 'Pause' }).click(); const at = await page.evaluate(() => (globalThis as any).__battleworld.theatre.teller.player.at); await page.waitForTimeout(500);
      expect(await page.evaluate(() => (globalThis as any).__battleworld.theatre.teller.player.at)).toBe(at);
      await page.getByRole('button', { name: 'Play', exact: true }).click(); await page.waitForTimeout(700);
      await page.getByRole('button', { name: 'Step in here' }).click();
      await until(page, 'roam');
      const stall = await page.evaluate(() => (globalThis as any).__battleworld.worst * 1000);
      test.info().annotations.push({ type: 'slowest frame', description: `${stall.toFixed(0)} ms` });
      console.log(`  ${name}: slowest frame from the dive to the ground ${stall.toFixed(0)} ms (${await page.evaluate(() => (globalThis as any).__battleworld.worstAt)})`);
      const beside = await stops(empty), slow = (await stops(page)).filter((g) => ['dive', 'book', 'story', 'fall'].includes(g[2])), shared = slow.filter(([at, ms]) => beside.some(([a, d]) => a < at + ms && a + d > at));
      if (slow.length) console.log(`  ${name}: ${slow.length} stops over 100 ms, ${shared.length} of them in the empty window too: ${slow.map((g) => `${g[2]} ${g[1].toFixed(0)} ms${shared.includes(g) ? " (both)" : ""}`).join(", ")}`);
      expect(slow.length - shared.length, 'stops that only our app had').toBe(0);

      const before = await page.evaluate(() => (globalThis as any).__battleworld.explore.walker.z);
      if (touch) await page.evaluate(() => { const v = document.querySelector('#view')!, o = { pointerId: 5, pointerType: 'touch', bubbles: true }; (v as any).setPointerCapture = () => {}; v.dispatchEvent(new PointerEvent('pointerdown', { ...o, clientX: 90, clientY: 700 })); v.dispatchEvent(new PointerEvent('pointermove', { ...o, clientX: 90, clientY: 640 })); });
      else await page.keyboard.down('KeyW');
      await page.waitForTimeout(1800);
      if (touch) await page.evaluate(() => document.querySelector('#view')!.dispatchEvent(new PointerEvent('pointerup', { pointerId: 5, pointerType: 'touch', bubbles: true, clientX: 90, clientY: 640 })));
      else await page.keyboard.up('KeyW');
      expect(await page.evaluate(() => (globalThis as any).__battleworld.explore.walker.z)).toBeLessThan(before - 2);

      await page.getByRole('button', { name: 'Map', exact: true }).click();
      await expect(page.getByText('Not to scale')).toBeVisible();
      await page.getByRole('button', { name: 'Close Map' }).click();
      await page.getByRole('button', { name: 'Menu', exact: true }).click();
      await page.getByRole('button', { name: 'Return to orbit' }).click();
      await until(page, 'orbit');
      await expect(page.getByText(/You have found 1 of 9 places/)).toBeVisible();
      if (shared.length) { // is it really the computer? Close the app and see whether the empty window still stops
        await page.close(); await empty.waitForTimeout(1500); const n = (await stops(empty)).length;
        await expect.poll(async () => (await stops(empty)).length, { timeout: 120_000, intervals: [2000], message: 'the empty window never stopped by itself, so the stops were ours' }).toBeGreaterThan(n);
        console.log(`  ${name}: with the app closed, the empty window stopped by itself for ${(await stops(empty)).at(-1)![1].toFixed(0)} ms`);
      }
      await other.close();
    });
  });
}

test('asks before showing the ending', async ({ page }) => {
  await page.goto('?test&quality=phone&domain=greenland&enter&skip=comic&moment=10');
  await until(page, 'roam');
  await page.getByRole('button', { name: /Read: Who Doc Green was/ }).click();
  await expect(page.getByText('This shows how the story ends')).toBeVisible();
  await expect(page.getByRole('dialog').getByText('another Steve Rogers')).toHaveCount(0);
  await page.getByRole('button', { name: 'Read it', exact: true }).click();
  await expect(page.getByRole('dialog').getByText('another Steve Rogers')).toBeVisible();
});

test('a shared link opens on its domain, says where its facts come from, and offers the film', async ({ page }) => {
  await page.goto('?test&quality=phone&domain=doomstadt');
  await expect(page.getByRole('heading', { name: 'Doomstadt' })).toBeVisible();
  await page.getByText('Where this comes from').click();
  await expect(page.getByText('Secret Wars #2 (2015)')).toBeVisible();
  await page.getByRole('button', { name: 'Watch the story' }).click();
  await expect(page.locator('#story .words')).toHaveText(/This is Doomstadt/);
  await expect(page.locator('#clips video.on')).toHaveCount(1);
});

test('a domain that can only be watched asks before its ending, then offers the next story', async ({ page }) => {
  await page.goto('?test&quality=phone&domain=doomstadt');
  await page.getByRole('button', { name: 'Watch the story' }).click();
  await expect(page.locator('#story .words')).toHaveText(/This is Doomstadt/);
  await page.evaluate(() => { const t = (globalThis as any).__battleworld.theatre.teller.player; t.go(t.guarded); });
  await expect(page.getByText('The rest gives the ending away')).toBeVisible();
  await page.getByRole('button', { name: 'Show the ending' }).click();
  await expect(page.locator('#story .words')).toHaveText(/army marches on the castle/);
  await page.evaluate(() => (globalThis as any).__battleworld.theatre.teller.player.go(99));
  await expect(page.getByRole('button', { name: /^(Another story|Continue the story)/ })).toBeVisible();
  await expect(page.getByRole('button', { name: /^Go inside/ })).toHaveCount(0);
});

test.describe('the main story', () => {
  const jump = (p: Page, chapter: number): Promise<void> => p.evaluate((n) => { const t = (globalThis as any).__battleworld.theatre.teller; t.player.go(n); }, chapter);
  const last = (p: Page): Promise<void> => p.evaluate(() => { const t = (globalThis as any).__battleworld.theatre.teller, pl = t.player, c = t.t.script.chapters[pl.chapter]; pl.cut(c.shots.length - 1, false); }); // the last picture, which then runs out as usual

  test('starts from the globe, offers a side story between chapters, and goes on by itself', async ({ page }) => {
    await page.goto('?test&quality=phone'); await until(page, 'orbit');
    await page.getByRole('button', { name: 'Play the story' }).click();
    await expect(page.getByRole('button', { name: 'Play the recap' })).toBeVisible({ timeout: 30_000 }); // the journey begins with how everyone ended up here
    await page.getByRole('button', { name: 'Skip to the story' }).click();
    await expect(page.locator('#story .what b')).toHaveText('The last day');
    await expect(page.locator('#clips video.on')).toHaveCount(1);
    await jump(page, 1); await last(page);
    await expect(page.getByRole('button', { name: /^Meanwhile, in Greenland/ })).toBeVisible({ timeout: 30_000 });
    await expect(page.locator('#story .soon')).toHaveCount(1);
    await expect(page.locator('#story .card')).toBeHidden({ timeout: 20_000 }); // nobody chose
    expect(await page.evaluate(() => (globalThis as any).__battleworld.theatre.teller.player.chapter)).toBe(2);
    await page.keyboard.press('Escape'); await until(page, 'orbit');
    await expect(page.getByRole('button', { name: 'Go on with the story' })).toBeVisible();
  });

  test('keeps the visitor\u2019s place through a side story, and the ending behind a question', async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem('battleworld', JSON.stringify({ saga: 4, watched: ['recap'] })));
    await page.goto('?test&quality=phone&domain=utopolis');
    await page.getByRole('button', { name: 'Watch the story' }).click();
    await expect(page.locator('#story .words')).toHaveText(/Utopolis/); // the film itself, not the word that warms up the screen
    await page.evaluate(() => { const t = (globalThis as any).__battleworld.theatre.teller; t.player.allow(); t.player.go(99); });
    await page.getByRole('button', { name: /^Go on with the story/ }).click();
    await expect.poll(() => page.evaluate(() => { const t = (globalThis as any).__battleworld.theatre.teller; return `${t?.t.script.id} ${t?.player.chapter}`; }), { timeout: 15_000 }).toBe('secret_wars 4');
    await jump(page, 9);
    await expect(page.getByText('The rest gives the ending away')).toBeVisible();
    await page.getByRole('button', { name: 'Show the ending' }).click();
    await expect(page.locator('#story .words')).not.toHaveText('');
  });
});

test('with reduced motion, pages wait for the reader', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('?test&quality=phone&domain=greenland&enter');
  await until(page, 'book');
  await page.waitForTimeout(3500);
  expect(await page.evaluate(() => (globalThis as any).__battleworld.stage.book.page)).toBe(0);
  await page.getByRole('button', { name: 'Skip' }).click();
  await until(page, 'story');
});

test('the story stops before the ending, and the visitor decides', async ({ page }) => {
  await page.goto('?test&quality=phone&domain=greenland&enter&skip=book&chapter=7');
  await until(page, 'story');
  await expect(page.locator('#story .what b')).toHaveText('Carried into the mud');
  await page.getByRole('button', { name: /^Chapter 6/ }).click(); await expect(page.locator('#story .what b')).not.toHaveText('Carried into the mud');
  await page.getByRole('button', { name: 'Step in here' }).click(); await until(page, 'roam');
  await page.getByRole('button', { name: 'Back to the story' }).click(); await until(page, 'story');
  await page.keyboard.press('Escape'); await until(page, 'orbit');
});

test('the ending has to be asked for', async ({ page }) => {
  await page.goto('?test&quality=phone&domain=greenland&enter&skip=book');
  await until(page, 'story');
  await page.waitForTimeout(600); await page.getByRole('button', { name: /^Chapter 9/ }).click();
  await expect(page.getByText('The rest gives the ending away')).toBeVisible();
  await expect(page.locator('#story')).not.toContainText('Bucky');
  await page.getByRole('button', { name: 'Show the ending' }).click();
  await expect(page.locator('#story .what b')).toHaveText('The Red King');
});

test('the recap plays from the globe and gives the planet back', async ({ page }) => {
  await page.goto('?test&quality=phone'); await until(page, 'orbit');
  await page.getByRole('button', { name: 'Recap' }).click();
  await expect(page.getByText('how Doom got his power')).toBeVisible();
  await page.getByRole('button', { name: 'Play the recap' }).click();
  await expect(page.locator('#story .words')).toHaveText(/many universes/);
  await page.keyboard.press('ArrowRight'); await expect(page.locator('#story .what b')).toHaveText('The beings behind it');
  await page.waitForTimeout(800); await page.getByRole('button', { name: 'Back to the planet' }).click(); await until(page, 'orbit');
  await expect(page.getByRole('button', { name: 'All domains' })).toBeVisible();
});
