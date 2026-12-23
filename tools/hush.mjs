// Tests make no noise. Chrome is silent anyway when Playwright starts it without a window; Firefox has a setting for it; WebKit has neither, so everything that goes to the loudspeaker passes through a gain of zero there.
//   firefox.launch({ firefoxUserPrefs: { ...SILENT } })      await hush(contextOrPage)
export const SILENT = { 'media.volume_scale': '0.0' };
export const hush = (c) => c.addInitScript(() => {
  const connect = window.AudioNode?.prototype.connect; if (!connect) return; const zero = new WeakMap();
  AudioNode.prototype.connect = function (to, ...more) { if (!(to instanceof AudioDestinationNode)) return connect.call(this, to, ...more); if (to.context instanceof OfflineAudioContext) return connect.call(this, to, ...more); let g = zero.get(to); if (!g) { g = to.context.createGain(); g.gain.value = 0; connect.call(g, to); zero.set(to, g); } return connect.call(this, g, ...more); };
});
