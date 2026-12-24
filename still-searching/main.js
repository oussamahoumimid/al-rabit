import { clamp, lerp, seg, ss, eio, eo, vnoise, mulberry, track } from '/core/lib.js';
import { P, A, CH, FLAT, DOOR } from './drawing.js';
import { SUBS, DUR } from './story.js';
const Q = new URLSearchParams(location.search), W = innerWidth, H = innerHeight;
const cv = document.getElementById('c'); cv.width = W; cv.height = H; const g = cv.getContext('2d');
const PAPER = '#F4EFE4', INK = [29, 26, 23], RED = [178, 84, 48];

// ---- paper (anchored to the sheet, moves with the camera)
function tile(n, fn) { const c = document.createElement('canvas'); c.width = c.height = n; fn(c.getContext('2d'), n); return c; }
const mott = tile(700, (c, n) => { const r = mulberry(4); for (let i = 0; i < 260; i++) { const x = r()*n, y = r()*n, R = 40 + r()*150, d = r() < .5, a = .005 + r()*.011;
  for (const ox of [-n,0,n]) for (const oy of [-n,0,n]) { const G = c.createRadialGradient(x+ox,y+oy,0,x+ox,y+oy,R); const k = d ? '120,96,60' : '255,255,255'; G.addColorStop(0,`rgba(${k},${a})`); G.addColorStop(1,`rgba(${k},0)`); c.fillStyle = G; c.fillRect(x+ox-R,y+oy-R,2*R,2*R); } } });
const fib = tile(900, (c, n) => { const r = mulberry(9); c.lineCap = 'round'; for (let i = 0; i < 520; i++) { const x = r()*n, y = r()*n, a = r()*6.3, l = 14 + r()*46, b = (r()-.5)*24; c.strokeStyle = r() < .6 ? `rgba(120,98,66,${.04+r()*.07})` : `rgba(255,255,255,${.1+r()*.2})`; c.lineWidth = .6 + r()*.7;
  for (const ox of [-n,0,n]) for (const oy of [-n,0,n]) { c.beginPath(); c.moveTo(x+ox,y+oy); c.quadraticCurveTo(x+ox+Math.cos(a)*l/2-Math.sin(a)*b, y+oy+Math.sin(a)*l/2+Math.cos(a)*b, x+ox+Math.cos(a)*l, y+oy+Math.sin(a)*l); c.stroke(); } } });
let vig;
function paper(cam) {
  g.setTransform(1,0,0,1,0,0); g.globalAlpha = 1; g.fillStyle = PAPER; g.fillRect(0,0,W,H);
  const put = (im, s, a) => { const z = cam.z * s, n = im.width; if (a <= 0) return; g.globalAlpha = a; const p = g.createPattern(im, 'repeat'); p.setTransform(new DOMMatrix([z,0,0,z, W/2 - cam.x*cam.z, H/2 - cam.y*cam.z])); g.fillStyle = p; g.fillRect(0,0,W,H); };
  put(mott, 1.6, 1); put(fib, .8, clamp((cam.z - .45) / .6)); g.globalAlpha = 1;
}
function vignette() { if (!vig) { vig = g.createRadialGradient(W/2,H*.48,H*.55,W/2,H/2,W*.62); vig.addColorStop(0,'rgba(96,72,40,0)'); vig.addColorStop(1,'rgba(96,72,40,.17)'); } g.setTransform(1,0,0,1,0,0); g.fillStyle = vig; g.fillRect(0,0,W,H); }

