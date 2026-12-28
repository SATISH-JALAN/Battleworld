/** Keyboard, mouse, touch and gamepad, turned into one set of wishes. */
export interface Want { x: number; y: number; run: boolean; jump: boolean; turn: number; tilt: number }
export type Press = 'use' | 'map' | 'menu' | 'leave';

export class Input {
  private readonly keys = new Set<string>();
  private turn = 0; private tilt = 0; private jump = false;
  private stick: { id: number; x: number; y: number; dx: number; dy: number } | null = null;
  private look: { id: number; x: number; y: number; moved: number } | null = null;
  private readonly off = new AbortController();
  private readonly pad = { use: false, map: false, menu: false };
  private holdLeave = 0;
  active = false;
  /** 0 to 1 while the way-out key is held. */
  leaving = 0;
  constructor(private readonly el: HTMLElement, private readonly press: (p: Press) => void, private readonly onStick: (s: { x: number; y: number; dx: number; dy: number } | null) => void) {
    const o = { signal: this.off.signal };
    addEventListener('keydown', (e) => {
      if (!this.active || (e.target as HTMLElement).closest?.('input, textarea, select')) return;
      if (e.code === 'Space' && !(e.target as HTMLElement).closest?.('button, a, summary')) { if (!e.repeat) this.jump = true; e.preventDefault(); }
      if (e.code.startsWith('Arrow')) e.preventDefault();
      this.keys.add(e.code);
      if (e.repeat) return;
      if (e.code === 'KeyE') this.press('use');
      if (e.code === 'KeyM') this.press('map');
      if (e.code === 'Escape') this.press('menu');
    }, o);
    addEventListener('keyup', (e) => this.keys.delete(e.code), o);
    addEventListener('blur', () => this.clear(), o);
    el.addEventListener('pointerdown', (e) => {
      if (!this.active) return;
      if (e.pointerType === 'mouse') { this.look = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: 0 }; el.setPointerCapture(e.pointerId); return; }
      el.setPointerCapture(e.pointerId);
      if (e.clientX < innerWidth * 0.45 && !this.stick) { this.stick = { id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, dy: 0 }; this.onStick(this.stick); } else if (!this.look) this.look = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: 0 };
    }, o);
    el.addEventListener('pointermove', (e) => {
      if (!this.active) return;
      if (document.pointerLockElement === el) { this.turn += e.movementX * 0.0023; this.tilt += e.movementY * 0.0021; return; }
      if (this.stick?.id === e.pointerId) {
        const R = 52, dx = e.clientX - this.stick.x, dy = e.clientY - this.stick.y, k = Math.min(1, R / (Math.hypot(dx, dy) || 1));
        this.stick.dx = (dx * k) / R; this.stick.dy = (dy * k) / R; this.onStick(this.stick);
      } else if (this.look?.id === e.pointerId) {
        const s = e.pointerType === 'mouse' ? 0.0045 : 0.0062, dx = e.clientX - this.look.x, dy = e.clientY - this.look.y;
        this.turn += dx * s; this.tilt += dy * s * 0.8; this.look.x = e.clientX; this.look.y = e.clientY; this.look.moved += Math.abs(dx) + Math.abs(dy);
      }
    }, o);
    const up = (e: PointerEvent): void => {
      if (this.stick?.id === e.pointerId) { this.stick = null; this.onStick(null); }
      if (this.look?.id === e.pointerId) {
        // a plain click hands the mouse to the camera; Escape gives it back
        if (this.active && e.pointerType === 'mouse' && this.look.moved < 5 && e.type === 'pointerup') void (el.requestPointerLock?.() as unknown as Promise<void> | undefined)?.catch?.(() => {});
        this.look = null;
      }
    };
    el.addEventListener('pointerup', up, o); el.addEventListener('pointercancel', up, o);
  }
  tapJump(): void { this.jump = true; }
  clear(): void { this.keys.clear(); this.stick = this.look = null; this.turn = this.tilt = 0; this.jump = false; this.onStick(null); if (document.pointerLockElement === this.el) document.exitPointerLock(); }

  read(dt: number): Want {
    const k = this.keys, w: Want = { x: 0, y: 0, run: k.has('ShiftLeft') || k.has('ShiftRight'), jump: this.jump, turn: this.turn, tilt: this.tilt };
    this.turn = this.tilt = 0; this.jump = false;
    if (k.has('KeyW') || k.has('ArrowUp')) w.y += 1;
    if (k.has('KeyS') || k.has('ArrowDown')) w.y -= 1;
    if (k.has('KeyA')) w.x -= 1;
    if (k.has('KeyD')) w.x += 1;
    if (k.has('ArrowLeft')) w.turn -= dt * 1.9;
    if (k.has('ArrowRight')) w.turn += dt * 1.9;
    if (this.stick) { w.x += this.stick.dx; w.y -= this.stick.dy; if (Math.hypot(this.stick.dx, this.stick.dy) > 0.92) w.run = true; }
    let hold = k.has('KeyL');
    const g = this.active ? navigator.getGamepads?.().find((p) => p?.connected) : null;
    if (g) {
      const d = (v: number): number => (Math.abs(v) < 0.15 ? 0 : v), b = (i: number): boolean => g.buttons[i]?.pressed ?? false;
      w.x += d(g.axes[0] ?? 0); w.y -= d(g.axes[1] ?? 0); w.turn += d(g.axes[2] ?? 0) * dt * 2.6; w.tilt += d(g.axes[3] ?? 0) * dt * 1.8;
      if (b(7) || b(10)) w.run = true;
      if (b(0)) w.jump = true;
      const edge = (n: 'use' | 'map' | 'menu', i: number): void => { if (b(i) && !this.pad[n]) this.press(n); this.pad[n] = b(i); };
      edge('use', 2); edge('map', 8); edge('menu', 9);
      hold ||= b(1);
    }
    this.holdLeave = hold && this.active ? this.holdLeave + dt : 0;
    this.leaving = Math.min(1, this.holdLeave / 1);
    if (this.leaving >= 1) { this.holdLeave = 0; this.press('leave'); }
    const L = Math.hypot(w.x, w.y);
    if (L > 1) { w.x /= L; w.y /= L; }
    return w;
  }
  dispose(): void { this.clear(); this.off.abort(); }
}
