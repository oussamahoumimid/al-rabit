// Tiny synthesized sound effects (Web Audio API): no audio files to download.
// Sound is OFF by default (players often sit next to each other); the choice
// is remembered on the device. Vibration works on Android only.

const KEY = "al-rabit-sound";
let ctx = null;

export const sound = $state({ enabled: localStorage.getItem(KEY) === "on" });

function audio() {
  if (!ctx) ctx = new (window.AudioContext || window.webkitAudioContext)();
  if (ctx.state === "suspended") ctx.resume();
  return ctx;
}

export function toggleSound() {
  sound.enabled = !sound.enabled;
  localStorage.setItem(KEY, sound.enabled ? "on" : "off");
  if (sound.enabled) play("send"); // also unlocks audio on iPhone (needs a tap)
}

export function vibrate(pattern) {
  try {
    navigator.vibrate?.(pattern);
  } catch {
    /* not supported */
  }
}

// One short tone. `at` is seconds from now.
function tone(freq, { at = 0, dur = 0.12, type = "sine", vol = 0.2, slide = 0 } = {}) {
  const a = audio();
  const t = a.currentTime + at;
  const osc = a.createOscillator();
  const gain = a.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, t);
  if (slide) osc.frequency.exponentialRampToValueAtTime(freq * slide, t + dur);
  gain.gain.setValueAtTime(0.0001, t);
  gain.gain.exponentialRampToValueAtTime(vol, t + 0.01);
  gain.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  osc.connect(gain).connect(a.destination);
  osc.start(t);
  osc.stop(t + dur + 0.02);
}

// A burst of noise, used for the drum roll.
function noise({ at = 0, dur = 0.05, vol = 0.15 } = {}) {
  const a = audio();
  const t = a.currentTime + at;
  const buffer = a.createBuffer(1, Math.ceil(a.sampleRate * dur), a.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < data.length; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / data.length);
  const src = a.createBufferSource();
  const gain = a.createGain();
  gain.gain.value = vol;
  src.buffer = buffer;
  src.connect(gain).connect(a.destination);
  src.start(t);
}

const SOUNDS = {
  join: () => {
    tone(660, { dur: 0.1 });
    tone(880, { at: 0.09, dur: 0.14 });
  },
  send: () => tone(520, { dur: 0.15, type: "triangle", slide: 1.6 }),
  tick: () => tone(1200, { dur: 0.04, type: "square", vol: 0.06 }),
  phase: () => {
    tone(392, { dur: 0.12, type: "triangle" });
    tone(523, { at: 0.1, dur: 0.18, type: "triangle" });
  },
  drumroll: () => {
    for (let i = 0; i < 22; i++) noise({ at: i * 0.055, dur: 0.05, vol: 0.05 + i * 0.006 });
    noise({ at: 1.25, dur: 0.4, vol: 0.25 }); // cymbal
  },
  truth: () => [784, 988, 1175].forEach((f, i) => tone(f, { at: i * 0.08, dur: 0.35, vol: 0.15 })),
  win: () => [523, 659, 784, 1047, 784, 1047].forEach((f, i) => tone(f, { at: i * 0.13, dur: 0.3, type: "triangle", vol: 0.18 })),
};

export function play(name) {
  if (!sound.enabled) return;
  try {
    SOUNDS[name]?.();
  } catch {
    /* audio not available */
  }
}
