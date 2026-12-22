/** A layer that lies under everything: one loop, heard twice at once from two sides and two moments, so that a mono file fills the space and never repeats audibly. */
export class Bed {
  private gain: GainNode; private tone: BiquadFilterNode; private pans: StereoPannerNode[] = []; private src: AudioBufferSourceNode[] = []; private level = 0; private hz = 0; private side = 0; private idle = 0;
  /** `boost`: master level of the loop; `width` 0 (a point) to 1 (all round). */
  constructor(private ac: BaseAudioContext, out: AudioNode, private boost = 1, private width = 0.8, private rate = 1) {
    this.gain = ac.createGain(); this.gain.gain.value = 0; this.tone = ac.createBiquadFilter(); this.tone.type = 'lowpass'; this.tone.Q.value = 0.1; this.tone.frequency.value = 18000; this.tone.connect(this.gain).connect(out);
    for (const s of [-1, 1]) { const p = ac.createStereoPanner(); p.pan.value = s * width; p.connect(this.tone); this.pans.push(p); }
  }
  get on(): boolean { return this.src.length > 0; }

  /** `level` as in scene.ts, `hz` upper limit of the sound, `side` −1 left … 1 right, `seconds` how slowly to get there. */
  set(buffer: AudioBuffer | null, level: number, o: { hz?: number; side?: number; seconds?: number; dt?: number; random?: () => number } = {}): void {
    const now = this.ac.currentTime, tc = (o.seconds ?? 1) / 3, v = level < 0.004 ? 0 : level * this.boost;
    if (v > 0 && !this.src.length && buffer) this.start(buffer, o.random ?? Math.random);
    if (!this.src.length) return;
    if (Math.abs(v - this.level) > 0.015 * Math.max(v, this.level) + 1e-4) { this.level = v; this.gain.gain.setTargetAtTime(v, now, tc); }
    if (o.hz && Math.abs(o.hz - this.hz) > 0.03 * this.hz) { this.hz = o.hz; this.tone.frequency.setTargetAtTime(Math.min(o.hz, 18000), now, tc); }
    if (o.side !== undefined && Math.abs(o.side - this.side) > 0.02) { this.side = o.side; this.pans.forEach((p, i) => p.pan.setTargetAtTime(Math.max(-1, Math.min(1, o.side! + (i ? 1 : -1) * this.width * (1 - 0.5 * Math.abs(o.side!)))), now, 0.12)); }
    this.idle = v > 0 ? 0 : this.idle + (o.dt ?? 0.1); if (this.idle > 6 + tc * 4) this.stop();
  }
  private start(b: AudioBuffer, random: () => number): void {
    const at = random() * b.duration; this.idle = 0; this.level = 0;
    this.pans.forEach((p, i) => { const s = this.ac.createBufferSource(); s.buffer = b; s.loop = true; s.playbackRate.value = this.rate * (i ? 0.982 : 1.0); s.connect(p); s.start(0, (at + (i * b.duration) / 2) % b.duration); this.src.push(s); });
  }
  stop(): void { for (const s of this.src) { try { s.stop(); } catch { /* never started */ } s.disconnect(); } this.src.length = 0; this.level = 0; this.hz = 0; }
}
