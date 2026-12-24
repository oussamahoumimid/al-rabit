# Score (one plucked string, D minor / Nahawand), pen on paper, foley -> out/mix.wav. Reads events.json.
import sys, os, json, numpy as np, soundfile as sf
LIB = os.environ['LIB']; sys.path.insert(0, LIB); HERE = os.path.dirname(os.path.abspath(__file__))
from core.audio import pluck as P, sampler as S
from core.audio.sfx import SR, add, bp, lp, hp, thump, step, clack, ding, norm
E = json.load(open(f'{HERE}/events.json')); ev = E['ev']; DUR = E['dur']; N = int(DUR * SR)
A = {e['name']: e['t'] for e in ev if e['type'] == 'anchor'}; F = {e['g']: e['t'] for e in ev if e['type'] == 'flat'}
rng = np.random.default_rng(7); mus = np.zeros((N, 2), np.float32); fol = np.zeros((N, 2), np.float32)

cache = {}
def oud(p, d, v, **k):                      # a double course: two strings a few cents apart
    key = (p, round(d, 2), v, str(k))
    if key not in cache:
        m = S.midi(p); a = P.pluck('nylon_guitar', m, d, v, pos=.09, **k); b = P.pluck('nylon_guitar', m + .07, d, v * .8, pos=.12, **k)
        x = np.zeros(max(len(a), len(b) + 260), np.float32); x[:len(a)] += a; x[260:260 + len(b)] += .6 * b; cache[key] = x
    return cache[key]
def note(t, p, d=2.0, v=.6, g=1, pan=-.08, **k): add(mus, oud(p, d, v, **k), t, g, pan)
THEME = [('D4',1),('F4',1),('A4',2),('Bb4',1),('A4',1),('G4',2),('F4',1),('G4',1),('A4',1),('E4',1),('D4',3)]
def line(t, unit, seq, v=.6, ring=1.6):
    for p, n in seq: note(t, p, n * unit * ring + .5, v * (1 + .1 * rng.uniform(-1, 1))); t += n * unit
    return t
# cats: the tune, light and quick
line(.15, .315, THEME, .62)
for t, p in [(.15,'D3'),(1.41,'A3'),(2.7,'G3'),(3.95,'A3'),(4.6,'D3')]: note(t, p, 1.6, .4, .8)
# vanished: one snapped low string, then nothing
note(5.6, 'D2', 1.4, .95, 1.0); note(5.6, 'D3', .5, .9, .8)
# searching
line(8.3, .62, [('D4',2),('E4',1),('F4',2)], .45); note(8.3, 'D3', 2.5, .4)
for i, k in enumerate(['po1', 'po2', 'po3']):
    for j, p in enumerate([['D3','A3','D4'],['C3','G3','E4'],['Bb2','F3','D4']][i]): note(A[k] + j * .31, p, 2.4, .45)
line(17.0, .6, [('F4',1),('E4',2)], .42)
line(19.0, .95, [('A4',1),('G4',1),('F4',1),('E4',2)], .36, 2)
for k, p in (('po1','A3'),('po2','F3'),('po3','D3')): note(F[k], p, .5, .7)
note(F['sign'], 'D3', .4, .5); note(29.2, 'D3', 4, .3)
# the man; his evenings
for t, p, v in [(33.6,'D3',.45),(35.2,'A3',.45),(36.3,'D4',.5),(37.2,'F4',.5)]: note(t, p, 3, v)
t, st, bars = 38.7, .47, [['D3','A3','D4','F4'],['D3','A3','E4','F4'],['C3','G3','E4','G4'],['C3','G3','D4','E4'],['Bb2','F3','D4','F4'],['A2','E3','C#4','E4'],['D3','A3','F4','A4']]
for b in bars:
    for i, p in enumerate(b): note(t, p, 1.4, .5 if i == 0 else .4, 1, -.08); t += st; st *= .985
note(49.7, 'D3', 3, .4); note(51.2, 'F4', 2, .4); note(52.2, 'E4', 2, .38)
line(53.5, .55, [('A4',1),('Bb4',1),('A4',2)], .42)          # the question, unanswered
# over the wall: the tune at half speed
line(60.5, .36, [('D3',1),('E3',1),('F3',1),('G3',1),('A3',2)], .42, 2.2)
line(62.7, .6, THEME[:6], .5, 2.2); note(62.7, 'D3', 3, .36); note(65.1, 'G3', 3, .34)
# waiting; the last phrase never lands on its D
note(71.2, 'D3', 4, .36); note(72.9, 'A3', 3, .36); line(74.9, .8, [('F4',1),('E4',2)], .42, 2); note(77.6, 'D3', 3, .33)
line(79.0, .92, [('F4',1),('G4',1),('A4',2),('E4',1)], .42, 2.4); note(79.0, 'Bb2', 3.5, .34); note(81.7, 'A2', 3.5, .32)
mus = np.asarray(S.room(mus, size=.42, mix=.17), np.float32)[:N]
tt = np.arange(N) / SR
def gate(a, b, fi=.35, fo=.02):
    global mus
    g = 1 - np.clip((tt - a) / fi, 0, 1) * np.clip((b - tt) / fo, 0, 1); mus *= g[:, None].astype(np.float32)
