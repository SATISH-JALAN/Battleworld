/** Shapes of the files in data/. The strict checks live in tests/unit/data.test.ts and run before every build. */
export interface Domain {
  number: number; id: string; name: string; ruler: string; ruler_later: string | null; echoes: string; series: string[];
  what_it_is: string; places: string[]; people: string[]; story: string; sources_disagree: string | null; sources: string[];
  checked: string; status: string; illustration: { colour: string };
}
export interface Source { title: string; where: string }
export interface Place { id: string; name: string; xz: [number, number]; radius_m: number; what: string; source: string; named_in_comic: boolean; landmark?: boolean }
export interface Moment { order: number; id: string; title: string; place: string; what_happens: string; captions: string[]; source: string; spoiler: boolean }
export interface Life { name: string; what: string; place: string; source: string }
export interface Line { kind: string; speaker: string; text: string; at_s: number; source: string }
export interface WalkData {
  id: string; origin: { title: string; source: string; what_happens: string }; places: Place[]; moments: Moment[]; life: Life[];
  unknown: string[]; sources_disagree: string[]; comic: { pages: { panels: { id: string; lines: Line[] }[] }[] };
}
export interface Character { id: string; name: string; domain: string; role: string; in_the_story: string; source: string; display: string }
/** Someone or something you can meet, as the data describes them. */
export interface Person { name: string; line: string; source: string }
/** How a line is shown: narration in a box, speech in a balloon, or Doom's green box. */
export type Voice = 'caption' | 'balloon' | 'doom';
export interface Quote {
  voice?: Voice; text: string; source: string }