// ---- the line at time t
const T = P.map(p => p.t);
const idx = t => { let a = 0, b = P.length; while (a < b) { const m = (a + b) >> 1; T[m] <= t ? a = m + 1 : b = m; } return a; };   // number of points drawn
function pos(i, t) {
  const p = P[i]; let x = p.x, y = p.y; if (!p.g) return [x, y];
  if (p.g === 'door') { const k = ss(seg(t, DOOR[0], DOOR[0] + DOOR[1])); const o = -p.lu / 56, v = (p.lv + 34 * o) / (150 + 12 * o) * 150; return [lerp(x, x + p.lu - 110 * o, k), lerp(y, y + p.lv - v, k)]; }
  if (p.tail) { const [tu, tv, amp, up] = p.tail, d = up ? p.lv - tv : tu - p.lu, on = up ? p.lu < 48 || p.red && p.lu > 190 : p.lv < 126 && p.f < .24;
    if (d > 0 && on) { const k = Math.min(1, d / 80); const s = Math.sin(t * 2.6 + p.x * 0 + tv) * amp * k * k; x += up ? s : s * .5; y += up ? 0 : -s * .6; } }
  const F = FLAT[p.g]; if (F && t > F[0]) {
    const dl = (1 - p.f) * .3, k = eio(seg(t, F[0] + dl * F[1], F[0] + F[1])), tx = p.tx, ty = p.ty;
    x = lerp(x, tx, k); y = lerp(y, ty, k);
    const e = t - F[0] - F[1] * .8; if (e > 0 && !p.g.startsWith('po')) y += Math.sin(p.f * Math.PI) * Math.sin(e * 46) * 13 * Math.exp(-e * 6.5);   // the thread rings
  }
  return [x, y];
}
const noiseW = P.map((p, i) => 1 + .16 * (vnoise(i * .035) - .5) + .1 * (vnoise(i * .21 + 50) - .5));
function nib(t) { const n = idx(t); if (!n) return [P[0].x, P[0].y]; if (n >= P.length) return pos(P.length - 1, t); const a = P[n-1], b = P[n], k = clamp((t - a.t) / Math.max(1e-6, b.t - a.t)); const p = pos(n-1, t), q = pos(n, t); return [lerp(p[0], q[0], k), lerp(p[1], q[1], k)]; }
const nibRaw = t => { const n = clamp(idx(t), 1, P.length - 1), a = P[n-1], b = P[n], k = clamp((t - a.t) / Math.max(1e-6, b.t - a.t)); return [lerp(a.x, b.x, k), lerp(a.y, b.y, k)]; };
const bleed = document.createElement('canvas'); bleed.width = W / 2; bleed.height = H / 2; const bg = bleed.getContext('2d');
function ink(t, cam, all) {
  const n = all ? P.length : idx(t), z = cam.z, wz = Math.max(z, 1.02), X = x => (x - cam.x) * z + W/2, Y = y => (y - cam.y) * z + H/2;
  const L = cam.x - W/2/z - 260, R = cam.x + W/2/z + 260, segs = [];
  let prev = null;
  for (let i = 0; i <= n && i <= P.length; i++) {
    let p, ii = i; if (i === n) { if (all) break; const q = nib(t); p = q; ii = n - 1; if (ii < 0) break; } else { if (P[i].x < L || P[i].x > R) { prev = null; continue; } p = pos(i, t); }
    const s = P[ii], w = 4.1 * wz * (.74 + .62 * Math.exp(-s.v / 420)) * noiseW[ii], c = [X(p[0]), Y(p[1]), w, s.red ? Math.round(10 * (1 - ss(seg(t, FLAT.her[0] + .3, FLAT.her[0] + 1.3)))) : 0];
    if (prev) segs.push(prev[0], prev[1], c[0], c[1], (prev[2] + c[2]) / 2, Math.min(prev[3], c[3])); prev = c;
  }
  const paint = (c, k, add) => { c.lineCap = 'round'; let lw = -1, red = -1, open = false;
    for (let i = 0; i < segs.length; i += 6) { const w = Math.round((segs[i+4] * k + add) * 5) / 5;
      if (w !== lw || segs[i+5] !== red || !open || segs[i] !== segs[i-4] || segs[i+1] !== segs[i-3]) { if (open) c.stroke(); c.beginPath(); c.lineWidth = lw = w; red = segs[i+5]; c.strokeStyle = `rgb(${INK.map((v, j) => Math.round(lerp(v, RED[j], red / 10)))})`; c.moveTo(segs[i]*k, segs[i+1]*k); open = true; }
      c.lineTo(segs[i+2]*k, segs[i+3]*k); }
    if (open) c.stroke(); };
  bg.setTransform(1,0,0,1,0,0); bg.clearRect(0,0,W/2,H/2); bg.lineJoin = g.lineJoin = 'round'; paint(bg, .5, .7);
  g.setTransform(1,0,0,1,0,0); g.globalAlpha = .22; g.filter = `blur(${1.6}px)`; g.drawImage(bleed, 0, 0, W, H); g.filter = 'none'; g.globalAlpha = .95; paint(g, 1, 0); g.globalAlpha = 1;
}
// ink pools where the pen rests
const STOPS = [[55.6, 60.4], [84.6, 99]];
function pool(t, cam) { for (const [a, b] of STOPS) { if (t < a) continue; const p = nibRaw(a + .001), k = eo(seg(t, a, a + 2.6)), z = cam.z, x = (p[0]-cam.x)*z+W/2, y = (p[1]-cam.y)*z+H/2, r = (2.6 + 5.2*k) * z; if (x < -50 || x > W+50) continue;
  g.fillStyle = `rgba(${INK},.95)`; g.beginPath(); g.moveTo(x, y - r*.9); g.bezierCurveTo(x+r*.95, y+r*.1, x+r*.85, y+r*1.5, x, y+r*1.5); g.bezierCurveTo(x-r*.85, y+r*1.5, x-r*.95, y+r*.1, x, y-r*.9); g.fill(); } }
