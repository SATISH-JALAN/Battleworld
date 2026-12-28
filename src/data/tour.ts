/** The eight-stop tour, moved over word for word from planet/index.html. It retells Secret Wars (2015) #1-9. */
export interface Stop { domain: string | null; title: string; text: string }
export const TOUR_SOURCE = 'Secret Wars (2015) #1-9';
export const TOUR: Stop[] = [
  { domain: null, title: 'Every universe was ending', text: 'Universes were colliding, two Earths at a time, and both were destroyed each time. At last only two were left, and they collided too.' },
  { domain: 'doomstadt', title: 'Doom saved what he could', text: 'Doctor Doom took the power of the Beyonders, the beings behind it all. He joined the surviving pieces of dead worlds into one planet and ruled it as God Emperor.' },
  { domain: 'manhattan', title: 'Each piece is a domain', text: 'There are 41 on the map. This one is two Manhattans fused together, one from each of the last two universes. Crossing a border usually needs a baron\u2019s permission.' },
  { domain: 'bar_sinister', title: 'Barons rule them', text: 'A baron governs each domain and answers to Doom. When barons break his law, they are judged in Doomstadt, like Mister Sinister of Bar Sinister.' },
  { domain: 'doomgard', title: 'The Thors keep order', text: 'Doom\u2019s police are Thors from many different worlds. Their floating castle stands just west of the capital.' },
  { domain: 'the_shield', title: 'A wall holds back the south', text: 'The Shield is 250 feet high and 16,000 miles long. Behind it are zombies, Ultron\u2019s machines and the Annihilation Wave.' },
  { domain: 'eye_of_agamotto', title: 'Almost nobody remembers', text: 'People believe Doom created everything. Doctor Strange knows the truth, and on this hidden island he keeps a raft of survivors from the old world.' },
  { domain: null, title: 'Then the survivors woke up', text: 'Two rafts of people who remembered broke Doom\u2019s story open. How it ends is in Secret Wars #9. Now pick a domain and explore.' },
];
