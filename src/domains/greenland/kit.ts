import type { DomainKit, World } from '../index';
import { GUIDE } from './guide';
import { loadCast } from './cast';
import { makeFilm } from './film';
import { loadSets } from './sets';
import { makeThors } from './thors';
import { FIRES, GATE, MOMENT_AT, ROCK, SOLID, SPAWN, TRAIL, WRECK } from './layout';
import { loadPlants, trunks } from './plants';
import { boulders, loadProps, splatAt } from './props';
import { GreenlandScene } from './scene';

export const kit: DomainKit = {
  guide: GUIDE, plates: 'assets/comics/greenland/',
  async load(base, q, r, p, data): Promise<World> {
    const land = await GreenlandScene.load(base, q, r, p), s = land.shared, f = s.field, track = <T>(x: Promise<T>): Promise<T> => p.track(x);
    const [props, plants, cast, sets] = await Promise.all([loadProps(s, track), loadPlants(s, r, track), loadCast(s, r, data, track), loadSets(s, track)]), thors = makeThors(s);
    for (const e of [...props, ...plants, cast.extra, thors, sets]) land.add(e);
    return {
      scene: land.scene, camera: land.camera, ground: f, spawn: SPAWN, trail: TRAIL, boxes: SOLID, circles: [...trunks, ...boulders, ...cast.circles], cast: cast.members, film: makeFilm(land, cast, thors, sets, plants.map((x) => x.object), props),
      gate: { x: ROCK[0], z: ROCK[1], ...GATE }, figure: `${base}assets/models/figure.glb`, accent: '#9BE83C',
      spots: data.moments.map((moment) => { const at = MOMENT_AT[moment.id]; if (!at) throw new Error(`No spot for moment ${moment.id}`); return { moment, x: at[0], z: at[1] }; }),
      update: (dt, focus) => land.update(dt, focus), dispose: () => land.dispose(),
      near(x, z) {
        let water = 0;
        for (let i = 0; i < 8; i++) for (const d of [5, 14, 26]) if (f.at(x + Math.cos(i * 0.785) * d, z + Math.sin(i * 0.785) * d) < 0) water = Math.max(water, 1 - d / 34);
        const fire = Math.min(...FIRES.map((k) => Math.hypot(k[0] - x, k[1] - z)));
        return { water, trees: splatAt(s, x, z)[1], fire: Math.max(0, 1 - fire / 16), high: f.at(x, z) / 50 };
      },
      map: {
        half: 420,
        paint(size) {
          const c = document.createElement('canvas'), g = c.getContext('2d')!, d = g.createImageData(size, size), step = 840 / size;
          c.width = c.height = size;
          for (let j = 0; j < size; j++) for (let i = 0; i < size; i++) {
            const x = -420 + (i + 0.5) * step, z = -420 + (j + 0.5) * step, h = f.at(x, z), o = (j * size + i) * 4, [rock, green, mud] = splatAt(s, x, z);
            const lit = Math.max(0.35, Math.min(1.5, 1 + (h - f.at(x + 4, z - 2)) * -0.10));
            let col = [214, 140, 98];
            const mix = (to: number[], k: number): void => { col = col.map((v, n) => v + (to[n]! - v) * k); };
            mix([150, 88, 62], Math.min(1, rock * 0.9 + Math.max(0, h - 26) * 0.01)); mix([84, 110, 58], Math.min(1, green * 1.3)); mix([128, 96, 78], mud * 0.75);
            if (Math.hypot(x - WRECK.at[0], z - WRECK.at[1]) < 5) mix([70, 60, 56], 0.8);
            if (h < 0) col = [64, 92 - Math.max(-22, h) * -0.8, 98]; else col = col.map((v) => v * lit);
            // a contour every eight metres, like a drawn map
            if (h > 0 && Math.floor(h / 8) !== Math.floor(f.at(x + step, z) / 8)) col = col.map((v) => v * 0.8);
            if (h > 0 !== f.at(x + step, z) > 0 || h > 0 !== f.at(x, z + step) > 0) col = [38, 34, 34];
            d.data[o] = col[0]!; d.data[o + 1] = col[1]!; d.data[o + 2] = col[2]!; d.data[o + 3] = 255;
          }
          g.putImageData(d, 0, 0);
          return c;
        },
      },
    };
  },
};