function pen(t, cam) {      // only its shadow
  const n = nib(t), z = cam.z, lift = seg(t, 85.4, 86.6); if (t > 86.6) return; const x = (n[0]-cam.x)*z+W/2, y = (n[1]-cam.y)*z+H/2, s = z * (1 + .15 * lift), o = lift * 90;
  g.save(); g.translate(x + o, y + o * .7); g.rotate(.62); g.filter = `blur(${7 + 14*lift}px)`; g.globalAlpha = .17 * (1 - lift); g.fillStyle = '#3a2c1c'; g.beginPath(); g.moveTo(0,0); g.lineTo(70*s,-11*s); g.lineTo(560*s,-20*s); g.lineTo(560*s,24*s); g.lineTo(70*s,12*s); g.closePath(); g.fill(); g.restore();
}

// ---- camera: [t, x, y, zoom, follow]
const mid = (a, b) => (A[a] + A[b]) / 2, wallMid = (A.wall0 + A.wall1) / 2;
const cams = track([
  [0, [A.c1 + 40, -150, 2.1, .3]], [1.1, [A.c1 - 60, -140, 1.9, .5]], [3.2, [A.c3, -120, 1.25, .5]], [5.2, [mid('c1','c5'), -90, .98, 0]], [8.0, [mid('c1','c5') - 60, -84, 1.0, 0]],
  [9.6, [A.p1 - 60, -165, 1.45, .3]], [11.6, [A.p2 - 40, -170, 1.4, .3]], [13.4, [A.wall0 - 260, -180, 1.25, .25]], [17.8, [wallMid - 60, -170, 1.12, .0]], [22.6, [wallMid - 30, -190, 1.22, 0]], [24.0, [wallMid - 180, -185, 1.15, 0]],
  [25.8, [A.house + 180, -170, 1.12, .1]], [27.9, [A.house + 40, -165, 1.2, 0]], [29.4, [A.empty, -90, 1.15, .85]], [32.6, [A.man + 60, -120, 1.25, .8]],
  [34.6, [A.man, -176, 1.6, .1]], [38.4, [A.man, -172, 1.7, 0]], [40.4, [A.roofs, -256, 1.12, .2]], [42.0, [A.roofs - 120, -262, 1.1, .2]], [43.4, [A.lamp, -200, 1.2, .3]], [45.4, [A.crouch, -140, 1.6, .15]], [47.0, [A.crouch - 60, -140, 1.6, .15]], [49.2, [A.lamp2, -185, 1.25, .4]],
  [51.6, [mid('asker','man2') + 40, -175, 1.5, .1]], [55.6, [mid('asker','man2'), -178, 1.5, 0]], [60.2, [A.man2 + 70, -170, 1.7, 0]],
  [62.2, [A.wallA + 60, -255, 1.3, .25]], [64.6, [A.wallB, -215, 1.28, .1]], [66.6, [(A.man2 + A.her) / 2 - 100, -170, 1.68, 0]], [70.4, [(A.man2 + A.her) / 2 - 104, -167, 1.72, 0]],
  [72.6, [A.sit + 420, -130, 1.3, .7]], [75.4, [A.sit - 30, -150, 1.6, .15]], [78.2, [A.sit - 60, -145, 1.6, 0]], [84.2, [mid('sit','ears'), -100, 1.18, 0]], [88.5, [mid('sit','ears'), -98, 1.14, 0]],
]);
function camera(t) {
  let [x, y, z, f] = cams(t), sx = 0, sw = 0; for (let d = -.55; d <= .4001; d += .05) { const w = 1 - Math.abs(d + .08) / .7; sx += nibRaw(clamp(t + d, 0, DUR))[0] * w; sw += w; }
  x = lerp(x, sx / sw, clamp(f)); return { x, y, z };
}

