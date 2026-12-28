import { expect, test } from '@playwright/test';

test('ten trips to Greenland leave nothing behind on the graphics card', async ({ page }) => {
  test.setTimeout(150_000);
  // the calm version falls faster but loads and frees exactly the same things
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('?test&quality=phone&domain=greenland');
  const counts: string[] = [];
  for (let i = 0; i < 10; i++) {
    const m = await page.evaluate(async () => {
      const b = await new Promise<any>((ok) => { const f = (): void => { const x = (globalThis as any).__battleworld; if (x?.flow.state === 'orbit') ok(x); else setTimeout(f, 50); }; f(); });
      const wait = (s: string): Promise<void> => new Promise((ok) => { const f = (): void => { if (b.flow.state === s) ok(); else setTimeout(f, 50); }; f(); });
      const enter = [...document.querySelectorAll<HTMLButtonElement>('#card button')].find((x) => x.textContent === 'Walk around')!, busy = document.querySelector<HTMLButtonElement>('#card button.go')!;
      while (busy.disabled) await new Promise((ok) => setTimeout(ok, 50));
      enter.click(); await wait('roam');
      // read at the very moment of arrival: back in orbit the next visit starts loading at once, and would be counted too
      return await new Promise<{ geometries: number; textures: number }>((ok) => {
        let done = false;
        b.flow.on((now: string) => { if (now !== 'orbit' || done) return; done = true; const { geometries, textures } = b.stage.r.info.memory; ok({ geometries, textures }); });
        b.flow.send('leave');
      });
    });
    counts.push(`${m.geometries}/${m.textures}`);
    console.log(`  trip ${i + 1}: ${counts[i]}`);
  }
  expect(new Set(counts.slice(1)).size).toBe(1);
});
