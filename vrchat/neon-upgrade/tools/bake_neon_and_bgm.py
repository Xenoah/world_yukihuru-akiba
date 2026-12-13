#!/usr/bin/env python3
"""Deterministically bake the neon spill/puddle map and original stereo loop."""
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
import numpy as np
from PIL import Image

P = Path(sys.argv[1]).resolve(strict=True)
A = P / "Assets" / "Akihabara"
layout = json.loads((A / "world-layout.json").read_text(encoding="utf-8"))
rg = np.random.default_rng(251213)
w, h = 1024, 1152
xx = np.linspace(-64, 64, w, dtype=np.float32)[None, :]
zz = np.linspace(72, -72, h, dtype=np.float32)[:, None]  # Unity UV origin is lower left.
light = np.zeros((h, w, 3), np.float32)
pond = np.zeros((h, w), np.float32)

def area(cx, cz, wx, wz):
    ix = np.flatnonzero((xx[0] >= cx - 4*wx) & (xx[0] <= cx + 4*wx))
    iz = np.flatnonzero((zz[:,0] >= cz - 4*wz) & (zz[:,0] <= cz + 4*wz))
    if not ix.size or not iz.size:
        return None
    xs, zs = slice(ix[0], ix[-1]+1), slice(iz[0], iz[-1]+1)
    return zs, xs, (xx[:,xs]-cx)/wx, (zz[zs,:]-cz)/wz

num = 0
for x, y, z0, r, g, b, gain, radius in layout['glows']:
    z = -z0
    c = np.array([r, g, b], np.float32)
    chroma = float(np.ptp(c))
    if y < .85 or y > 19 or gain < .45:
        continue
    # Which pavement does this facade face? A narrow, long wash falls toward the road.
    xbank = abs(x) <= 22 and (abs(z) > 10 or abs(x) >= abs(z))
    zbank = abs(z) <= 19 and not xbank
    if not (xbank or zbank):
        continue
    num += 1
    reach = np.clip(1.55 + y*.34 + radius*.9, 2.0, 8.5)
    c = np.maximum(c - (.12 if chroma > .16 else .05), 0) ** 1.75
    energy = (.045 + .22 * chroma) * min(gain,4)**.82 * (1-y/29)
    for t, strength, bend in [(0.48,1,0),(0.87,.42,.18),(1.25,.13,-.09)]:
        cx = x - np.sign(x)*reach*t if xbank else x + bend
        cz = z - np.sign(z)*reach*t if zbank else z + bend
        long = .8 + reach*.22
        narrow = .24 + min(radius,.75)*.65 + y*.026
        a = area(cx,cz,long if xbank else narrow,narrow if xbank else long)
        if a is None:
            continue
        zs,xs,u,v=a
        streak = np.exp(-.5*(u*u+v*v)) * strength * energy
        light[zs,xs,:] += streak[...,None]*c

def add_pond(cx, cz, wx, wz):
    a = area(cx,cz,wx,wz)
    if a is None:
        return
    zs,xs,u,v=a
    phase = float(rg.uniform(0,np.pi*2))
    angle = np.arctan2(v,u)
    rind = 1 + .14*np.cos(3*angle+phase)+.078*np.sin(7*angle+phase*.83)
    dist = np.sqrt(u*u + v*v)/rind
    edge = np.clip((1.03-dist)/.17,0,1)
    m = edge*edge*(3-2*edge)
    pond[zs,xs] = np.maximum(pond[zs,xs],m)

for side in (-1,1):
    for k in range(14):
        add_pond(side * rg.uniform(4.8,8.7), -61+k*9.25+rg.uniform(-2.0,2.0),
                 rg.uniform(.38,1.29),rg.uniform(1.3,3.7))
    for k in range(11):
        add_pond(-51+k*10.2+rg.uniform(-1.7,1.7), side*rg.uniform(4.0,7.0),
                 rg.uniform(1.25,3.3),rg.uniform(.38,1.10))
for x,z,wx,wz in [(1.6,-4,1.38,2.20),(-3.4,2.8,2.05,.86),(5.1,9,1.21,2.64),
                  (-2.5,12,1.10,1.90),(2.2,22.7,1.13,2.79)]:
    add_pond(x,z,wx,wz)

# Encode chromatic reflected light in sRGB; linear alpha stores the pond boundary.
rgb = np.rint(np.clip(light,0,1)**(1/2.2)*255).astype(np.uint8)
rgba = np.dstack((rgb,np.rint(pond*255).astype(np.uint8)))
Image.fromarray(rgba,mode='RGBA').save(A/"Textures"/"NeonWetStreet.png",optimize=True)
print(f"Neon: {num} world emitters, {w}x{h}, puddle coverage {np.mean(pond>.5):.3f}")

# Original score, 24 bars at 88 BPM, circularly mixed to make the tail continuous.
sr, bpm = 32000, 88
beat = 60/bpm
bars = 24
total = round(bars*4*beat*sr)
mix = np.zeros((total,2), np.float32)

def add(sound, pos, amp, pan=0):
    position = int(round(pos*beat*sr)) % total
    l = float(np.sqrt(.5*(1-pan)))
    r = float(np.sqrt(.5*(1+pan)))
    seq = sound[:,None]*np.array([l,r])*amp
    n = min(len(sound),total-position)
    mix[position:position+n]+=seq[:n]
    mix[:len(sound)-n]+=seq[n:]

