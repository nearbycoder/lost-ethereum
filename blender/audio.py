"""Every sound in Lost Ethereum, synthesised: effects, loops, ambience and three music tracks.
Real recordings can replace any of them later: drop a file of the same name into game/Assets/Resources/Audio.
Run:  uv run --with numpy --with scipy python blender/audio.py [--force]"""
import glob, os, sys, math, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'game', 'Assets', 'Resources', 'Audio')
os.makedirs(OUT, exist_ok=True)
FORCE = '--force' in sys.argv
rg = np.random.default_rng(7)


def T(d): return np.arange(int(d * SR)) / SR
def noise(d): return rg.uniform(-1, 1, int(d * SR))
def env(n, a=.005, d=.2, p=2.0):
    t = np.arange(n) / SR
    return np.clip(t / a, 0, 1) * np.exp(-np.maximum(t - a, 0) / d * p)
def E(d, a, k): return env(int(d * SR), a, k)
def filt(x, lo=None, hi=None, o=2):
    if lo and hi: s = butter(o, [lo, hi], 'band', fs=SR, output='sos')
    elif lo: s = butter(o, lo, 'high', fs=SR, output='sos')
    else: s = butter(o, hi, 'low', fs=SR, output='sos')
    return sosfilt(s, x)
def sweep(f0, f1, d, shape=1.0):
    t = T(d); f = f0 + (f1 - f0) * (t / d) ** shape
    return np.cumsum(f) / SR * 2 * np.pi
def tri(ph): return 2 / np.pi * np.arcsin(np.sin(ph))
def saw(ph): return 2 * ((ph / (2 * np.pi)) % 1) - 1
def sq(ph): return np.sign(np.sin(ph))
def mix(*p):
    n = max(int(o * SR) + len(x) for o, x in p); y = np.zeros(n)
    for o, x in p: y[int(o * SR):int(o * SR) + len(x)] += x
    return y
def hit(f, d, dec, f1=None, a=.003, kind=np.sin):
    ph = sweep(f, f1 or f, d, .5); return kind(ph) * env(len(ph), a, dec)
def bell(f, d=.9, g=1.0):
    return g * sum(hit(f * m, d, d * k * .5) * a for m, a, k in ((1, 1, 1), (2.01, .45, .6), (3.02, .22, .4), (5.4, .1, .2)))
def metal(f, d=.5, g=1.0):
    """An inharmonic clang: tin cans, steel, anvils."""
    return g * sum(hit(f * m, d, d * k) * a for m, a, k in ((1, 1, .5), (1.47, .7, .35), (2.09, .5, .25), (2.56, .4, .2), (3.9, .25, .1), (5.3, .15, .06)))
def wood(f, d=.3, g=1.0): return g * (hit(f, d, .07) + .5 * hit(f * 2.7, d, .03) + .25 * filt(noise(d), 1000, 5000) * env(int(d * SR), .001, .012))
def thud(f=70, d=.3): return hit(f, d, .08, f * .6) + .5 * filt(noise(d), 60, 600) * E(d, .002, .05)
def reverb(x, sec=1.2, wet=.25, hi=4500):
    ir = filt(noise(sec), None, hi) * np.exp(-T(sec) * 5 / sec); ir /= np.sqrt((ir ** 2).sum())
    return mix((0, x), (0, fftconvolve(x, ir) * wet))
def seamless(x, fade=.25):
    """Fold the tail over the start so the clip loops without a click."""
    n = int(fade * SR); x = np.atleast_2d(x).astype(float).copy()
    t = np.linspace(0, 1, n)
    x[:, :n] = x[:, :n] * np.sin(t * np.pi / 2) + x[:, -n:] * np.cos(t * np.pi / 2)
    return x[:, :-n]
