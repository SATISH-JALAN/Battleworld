// Puts pictures side by side. node scripts/dev/sheet.mjs out.jpg width columns picture...
import sharp from 'sharp';
const [out, w, cols, ...f] = process.argv.slice(2), W = +w, C = +cols, t = await Promise.all(f.map((x) => sharp(x).resize(W).toBuffer())), H = (await sharp(t[0]).metadata()).height;
await sharp({ create: { width: W * C, height: H * Math.ceil(t.length / C), channels: 3, background: '#000' } }).composite(t.map((input, i) => ({ input, left: (i % C) * W, top: Math.floor(i / C) * H }))).jpeg({ quality: 82 }).toFile(out);