def ph(t,f):
    return 2*np.pi*f*t

def pitch(n):
    return 440*2**((n-69)/12)

def note(n,dur,kind):
    t=np.arange(int(dur*sr),dtype=np.float32)/sr
    f=pitch(n)
    v=ph(t,f)
    tail=np.clip((dur-t)/(.27 if kind=='pad' else .095),0,1)
    if kind=='key':
        y=np.sin(v+.23*np.sin(2*v)*np.exp(-t*3))+.20*np.sin(2*v)*np.exp(-t*4)+.085*np.sin(4.01*v)*np.exp(-t*10)
        env=np.minimum(t/.019,1)*np.exp(-t*2.1)*tail
    elif kind=='pad':
        y=.42*np.sin(v)+.19*np.sin(v*1.003)+.16*np.sin(v*.998)+.095*np.sin(2*v+.32*np.sin(t*1.7))+.06*np.sin(3*v)
        env=np.minimum(t/.39,1)*tail*(.86+.14*np.cos(t*1.1))
    elif kind=='bell':
        y=.76*np.sin(v)+.24*np.sin(2.006*v)*np.exp(-t*2)+.13*np.sin(3.98*v)*np.exp(-t*7)
        env=np.minimum(t/.012,1)*np.exp(-t*2.8)*tail
    else:
        y=.77*np.sin(v)+.17*np.sin(v*2)+.05*np.sin(v*3)
        env=np.minimum(t/.027,1)*np.exp(-t*.8)*tail
    return (y*env).astype(np.float32)

# A major/F-sharp minor: slow electric piano and sustained harmony; no samples.
chords=[
    (45,[57,61,64,68,71]),(42,[57,61,64,68,71]),(38,[54,57,61,64,69]),(40,[56,59,62,66,71]),
    (45,[57,61,64,68,71]),(37,[56,59,61,64,68]),(38,[57,61,64,66,69]),(40,[56,59,62,66,71]),
]
phrase=[[(.75,76),(2.0,73),(3.25,71)],[(.5,69),(2.75,71)],[(.5,73),(2.5,76),(3.5,78)],
        [(1.0,76),(2.75,71)],[(.25,76),(1.75,81),(3.0,80)],[(.5,76),(2.5,73)],
        [(1,69),(2.0,73),(3.25,76)],[(.5,74),(1.75,71),(3,68)]]
for k in range(bars):
    bass,c=chords[k%len(chords)]
    base=4*k
    section=k//8
    for q,n in enumerate(c):
        add(note(n,3.8,'pad'),base-.16+q*.053,.036 if section!=1 else .043,(q-2)*.32)
    for j, t0 in enumerate([0,.72,1.55,2.37,3.22]):
        ix=[1,3,0,4,2][j]
        add(note(c[ix]+(12 if j==3 else 0),1.38,'key'),base+t0,.083 if j==0 else .065,(ix-2)*.27)
    add(note(bass,1.09,'bass'),base,.10)
    add(note(bass+(12 if k%4==3 else 0),.9,'bass'),base+2.25,.072)
    for j,(t0,n) in enumerate(phrase[k%8]):
        if section==0 and j==2:
            continue
        if section==2 and k%8==7 and j==2:
            n=69
        add(note(n,1.42,'bell'),base+t0,.080 if section==1 else .061,.23+.12*np.sin(k))
        add(note(n,1.28,'bell'),base+t0+.52,.021,-.39)
    t=np.arange(int(sr*.16),dtype=np.float32)/sr
    pulse=np.sin(2*np.pi*(51*t+2.4*(1-np.exp(-36*t))))*np.exp(-t*27)*np.clip(t*230,0,1)
    add(pulse,base,.057)
    if section:
        add(pulse,base+2,.030)
    for j in (1.0,3.0,3.62):
        dt=np.arange(int(sr*.060),dtype=np.float32)/sr
        noise=rg.normal(0,1,len(dt)).astype(np.float32)
        noise=np.concatenate(([0],np.diff(noise)))*np.exp(-dt*81)*np.minimum(dt*800,1)
        add(noise,base+j,.012,(j-2)*.22)
dry=mix.copy()
for dt, gain in [(.063,.10),(.121,.08),(.211,.057),(.337,.04)]:
    mix += np.roll(dry[:,::-1],int(sr*dt),axis=0)*gain
mix -= mix.mean(axis=0)
mix = np.tanh(mix*1.12)
mix *= .78/max(np.max(np.abs(mix)),.001)
with tempfile.TemporaryDirectory() as tmp:
    wav=Path(tmp)/'loop.wav'
    with wave.open(str(wav),'wb') as f:
        f.setparams((2,2,sr,0,'NONE','not compressed'))
        f.writeframes(np.round(mix*32767).astype('<i2').tobytes())
    dest=A/'Audio'/'AfterTheLastTrain.ogg'
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-i',str(wav),
                    '-c:a','libvorbis','-q:a','5',str(dest)],check=True)
print(f"Original BGM: {total/sr:.3f}s, peak {np.max(np.abs(mix)):.4f}, "
      f"RMS {np.sqrt(np.mean(mix**2)):.4f}, wrap delta {np.max(np.abs(mix[0]-mix[-1])):.4f}")