def save(name, x, peak=.85, fade=.01):
    if not FORCE and (glob.glob(f'{OUT}/{name}.wav') + glob.glob(f'{OUT}/{name}_[0-9].wav')): return
    x = np.atleast_2d(x); x = x / (np.abs(x).max() + 1e-9) * peak
    if fade: n = int(fade * SR); x[:, -n:] *= np.linspace(1, 0, n)
    d = (np.clip(x, -1, 1) * 32767).astype('<i2').T
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w: w.setnchannels(d.shape[1]); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
def N(n): return 440 * 2 ** ((n - 69) / 12)
def arp(notes, gap=.08, f=bell, d=.9): return mix(*[(i * gap, f(N(n), d)) for i, n in enumerate(notes)])
def shaped(x, curve): return x * np.interp(np.linspace(0, 1, len(x)), np.linspace(0, 1, len(curve)), curve)


def sfx():
    # ---- what things sound like when they land: three takes each so repeats don't grate
    for k in range(3):
        f = 520 * (1 + k * .13)
        save(f'hit_metal_{k}', mix((0, metal(f, .45)), (0, .6 * thud(110 + k * 20, .15))), .7)
        save(f'hit_plastic_{k}', mix((0, hit(380 + k * 60, .12, .03, 300)), (0, .7 * filt(noise(.1), 800, 4000) * E(.1, .001, .02))), .55)
        save(f'hit_paper_{k}', mix((0, filt(noise(.18), 300 + k * 100, 3000) * E(.18, .002, .04)), (0, .3 * thud(90, .12))), .45)
        save(f'hit_wood_{k}', mix((0, wood(240 + k * 40, .3)), (0, .5 * thud(80, .2))), .6)
        save(f'hit_rubber_{k}', mix((0, hit(120 + k * 15, .2, .06, 70)), (0, .2 * filt(noise(.1), 200, 1200) * E(.1, .002, .02))), .6)
        save(f'hit_glass_{k}', mix((0, bell(1800 + k * 300, .35, .6)), (0, .6 * filt(noise(.25), 3000, 10000) * E(.25, .001, .05))), .5)
        save(f'hit_cloth_{k}', filt(noise(.15), 150, 1200) * E(.15, .01, .05), .4)
        save(f'step_junk_{k}', mix((0, filt(noise(.18), 300, 4000) * E(.18, .004, .04)), (.02, .4 * metal(700 + k * 140, .12, .6)), (0, .5 * thud(70, .12))), .42)
        save(f'step_deck_{k}', filt(noise(.12), 200, 2500 + k * 300) * E(.12, .004, .03) + .5 * hit(90, .12, .03, 60), .38)
    save('jump', filt(noise(.18), 300, 1800) * E(.18, .04, .06) + .3 * hit(200, .18, .07, 340), .35)
    save('land', mix((0, filt(noise(.3), 80, 1200) * E(.3, .003, .06)), (0, .8 * thud(80, .3)), (.01, .3 * metal(600, .2))), .6)
    # ---- interface
    save('click', mix((0, hit(1400, .05, .012)), (0, .4 * hit(700, .06, .02))), .35)
    save('hover', hit(2100, .04, .01), .18)
    save('tick', hit(1800, .04, .01), .25)
    save('tab', mix((0, hit(900, .06, .02)), (.04, hit(1350, .06, .02))), .3)
    save('open', mix((0, hit(500, .15, .05, 900, kind=tri)), (.05, .3 * filt(noise(.12), 1500, 6000) * E(.12, .005, .03))), .4)
    save('close', mix((0, hit(900, .15, .05, 500, kind=tri)), (.05, .3 * filt(noise(.12), 1500, 6000) * E(.12, .005, .03))), .35)
    save('buy', reverb(mix((0, metal(1600, .3, .4)), (0, hit(880, .25, .1, kind=tri)), (.07, bell(1318, .5)), (.14, bell(1976, .6))), .6, .2), .6)
    save('deny', mix((0, hit(190, .12, .07, 170, kind=sq) * .4), (.11, hit(140, .2, .09, 120, kind=sq) * .4)), .4)
    save('tip', reverb(arp((76, 83), .08, d=.6), .6, .2), .35)
    save('word', reverb(mix((0, arp((64, 71, 76, 83, 88), .07, d=1.4)), (0, .5 * hit(110, 1.5, .8, 55, kind=tri))), 1.8, .4), .7)
    save('achievement', reverb(arp((72, 76, 79, 84, 88), .06, d=.9), 1.2, .3), .55)
    # ---- hands and tools
    save('grab', mix((0, filt(noise(.12), 400, 3000) * E(.12, .004, .03)), (0, .4 * thud(130, .1))), .4)
    save('strain', filt(saw(sweep(130, 110, .5) + 3 * np.sin(T(.5) * 40)), 200, 1200) * E(.5, .05, .25), .35)
    save('throw', filt(noise(.3), 400, 2600) * np.sin(np.linspace(0, np.pi, int(.3 * SR))) ** 2, .45)
    save('stash', mix((0, filt(noise(.2), 600, 3000) * E(.2, .01, .05)), (.08, hit(300, .2, .05, 200)), (.1, .3 * wood(500, .1))), .45)
    save('unpack', mix(*[(i * .05, filt(noise(.12), 500, 3500) * E(.12, .003, .03)) for i in range(5)], (0, .5 * wood(300, .2))), .5)
    save('equip', mix((0, metal(900, .2, .4)), (.04, .3 * filt(noise(.12), 800, 5000) * E(.12, .01, .04))), .4)
    save('gulp', mix((0, hit(260, .14, .04, 900, .005)), (.04, .4 * filt(noise(.08), 1000, 5000) * E(.08, .002, .02))), .45)
    save('pop', mix((0, hit(200, .15, .05, 520)), (0, .35 * filt(noise(.12), 500, 4000) * E(.12, .002, .04))), .5)
    save('clank', mix((0, metal(380, .4)), (0, .5 * thud(120, .15))), .55)
    save('fling', mix((0, filt(noise(.45), 300, 3000) * shaped(noise(.45) * 0 + 1, [0, 1, .3, 0])), (0, .5 * hit(80, .4, .1, 40))), .6)
    save('grapple', mix((0, filt(noise(.25), 1000, 6000) * E(.25, .002, .08)), (0, .6 * hit(1200, .3, .1, 300, kind=tri)), (.22, metal(900, .3, .7))), .55)
    save('pulse', reverb(mix((0, hit(80, 1.2, .5, 50)), (0, .5 * np.sin(sweep(300, 1800, 1.2, .5)) * E(1.2, .01, .5)), (.1, .3 * bell(1760, .8))), 1.4, .35), .65)
    save('pry', mix(*[(i * .13, filt(saw(sweep(160 + i * 9, 140, .12)), 300, 2500) * E(.12, .005, .05)) for i in range(8)]), .45)
    save('spit', mix((0, filt(noise(.35), 200, 2000) * E(.35, .005, .1)), (0, hit(150, .3, .08, 300)), (.05, metal(500, .3, .5))), .6)
    # ---- the burner
    save('burn', reverb(mix((0, filt(noise(.7), 150, 3000) * E(.7, .01, .25)), (0, .8 * hit(60, .6, .2, 40)), (.02, .25 * filt(noise(.5), 3000, 9000) * E(.5, .001, .06))), .9, .2, 3000), .7)
    save('burn_gold', reverb(mix((0, filt(noise(.7), 150, 3000) * E(.7, .01, .25)), (0, .6 * hit(60, .6, .2, 40)), (.05, arp((84, 88, 91, 96, 100), .045, d=.7))), 1.2, .3), .75)
    save('whoomp', reverb(np.tanh(2.2 * (filt(noise(1.6), 40, 900) * E(1.6, .02, .5) * 1.5 + hit(55, 1.6, .5, 30) * 1.4)), 1.6, .35, 1500), .95)
    # ---- money
    save('coins', mix(*[(i * .045 + rg.uniform(0, .02), bell(2000 + rg.uniform(-300, 600), .3, .5)) for i in range(7)]), .55)
    save('jackpot', reverb(mix((0, arp((72, 76, 79, 84, 88, 91, 96), .05, d=1)), *[(.1 + i * .04, bell(2200 + rg.uniform(-400, 800), .4, .4)) for i in range(14)]), 1.4, .3), .75)
    # ---- the reader
    save('plug', mix((0, hit(900, .05, .01)), (.04, hit(1400, .05, .01)), (.05, .4 * thud(200, .08))), .5)
    save('beep', hit(1760, .12, .1, kind=sq) * .3 + hit(1760, .12, .1) * .5, .3)
    save('meh', mix((0, hit(440, .15, .1, kind=sq) * .3), (.15, hit(330, .3, .2, kind=sq) * .3)), .35)
    # ---- crates, safes, the lift
    save('crate_open', mix((0, wood(160, .3)), (.06, wood(220, .3)), (.1, filt(noise(.4), 400, 3000) * E(.4, .01, .1)), (.2, arp((76, 81, 88), .06, d=.6))), .7)
    save('safe_open', reverb(mix((0, metal(200, .8)), (.15, filt(saw(sweep(80, 60, .8)), 100, 900) * E(.8, .05, .5)), (.5, arp((72, 79, 84, 91), .07, d=1))), 1.2, .3), .75)
    save('lift', reverb(mix((0, metal(300, .4, .6)), (.1, .5 * filt(noise(3.4), 60, 500) * np.sin(np.linspace(0, np.pi, int(3.4 * SR)))), (.1, .25 * tri(sweep(70, 110, 3.4)) * np.sin(np.linspace(0, np.pi, int(3.4 * SR)))), (3.4, metal(250, .5))), 1, .2), .65)
    # ---- the cat
    t = T(.6); v = saw(sweep(520, 760, .3, .6)) * .5
    meow = np.concatenate([saw(sweep(560, 820, .25, .5)), saw(sweep(820, 520, .35, 1.5))])
    save('meow', reverb(filt(meow, 500, 3500) * np.sin(np.linspace(0, np.pi, len(meow))) ** .7, .4, .15), .45)
    purr = filt(noise(1.6), 40, 400) * (.5 + .5 * np.sin(T(1.6) * 2 * np.pi * 26)) * np.sin(np.linspace(0, np.pi, int(1.6 * SR)))
    save('purr', purr, .5)
    save('purr_loop', seamless(filt(noise(4.25), 40, 400) * (.55 + .45 * np.sin(T(4.25) * 2 * np.pi * 26))), .45, 0)
    save('nom', mix(*[(i * .14, filt(noise(.1), 300, 2500) * E(.1, .005, .03) + .3 * hit(200, .1, .03)) for i in range(5)]), .5)
    # ---- VAL
    save('robot_boot', filt(mix(*[(i * .09, hit(f, .1, .08, kind=sq) * .5) for i, f in enumerate((330, 440, 660, 880, 1320))], (.5, reverb(arp((84, 91), .1, d=.6), .6, .2))), None, 4500), .5)
    save('robot_beep', filt(mix((0, hit(660, .09, .05, 880, kind=sq) * .5), (.1, hit(880, .16, .08, 1180, kind=sq) * .5)), None, 3800), .4)
    save('drill', filt(saw(sweep(180, 220, .8)) * (.6 + .4 * np.sin(T(.8) * 2 * np.pi * 30)), 200, 3000) * E(.8, .02, .5), .45)
    # ---- the black hole
    save('bh_fire', mix((0, np.sin(sweep(900, 60, .6, .4)) * E(.6, .002, .4)), (0, .4 * filt(noise(.6), 200, 2000) * E(.6, .002, .15))), .6)
    save('bh_open', reverb(mix((0, np.sin(sweep(40, 200, 1.2, 2)) * np.linspace(0, 1, int(1.2 * SR))), (0, .5 * filt(noise(1.2), 100, 1500) * np.linspace(0, 1, int(1.2 * SR)) ** 2)), 1.5, .4), .7)
    save('bh_close', reverb(np.tanh(2 * (hit(50, 1.4, .5, 30) + .6 * filt(noise(1.4), 40, 700) * E(1.4, .002, .4))), 1.4, .35, 1500), .85)

    # ---- loops (seamless)
    def colored(d, pts):
        n = int(d * SR); f = np.fft.rfftfreq(n, 1 / SR)
        x = np.fft.irfft(np.fft.rfft(rg.uniform(-1, 1, n)) * np.interp(f, *pts), n); return x / (x.std() + 1e-9)
    d = 2.25; t = T(d)
    save('vacuum', seamless(colored(d, ([0, 90, 300, 900, 4000, 22050], [0, .5, .9, 1, .2, .02])) * .5 + .35 * saw(2 * np.pi * 120 * t) + .3 * np.sin(2 * np.pi * 360 * t)), .55, 0)
    save('blow', seamless(colored(d, ([0, 200, 800, 3000, 8000, 22050], [0, .4, 1, .8, .2, 0])) * .6 + .2 * saw(2 * np.pi * 150 * t)), .5, 0)
    save('magnet', seamless(np.sin(2 * np.pi * 60 * t) * .6 + .3 * np.sin(2 * np.pi * 120 * t) + .25 * saw(2 * np.pi * 180 * t) * (.6 + .4 * np.sin(2 * np.pi * 4 * t)) + .1 * colored(d, ([0, 2000, 6000, 22050], [0, .3, .1, 0]))), .45, 0)
    save('torch', seamless(colored(d, ([0, 300, 1500, 5000, 12000, 22050], [0, .3, 1, .9, .4, .1])) * (.8 + .2 * np.sin(2 * np.pi * 9 * t))), .5, 0)
    save('jet', seamless(colored(d, ([0, 60, 300, 1500, 6000, 22050], [0, 1, .8, .4, .1, 0]))), .55, 0)
    save('fire', seamless(colored(4.25, ([0, 40, 200, 800, 3000, 22050], [0, .8, 1, .4, .1, 0])) + .5 * colored(4.25, ([0, 2000, 6000, 22050], [0, .2, .05, 0])) * (rg.uniform(0, 1, int(4.25 * SR)) > .9997) * 30), .55, 0)
    save('hdd', seamless(colored(d, ([0, 400, 2000, 8000, 22050], [0, .2, .3, .1, 0])) * .3 + .3 * (rg.uniform(0, 1, int(d * SR)) > .9993) * filt(noise(d), 1000, 5000) * 20), .25, 0)
    save('drone', seamless(saw(2 * np.pi * 210 * t) * .3 + saw(2 * np.pi * 213 * t) * .3 + .3 * colored(d, ([0, 300, 1500, 22050], [0, 1, .3, 0]))), .4, 0)
    save('bh_hum', seamless(np.sin(2 * np.pi * 45 * t) + .5 * np.sin(2 * np.pi * 67.5 * t) + .3 * colored(d, ([0, 100, 600, 22050], [0, 1, .2, 0]))), .6, 0)


