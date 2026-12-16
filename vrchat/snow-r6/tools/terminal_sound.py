"""Spatial audio loop for the concourse. See six_sound.py for the train and platform.

Only equations, seeded noise and procedural room responses are used. The
synthesizer helpers are shared with the street score in soundscape.py.
"""
from pathlib import Path
import argparse,json,math
import numpy as np
from scipy import signal
from soundscape import SR,TAU,OUTPUT,attack,fade_last,noise,put,seconds,time,write,inspect

HERE=Path(__file__).resolve().parents[1]
NOTES=HERE/'docs/TERMINAL-AUDIO.md'

def room(x,rng,tail,edges):
    # Early reflections at fixed flight times and a late diffuse decay.
    # Fold the end of the reverb into the next loop without a crossfade.
    t=time(tail)
    impulse=noise(rng,len(t),205,3340)*attack(np.maximum(0,t-.027),.028)*np.exp(-6.91*t/tail)
    impulse/=np.linalg.norm(impulse)
    for ms,level in edges:impulse[seconds(ms*.001)]+=level
    wet=signal.oaconvolve(x,impulse)
    wet[:len(impulse)-1]+=wet[len(x):]
    return wet[:len(x)]

def hall(rng):
    t=time(31)
    n=len(t)
    phase=t*TAU/31.
    # A constant-pressure air intake plus two distant mechanical resonances.
    bed=.23*noise(rng,n,72,342)+.14*noise(rng,n,270,1172)+.044*noise(rng,n,900,4470)
    bed*=.86+.103*np.sin(phase*3)+.041*np.cos(phase*11)
    bed+=.043*np.sin(TAU*100*t+.14*np.sin(phase*4))
    bed+=.024*np.sin(TAU*148*t+.57*np.sin(phase*7))
    dry=np.zeros(n)
    # Distant heels crossing terrazzo, with short sole scuffs and a pause.
    for start,count,rate,nearest,weight in ((-1.41,10,.523,4.,.69),(7.09,13,.421,7.,.83),
            (16.27,10,.560,3.,.84),(22.43,12,.486,6.,.68)):
        for i in range(count):
            u=time(.23)
            f=rng.uniform(128.,194.)
            tone=np.sin(TAU*f*u)*np.exp(-40*u)+.54*np.sin(TAU*398*u)*np.exp(-45*u)
            heel=noise(rng,len(u),330,1950)*np.exp(-59*u)
            s=fade_last(attack(u,.0021)*(tone+.74*heel))
            at=start+rate*i+rng.uniform(-.026,.026)
            gain=weight*rng.uniform(.95,1.34)/math.hypot(1,(i-nearest)*.45)
            put(dry,at,s,gain*(.87 if i%2 else 1))
            scuff=noise(rng,len(u),610,2790)*attack(u,.016)*np.exp(-24*u)
            put(dry,at+rng.uniform(.073,.115),fade_last(scuff),gain*.53)
    # Small castors crossing grout. Two axle pairs track the same joints.
    for start in (10.22,25.84):
        u=time(3.86)
        y=noise(rng,len(u),167,439)*(.73+.27*np.sin(TAU*8*u))
        y+=.4*noise(rng,len(u),670,3241)
        for i in range(9):
            for lag in (0,.152):
                b=time(.104)
                knock=np.sin(TAU*286*b)+.52*noise(rng,len(b),520,3600)
                put(y,.114+i*.407+lag,fade_last(knock*np.exp(-73*b)*attack(b,.001)),4.38)
        put(dry,start,y*np.sin(u*math.pi/3.86)**3,.22)
    # Unpitched gate movement and isolated soft electronic confirmation tones.
    # No announcement, station melody or sampled equipment sounds.
    for i,start in enumerate((2.92,6.61,13.15,19.51,20.98,26.39)):
        s=time(.82)
        hinge=.37*noise(rng,len(s),226,1625)+.16*np.sin(TAU*(118*s+61*s*s))
        put(dry,start+.068,hinge*np.sin(math.pi*s/.82)**4,.56)
        u=time(.229)
        freq=(844.,1028.,956.)[i%3]
        pip=np.sin(TAU*freq*u+.28*np.sin(TAU*2*freq*u))
        pip*=attack(u,.011)*np.exp(-np.maximum(0,u-.031)*39)
        put(dry,start,fade_last(pip),.23+.073*(i%2))
        for dt in (.028,.653):
            strike=noise(rng,len(u),388,4677)+.59*np.sin(TAU*473*u)
            put(dry,start+dt,fade_last(strike*attack(u,.0018)*np.exp(-62*u)),.52)
    wet=room(dry,rng,1.79,((9.6,.36),(24.1,-.26),(35.4,.30),(63.5,.23)))
    return bed+.76*dry+.58*wet

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=OUTPUT)
    p.add_argument('--verify',action='store_true',help='Verify the concourse master against the archived checksum.')
    opt=p.parse_args()
    if not opt.verify:opt.output.mkdir(parents=True,exist_ok=True)
    path=opt.output/'Hall.wav'
    if not opt.verify:
        rng=np.random.default_rng(410899)
        write(path,hall(rng),-22.6,rng)
    report=inspect(path,31)
    if opt.verify:
        assert report['sha256'] in NOTES.read_text(encoding='utf-8'),'Hall checksum'
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
