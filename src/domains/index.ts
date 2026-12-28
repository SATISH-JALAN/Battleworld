import type * as THREE from 'three';
import type { Quality } from '../config';
import type { Person, WalkData } from '../data/types';
import type { GuideSpec } from '../book/spec';
import type { Progress } from '../engine/load';
import type { Circle, Box, XZ } from './greenland/layout';
import type { GateRing } from '../explore/walk';
import type { Pose } from '../engine/dive';
import type { Near } from '../audio/sound';
import type { Spot } from '../explore/discover';

/** How one instant of a story looks. */
export interface Frame { /** 1 is a drawn picture, 0 is life. */ ink: number; /** Colour of the light over the whole picture. */ gel: readonly [number, number, number]; /** Where shadows and detail gather. */ focus: THREE.Vector3 }
/** Plays a domain's story in its own world. The words are in stories/, the pictures here. */
export interface Film {
  /** Cuts to a picture, by chapter and shot. `opens` is true for the first of a chapter. */
  cut(chapter: string, shot: string, opens: boolean): void;
  /** Writes the camera. `k` is 0 to 1 through the shot, `at` its seconds. */
  frame(k: number, at: number, aspect: number, calm: boolean, out: Pose): Frame;
  /** Gives the world back to the visitor. */
  stop(): void;
  /** Every picture there is, as `chapter/shot`. */
  readonly pictures: readonly string[];
}
/** Someone standing in the world. `y` is the top of their head. */
export interface Member extends Person { x: number; y: number; z: number; reach: number; /** How deep its growl is, 0 to 1. People have none. */ growl?: number; /** The last loud thing it did, and how many there have been, so each is heard once. */ did?: { what: 'roar' | 'dirt' | 'splash' | 'thump'; n: number } }
/** What the engine needs from any walkable domain. A new domain supplies one of these and its data; nothing else changes. */
export interface World {
  scene: THREE.Scene; camera: THREE.PerspectiveCamera;
  update(dt: number, focus: THREE.Vector3): void;
  dispose(): void;
  ground: { at(x: number, z: number): number };
  spawn: { at: XZ; yaw: number };
  spots: Spot[]; trail: readonly XZ[]; boxes: readonly Box[]; circles: readonly Circle[]; gate?: GateRing;
  near(x: number, z: number): Near;
  /** Pictures for the map: baked light and what covers the ground. */
  map: { half: number; paint(size: number): HTMLCanvasElement };
  figure: string; accent: string;
  /** Who can be met here. */
  cast: readonly Member[];
  film: Film;
}
export interface DomainKit { guide: GuideSpec; plates: string; load(base: string, q: Quality, r: THREE.WebGLRenderer, p: Progress, data: WalkData): Promise<World> }

/** Loaded only when someone opens that domain. */
export const KITS: Record<string, () => Promise<DomainKit>> = { greenland: () => import('./greenland/kit').then((m) => m.kit) };