def ambience():
    n = 24 * SR; f = np.fft.rfftfreq(n, 1 / SR); t = np.arange(n) / SR
    def bed(pts): s = np.interp(f, *pts) * np.exp(2j * np.pi * rg.random(len(f))); x = np.fft.irfft(s, n); return x / np.abs(x).max()
    # wind over the landfill, gusting, with gulls and a distant truck reversing now and then
    y = np.stack([bed(([0, 60, 250, 900, 4000, 22050], [0, 1, .6, .15, .03, 0])) * (.6 + .4 * np.sin(2 * np.pi * t / 24 * 3 + c * 1.3) ** 2) * .55 for c in (0, 1)])
    for _ in range(12):
        o, p = rg.integers(n), rg.uniform(0, 1)
        for k in range(rg.integers(2, 5)):
            d = rg.uniform(.25, .45); f0 = rg.uniform(1300, 1900)
            x = filt(saw(sweep(f0, f0 * rg.uniform(.6, .8), d, .7)), 900, 4000) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 1.5 * rg.uniform(.04, .09)
            idx = (o + int(k * .4 * SR) + np.arange(len(x))) % n; y[0][idx] += x * (1 - p); y[1][idx] += x * p
    for _ in range(2):
        o = rg.integers(n)
        for k in range(6):
            x = np.sin(2 * np.pi * 1000 * T(.35)) * E(.35, .01, .5) * .03; idx = (o + int(k * .7 * SR) + np.arange(len(x))) % n; y[0][idx] += x * .5; y[1][idx] += x * .5
    save('amb_wind', y, .5, 0)
    # deep in the pit: a low drone, creaks of settling junk, drips
    y = np.stack([bed(([0, 30, 100, 400, 22050], [0, 1, .5, .05, 0])) * .6 for _ in (0, 1)])
    for _ in range(14):
        o, p, f0 = rg.integers(n), rg.uniform(0, 1), rg.uniform(900, 2000)
        x = reverb(hit(f0, .2, .05, f0 * 1.5), 1.5, .8) * rg.uniform(.04, .12)
        idx = (o + np.arange(len(x))) % n; y[0][idx] += x * (1 - p); y[1][idx] += x * p
    for _ in range(8):
        o, p = rg.integers(n), rg.uniform(0, 1)
        x = reverb(filt(saw(sweep(rg.uniform(60, 120), rg.uniform(50, 90), 1.2)), 100, 800) * np.sin(np.linspace(0, np.pi, int(1.2 * SR))), 1.5, .6) * .05
        idx = (o + np.arange(len(x))) % n; y[0][idx] += x * (1 - p); y[1][idx] += x * p
    save('amb_deep', y, .45, 0)


