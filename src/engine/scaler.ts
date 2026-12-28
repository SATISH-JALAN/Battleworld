/** Lowers or raises drawing resolution to hold a steady frame rate. Pure logic, so it can be tested. */
export class Scaler {
  scale = 1;
  private sum = 0;
  private n = 0;
  private calm = 0;
  constructor(private readonly targetFps: number, private readonly min = 0.5) {}
  /** Returns true when the scale changed. */
  frame(dt: number): boolean {
    if (dt > 0.25) return false; // a pause or a tab switch, not slow drawing
    this.sum += dt; this.n++;
    if (this.n < 24) return false;
    const fps = this.n / this.sum;
    this.sum = 0; this.n = 0;
    const before = this.scale;
    if (fps < this.targetFps * 0.88) {
      this.scale = Math.max(this.min, this.scale * Math.max(0.8, Math.sqrt(fps / this.targetFps)));
      this.calm = 0;
    } else if (fps > this.targetFps * 0.97 && ++this.calm >= 6) {
      this.scale = Math.min(1, this.scale * 1.06);
      this.calm = 0;
    }
    return Math.abs(before - this.scale) > 0.004;
  }
}