// ---- writing
const TX = SUBS.map(([id, a, b, text]) => { const pad = 60, c = document.createElement('canvas'); return { id, a, b, text, c, pad }; });
function bake() { for (const s of TX) { const f = '400 72px Ruqaa, RuqaaL'; let c = s.c.getContext('2d'); c.font = f; s.w = Math.ceil(c.measureText(s.text).width); s.c.width = s.w + 2*s.pad; s.c.height = 190; c = s.c.getContext('2d'); c.font = f; c.direction = 'rtl'; c.textAlign = 'center'; c.textBaseline = 'alphabetic';
  const x = s.c.width/2, y = 112; c.lineJoin = 'round'; c.strokeStyle = PAPER; c.filter = 'blur(6px)'; c.lineWidth = 24; c.strokeText(s.text, x, y); c.strokeText(s.text, x, y); c.filter = 'none'; c.fillStyle = `rgba(${INK},.9)`; c.fillText(s.text, x, y); } }
const tmp = document.createElement('canvas'); tmp.width = W; tmp.height = 190; const tg = tmp.getContext('2d');
function subs(t) { for (const s of TX) { if (t < s.a || t > s.b) continue; const d = .3 + .036 * s.text.length, k = seg(t, s.a, s.a + d), al = 1 - ss(seg(t, s.b - .45, s.b)), w = s.c.width;
  tg.globalCompositeOperation = 'source-over'; tg.clearRect(0,0,W,190); const x0 = (W - w) / 2; tg.drawImage(s.c, x0, 0);
  if (k < 1) { const e = x0 + w - k * (w + 90), G = tg.createLinearGradient(e, 0, e + 90, 0); G.addColorStop(0, 'rgba(0,0,0,0)'); G.addColorStop(1, '#000'); tg.globalCompositeOperation = 'destination-in'; tg.fillStyle = G; tg.fillRect(0,0,W,190); }
  g.globalAlpha = al; g.drawImage(tmp, 0, H - 212); g.globalAlpha = 1; } }

window.DUR = DUR;
window.TEXTS = t => TX.filter(s => t >= s.a + .3 && t <= s.b - .4).map(s => ({ id: 's' + s.id, text: s.text, x0: (W - s.w)/2, y0: H - 170, x1: (W + s.w)/2, y1: H - 70 }));
window.render = t => {
  if (Q.has('view')) { const [x, y, z] = Q.get('view').split(',').map(Number), a = Q.get('at'); const cam = { x: a ? A[a] + x : x, y, z }; paper(cam); ink(200 * 0 + (+Q.get('t') || 0), cam, true); return; }
  const cam = camera(t); paper(cam); pen(t, cam); ink(t, cam); pool(t, cam); vignette(); subs(t);
};
// for the mixer: pen track (speed, screen pan) and events
const tr = []; for (let t = 0; t < DUR; t += 1/50) { const a = nibRaw(t), b = nibRaw(t + .02); tr.push([+(Math.hypot(b[0]-a[0], b[1]-a[1]) / .02).toFixed(0), +clamp((a[0] - camera(t).x) * cams(t)[2] / (W/2), -1, 1).toFixed(2)]); }
window.EV = [{ t: 0, type: 'pen', tr }, ...Object.entries(FLAT).map(([k, v]) => ({ t: v[0], d: v[1], type: 'flat', g: k })), { t: DOOR[0], type: 'door' },
  ...CH.map(c => ({ t: c.t0, t1: c.t1, type: 'chapter', name: c.name })),
  ...Object.keys(A).map(k => { let b = P[0]; for (const p of P) if (Math.abs(p.x - A[k]) < Math.abs(b.x - A[k])) b = p; return { t: b.t, type: 'anchor', name: k, x: A[k] }; })].sort((a, b) => a.t - b.t);
document.fonts.load('62px Ruqaa', 'ا').then(() => document.fonts.load('62px RuqaaL', '.')).then(() => { bake(); window.READY = true; });