# ---- music --------------------------------------------------------------------------------------------
def epiano(f, d, vel=1.0):
    """A soft electric piano: two sine partials, a bell-ish attack, slow tremolo."""
    t = T(d)
    tone = np.sin(2 * np.pi * f * t + .6 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 6)) + .25 * np.sin(2 * np.pi * f * 3 * t) * np.exp(-t * 4)
    return tone * env(len(t), .004, d * .45, 1.5) * (1 + .12 * np.sin(2 * np.pi * 4.5 * t)) * vel
def bass(f, d):
    t = T(d); return (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * f * 2 * t)) * env(len(t), .01, d * .6, 1.2)
def pad(f, d, det=(-.003, 0, .004), kind=saw, lp=1800):
    t = T(d); x = sum(kind(2 * np.pi * f * (1 + k) * t + k * 9) for k in det)
    return filt(x, None, lp) * np.clip(t / 1.2, 0, 1) * np.clip((d - t) / 1.5, 0, 1)
def kick(): return mix((0, hit(110, .35, .09, 42) * 1.3), (0, .1 * filt(noise(.02), 2000, 8000) * E(.02, .001, .005)))
def snare(): return mix((0, .7 * filt(noise(.25), 900, 7000) * E(.25, .002, .06)), (0, .4 * hit(190, .15, .04, 160)))
def hat(o=False): return filt(noise(.2 if o else .06), 6000) * E(.2 if o else .06, .001, .06 if o else .015)
def loop(parts, length, wet=.18, bus=None):
    n = int(length * SR); y = np.zeros((2, n))
    for o, x, g, p in parts:
        s = int(o * SR) % n; idx = (s + np.arange(len(x))) % n
        np.add.at(y[0], idx, x * g * math.cos((p + 1) * math.pi / 4)); np.add.at(y[1], idx, x * g * math.sin((p + 1) * math.pi / 4))
    ir = [filt(noise(2.2), None, 3500) * np.exp(-T(2.2) * 2.8) for _ in (0, 1)]
    for c in (0, 1):
        w = fftconvolve(np.concatenate([y[c], y[c]]), ir[c] / np.sqrt((ir[c] ** 2).sum()))[n:2 * n]; y[c] = y[c] + w * wet
    # vinyl hiss and a gentle tape warble, glued together
    y = y + .004 * rg.standard_normal((2, n))
    return np.tanh(y * 1.3)


