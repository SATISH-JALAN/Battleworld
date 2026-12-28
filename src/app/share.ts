import type { Domain } from '../data/types';
import { firstSentence, rulerLine } from '../data/content';

/** The link that opens the guide on one domain. Holds the domain and nothing about the visitor. */
export function linkTo(d: Domain): string { const u = new URL(location.href); u.search = ''; u.hash = ''; u.searchParams.set('domain', d.id); return u.href; }

/** Draws a picture with the planet, the domain's name and one true sentence from data/. */
async function picture(d: Domain, globe: HTMLCanvasElement, seen: number): Promise<File | null> {
  const c = document.createElement('canvas'), g = c.getContext('2d');
  if (!g) return null;
  c.width = 1080; c.height = 1350;
  await document.fonts.load('700 60px "Archivo Variable"');
  g.fillStyle = '#020304'; g.fillRect(0, 0, 1080, 1350);
  const s = Math.max(1080 / globe.width, 900 / globe.height);
  g.drawImage(globe, (1080 - globe.width * s) / 2, (900 - globe.height * s) / 2, globe.width * s, globe.height * s);
  const f = g.createLinearGradient(0, 620, 0, 900); f.addColorStop(0, '#02030400'); f.addColorStop(1, '#020304'); g.fillStyle = f; g.fillRect(0, 620, 1080, 300);
  g.fillStyle = '#020304'; g.fillRect(0, 900, 1080, 450);
  g.fillStyle = d.illustration.colour; g.fillRect(64, 868, 84, 10);
  g.fillStyle = '#eef3ee'; g.font = '700 84px "Archivo Variable", Arial'; let z = 84;
  while (g.measureText(d.name).width > 950) g.font = `700 ${(z -= 4)}px "Archivo Variable", Arial`;
  g.fillText(d.name, 64, 968);
  g.fillStyle = '#a9b6ae'; g.font = '400 34px "Archivo Variable", Arial'; g.fillText(rulerLine(d), 64, 1022);
  g.fillStyle = '#eef3ee'; g.font = '400 38px "Archivo Variable", Arial';
  let y = 1092, line = '';
  for (const w of firstSentence(d.what_it_is).split(' ')) { const n = line ? `${line} ${w}` : w; if (g.measureText(n).width > 950) { g.fillText(line, 64, y); y += 50; line = w; } else line = n; }
  g.fillText(line, 64, y);
  g.fillStyle = '#a9b6ae'; g.font = '400 27px "Archivo Variable", Arial';
  g.fillText(`Battleworld, an unofficial fan guide. ${seen} of 41 domains seen.`, 64, 1296);
  return new Promise((ok) => c.toBlob((b) => ok(b ? new File([b], `battleworld-${d.id}.png`, { type: 'image/png' }) : null), 'image/png'));
}

/** Opens the phone's share sheet, or copies the link where there isn't one. Returns what to tell the visitor. */
export async function share(d: Domain, globe: HTMLCanvasElement, seen: number): Promise<string> {
  const url = linkTo(d), pic = await picture(d, globe, seen).catch(() => null);
  try {
    if (navigator.share) {
      const files = pic && navigator.canShare?.({ files: [pic] }) ? [pic] : undefined;
      await navigator.share({ title: `${d.name}, Battleworld`, text: firstSentence(d.what_it_is), url, ...(files ? { files } : {}) });
      return '';
    }
    await navigator.clipboard.writeText(url);
    return 'Link copied';
  } catch (e) { return (e as Error).name === 'AbortError' ? '' : `Copy this link: ${url}`; }
}
