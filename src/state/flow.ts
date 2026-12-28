/** Which part of the visit we are in. Anything not listed here cannot happen, so screens never overlap. */
export type State = 'boot' | 'orbit' | 'recap' | 'dive' | 'book' | 'story' | 'fall' | 'roam' | 'paused' | 'leave' | 'error';
export type Event = 'loaded' | 'enter' | 'inCloud' | 'skipBook' | 'bookOpen' | 'recap' | 'stepIn' | 'story' | 'landed' | 'pause' | 'resume' | 'leave' | 'home' | 'fail' | 'retry';

const NEXT: Record<State, Partial<Record<Event, State>>> = {
  boot: { loaded: 'orbit', fail: 'error' },
  orbit: { enter: 'dive', recap: 'recap', fail: 'error' },
  recap: { home: 'orbit', fail: 'error' },
  dive: { inCloud: 'book', skipBook: 'fall', fail: 'error' },
  book: { bookOpen: 'story', skipBook: 'story', fail: 'error' },
  story: { stepIn: 'roam', leave: 'leave', fail: 'error' },
  fall: { landed: 'roam', fail: 'error' },
  roam: { pause: 'paused', leave: 'leave', story: 'story', fail: 'error' },
  paused: { resume: 'roam', leave: 'leave', story: 'story', fail: 'error' },
  leave: { home: 'orbit', fail: 'error' },
  error: { retry: 'boot' },
};

export class Flow {
  state: State = 'boot';
  private readonly listeners: ((now: State, before: State) => void)[] = [];
  on(f: (now: State, before: State) => void): void { this.listeners.push(f); }
  can(e: Event): boolean { return NEXT[this.state][e] !== undefined; }
  /** Returns false and changes nothing when the step isn't allowed from here. */
  send(e: Event): boolean {
    const n = NEXT[this.state][e];
    if (!n) return false;
    const before = this.state;
    this.state = n;
    for (const f of this.listeners) f(n, before);
    return true;
  }
}