def music():
    r = np.random.default_rng(3)
    # the deck: lazy lo-fi in D, 84 bpm, sunset over the landfill
    bpm = 84; b = 60 / bpm; bars = 32; P = []
    prog = [(50, (62, 65, 69, 72)), (55, (62, 65, 67, 71)), (48, (60, 64, 67, 71)), (57, (61, 64, 67, 69)),
            (50, (62, 65, 69, 72)), (46, (58, 62, 65, 69)), (55, (59, 62, 65, 67)), (57, (61, 64, 67, 69))]
    mel = [74, 76, 77, 79, 81, 84, 86]
    for k in range(bars):
        root, ch = prog[k % 8]; t0 = k * 4 * b; sec = k // 8
        P.append((t0, bass(N(root - 12), 2.6 * b), .55, 0))
        P.append((t0 + 2.5 * b, bass(N(root - 12 + (7 if k % 2 else 12)), 1.2 * b), .4, 0))
        for i, o in enumerate((0, 1.5, 2.75)):
            for j, n in enumerate(ch): P.append((t0 + (o + j * .015) * b, epiano(N(n), 1.6 * b, .8 - .1 * i), .1, -.3 + j * .2))
        if sec >= 1:
            for i in range(8): P.append((t0 + (i * .5 + (.08 if i % 2 else 0)) * b, hat(i == 7), .1 if i % 2 else .14, .4))
            P += [(t0, kick(), .55, 0), (t0 + 2.25 * b, kick(), .35, 0), (t0 + 2.5 * b, kick(), .45, 0), (t0 + 1 * b, snare(), .3, -.1), (t0 + 3 * b, snare(), .3, -.1)]
        if sec in (1, 3):
            for i in range(4):
                if r.random() < .7:
                    n = mel[r.integers(len(mel))]
                    P.append((t0 + (i + r.choice([0, .5])) * b, epiano(N(n), 1.2 * b, .7), .14, .25))
        if sec == 2 and k % 2 == 0:
            for n in ch[:3]: P.append((t0, pad(N(n), 8.4 * b, kind=tri, lp=1200), .03, .1))
    save('music_deck', loop(P, bars * 4 * b, .2), .8, 0)

    # deep in the pit: slow, dark, a pulsing synth and far-off chimes, 68 bpm in A minor
    b = 60 / 68; P = []; prog = [(45, (57, 60, 64)), (41, (57, 60, 65)), (43, (55, 59, 62)), (40, (55, 59, 64))]
    for k in range(16):
        root, ch = prog[k % 4]; t0 = k * 4 * b
        P.append((t0, pad(N(root - 12), 4.4 * b, kind=saw, lp=400), .25, 0))
        for n in ch: P.append((t0, pad(N(n), 4.6 * b, kind=tri, lp=900), .06, (n % 3 - 1) * .5))
        for i in range(8): P.append((t0 + i * .5 * b, hit(N(root), .3, .08, kind=tri) * .5, .12 if i % 2 == 0 else .06, -.2))
        for i in range(4):
            if r.random() < .35: P.append((t0 + i * b, bell(N(ch[r.integers(3)] + 24), 2.5), .05, r.uniform(-.8, .8)))
        if k >= 4: P.append((t0, kick() * .6, .3, 0)); P.append((t0 + 2 * b, kick() * .6, .25, 0))
    save('music_deep', loop(P, 64 * b, .3), .7, 0)

    # title: wide pads and a twinkling arpeggio that climbs, 100 bpm in F
    b = 60 / 100; P = []; prog = [(53, (65, 69, 72, 76)), (50, (62, 65, 69, 72)), (46, (62, 65, 70, 74)), (48, (64, 67, 72, 74))]
    for k in range(16):
        root, ch = prog[k % 4]; t0 = k * 4 * b
        P.append((t0, bass(N(root - 12), 3.8 * b), .45, 0))
        for n in ch: P.append((t0, pad(N(n), 4.6 * b, lp=2200), .045, (n % 4 - 1.5) * .4))
        for i in range(16):
            n = ch[i % 4] + 12 * (1 + (i // 4) % 2)
            P.append((t0 + i * .25 * b, epiano(N(n), .5 * b, .6), .08, .5 * math.sin(i)))
        if k >= 8:
            P += [(t0 + i * b, kick(), .35, 0) for i in (0, 2)] + [(t0 + i * .5 * b, hat(), .07, .3) for i in range(8)]
    save('music_menu', loop(P, 64 * b, .3), .75, 0)


sfx(); ambience(); music(); print('audio', len(os.listdir(OUT)))