gate(6.1, 8.25); gate(56.4, 60.4, .9); gate(67.4, 71.1, .7); gate(84.6, DUR + 1, 1.2)

# the pen: noise shaped by its speed, paper-fibre ticks, panned with the nib
tr = np.array(next(e for e in ev if e['type'] == 'pen')['tr'], float); x = np.arange(len(tr)) / 50
sm = np.convolve(tr[:, 0], np.ones(4) / 4, 'same'); v = np.interp(tt, x, sm); pan = np.interp(tt, x, tr[:, 1])
w = rng.standard_normal(N); br = np.clip(v / 1500, 0, 1)
pen = (bp(w, 700, 2400) * (1 - br) * 1.1 + bp(w, 2200, 7200) * (.25 + br)) * np.sqrt(np.clip(v, 0, 1800) / 700)
pen *= .75 + .5 * np.interp(tt, np.arange(0, DUR, .04), rng.random(len(np.arange(0, DUR, .04))))
ticks = (rng.random(N) < np.clip(v, 0, 1800) * 1.1e-7 * 4) * rng.uniform(.3, 1, N); pen += bp(np.convolve(ticks, np.exp(-np.arange(200) / 30), 'same'), 1500, 9000) * 2.2
pen = pen * .021; fol[:, 0] += pen * np.sqrt(.5 * (1 - pan * .7)); fol[:, 1] += pen * np.sqrt(.5 * (1 + pan * .7))

# foley
bell = lambda p, g: (np.sin(2*np.pi*p*(tb := np.arange(int(1.4*SR))/SR)) * np.exp(-tb*4) + .5*np.sin(2*np.pi*p*2.76*tb) * np.exp(-tb*7) + .25*np.sin(2*np.pi*p*5.4*tb) * np.exp(-tb*14)) * g * np.minimum(1, tb * 900)
def jingle(t, g, pan=0):
    for d, k in ((0, 1), (.085, .55), (.15, .3)): add(fol, bell(3150 * (1 + d * .1), g * k), t + d, 1, pan)
for k, p in (('c1',.1),('c2',0),('c4',-.2)): jingle(A[k] + .1 if A[k] > 0 else .5, .035, p)
def snap(t, g):                                # the thread pulled straight
    d = .5; q = np.arange(int(d*SR))/SR; f = 180 + 520 * np.clip(q / .25, 0, 1); s = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-((q-.2)/.1)**2) * .3
    n = bp(rng.standard_normal(len(q)), 900, 5000) * np.exp(-((q-.22)/.1)**2) * .25; add(fol, (s + n) * g, t, 1, 0); add(fol, norm(clack(1.3)) * g * .5, t + .33, 1, 0)
for k in ('c5','c3','c1'): snap(F[k], .30)
for k in ('po1','po2','po3','sign'): snap(F[k], .16)
snap(F['her'] + .35, .07)
for k in ('po1','po2','po3'): add(fol, norm(clack(1.8)) * .06, A[k], 1, 0)
door = next(e for e in ev if e['type'] == 'door')['t'] + .3; add(fol, norm(thump(1, 95)) * .42, door, 1, 0); add(fol, norm(clack(.7)) * .16, door + .02, 1, 0)
t, i = 38.8, 0
while t < 49.2: add(fol, lp(norm(step()), 1800) * .10, t, 1, .15 if i % 2 else -.05); t += .94 * .985 ** (i * 2); i += 1
add(fol, norm(ding()) * .03, A['bowl'] + .2, 1, .1)
jingle(66.6, .05, -.4)                          # she is there
jingle(86.3, .085, -.55)                        # and, after the silence, perhaps
air = lp(rng.standard_normal(N), 420) * .006 * np.clip((tt - 38.5) / 2, 0, 1) * np.clip((56.6 - tt) / 1.2, 0, 1); fol += np.stack([air, np.roll(air, 900)], 1)

rms = lambda a: np.sqrt((a[np.abs(a).max(1) > .003] ** 2).mean()); mus *= .11 / rms(mus)
mix = mus + fol; mix[-int(.4*SR):] *= np.linspace(1, 0, int(.4*SR))[:, None]; mix *= .8 / np.abs(mix).max()
os.makedirs(f'{HERE}/out', exist_ok=True); sf.write(f'{HERE}/out/mix.wav', mix, SR)
for a, b in ((0,5),(6.6,8),(28,33),(39,49),(57.5,60),(62,67),(68,69),(79,84),(85,86.2),(86.3,87)): q = mix[int(a*SR):int(b*SR)]; print(a, b, 'rms dB', round(20*np.log10(np.sqrt((q**2).mean())+1e-9), 1))
