#!/usr/bin/env python3
"""Musique de fond (synthèse, libre de droits) + bruitages de coupe pour le short. Sortie : musique.wav, sfx.wav (44,1 kHz stéréo)."""
import numpy as np, wave, sys
import scenario as sc
SR = 44100; DUR = sc.DURATION + 0.6
rng = np.random.default_rng(7)
N = int(SR*DUR)
def env_ad(n, a, d):
    t = np.arange(n)/SR; return np.minimum(t/a, 1)*np.exp(-t/d)
def lp(x, fc):
    a = np.exp(-2*np.pi*fc/SR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s = (1-a)*x[i] + a*s; y[i] = s
    return y
def add(buf, t, snd, g=1.0):
    i = int(t*SR); j = min(len(buf), i+len(snd))
    if i < len(buf): buf[i:j] += snd[:j-i]*g
BPM = 100; beat = 60/BPM
def kick():
    n = int(0.38*SR); t = np.arange(n)/SR
    f = 120*np.exp(-t*22)+42; ph = 2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*np.exp(-t*9)
def hat(o=False):
    n = int((0.22 if o else 0.05)*SR); x = rng.standard_normal(n)
    x = x - np.concatenate([[0], x[:-1]])*0.95
    return x*np.exp(-np.arange(n)/SR*(18 if o else 90))*0.5
def pluck(f, dur=0.5):
    n = int(dur*SR); t = np.arange(n)/SR
    x = sum(np.sin(2*np.pi*f*k*t)/k**1.3 for k in (1, 2, 3, 4))
    return x*np.exp(-t*7)*0.35
def pad(f, dur):
    n = int(dur*SR); t = np.arange(n)/SR; x = np.zeros(n)
    for dt in (-0.004, 0.0, 0.004):
        x += np.sign(np.sin(2*np.pi*f*(1+dt)*t))*0.2 + np.sin(2*np.pi*f*(1+dt)*t)
    x = lp(x, 900)
    return x*np.minimum(t/0.4, 1)*np.minimum((dur-t)/0.5, 1)*0.18
def bass(f, dur):
    n = int(dur*SR); t = np.arange(n)/SR
    return (np.sin(2*np.pi*f*t)+0.3*np.sin(4*np.pi*f*t))*np.exp(-t*2.2)*0.5*np.minimum(t/0.01, 1)
NOTE = {'A':110.0, 'F':87.31, 'C':130.81, 'G':98.0}
PROG = [('A', [0, 3, 7]), ('F', [0, 4, 7]), ('C', [0, 4, 7]), ('G', [0, 4, 7])]   # La m – Fa – Do – Sol
mus = np.zeros(N)
bar = 4*beat; nbar = int(DUR/bar)+1
for b in range(nbar):
    r, ch = PROG[b % 4]; t0 = b*bar; f0 = NOTE[r]
    add(mus, t0, bass(f0, bar), 0.9)
    for iv in ch: add(mus, t0, pad(f0*4*2**(iv/12), bar+0.2), 1.0)
    for k in range(4):
        if b >= 1: add(mus, t0+k*beat, kick(), 0.8)
    if b >= 2:
        for k in range(8): add(mus, t0+k*beat/2, hat(k % 4 == 3), 0.22)
    if b >= 3:
        arp = [0, 7, 12, 7, 0, 7, 12, 16]
        for k, iv in enumerate(arp):
            add(mus, t0+k*beat/2, pluck(f0*4*2**(iv/12)), 0.5)
mus = mus/np.max(np.abs(mus))*0.9
# fondu d'entrée / sortie
fi = np.minimum(np.arange(N)/(1.5*SR), 1); fo = np.minimum((N-np.arange(N))/(3*SR), 1)
mus *= fi*fo
# bruitages : whoosh à chaque coupe, tic sur les repères, boum sur le badge
sfx = np.zeros(N)
def whoosh(dur=0.32):
    n = int(dur*SR); x = rng.standard_normal(n); t = np.arange(n)/SR
    y = np.zeros(n); fc = 300+5000*(t/dur)**2
    s = 0.0
    for i in range(n):
        a = np.exp(-2*np.pi*fc[i]/SR); s = (1-a)*x[i]+a*s; y[i] = s
    return y/np.max(np.abs(y))*np.sin(np.pi*t/dur)**2
W = whoosh()
for s in sc.S[1:-1]: add(sfx, s['t0']-0.12, W, 0.22)
def tic(f=1800):
    n = int(0.12*SR); t = np.arange(n)/SR; return np.sin(2*np.pi*f*t)*np.exp(-t*45)
for s in sc.S:
    for m in s['marks']: add(sfx, m[5], tic(), 0.35)
add(sfx, 44.21, kick()*1.0, 0.8); add(sfx, 44.21, tic(900), 0.4)
add(sfx, 74.9, kick(), 0.8)            # carte « leçon »
add(sfx, 0.15, kick(), 0.9)            # entrée du hook
def wav(path, mono):
    st = np.stack([mono, np.roll(mono, 40)], 1)
    st = np.clip(st, -1, 1); d = (st*32767).astype('<i2')
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
wav('rushes/musique.wav', mus); wav('rushes/sfx.wav', sfx/ max(1e-9, np.max(np.abs(sfx)))*0.9)
print("ok", DUR)
