"""Original instrumental scores and train acoustics for the r6 district.

Run python -B tools/six_sound.py [--output PATH] [--verify].
No samples, external scores or recorded response files are loaded.
"""
from pathlib import Path
from functools import lru_cache
import argparse, json, math, wave
import numpy as np
from scipy import signal
from soundscape import (SR, TAU, OUTPUT, attack, fade_last, noise, put, seconds,
                        time, write, inspect, rms, db, release)
from terminal_sound import room

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'docs'/'SOUND6.json'
STORES={'Maid':(100,3,24),'PC':(120,4,16),'Discount':(128,4,16),'Parts':(96,4,16)}
S=np.sin
E=np.exp

def cyclic(x,freq,order=2):
    sos=signal.butter(order,freq,'bandpass',fs=SR,output='sos')
    return signal.sosfilt(sos,np.r_[x[-SR:],x])[SR:]

@lru_cache(maxsize=128)
def voice(name,midi,length):
    """One fresh oscillator/envelope per pitched or percussive instrument."""
    tails={'celesta':1.7,'mallet':.48,'pizz':.42,'tine':.86,'hat':.13,'rim':.21,
           'brush':.38,'snare':.23,'kick':.24,'paper':.10,'ride':.68}
    t=time(length+tails.get(name,.28))
    f=440*2**((midi-69)/12)
    p=TAU*f*t
    atk,rel=.006,.057
    seed=midi+sum(ord(c)*47 for c in name)
    rng=np.random.default_rng(seed)
    def band(a,b):return noise(rng,len(t),a,b)
    if name=='celesta':
        # Bell-like modes on a bar and short resonances of its wooden box.
        y=S(p)*E(-2.85*t)+.22*S(2.013*p)*E(-7*t)+.15*S(4.08*p)*E(-16*t)
        y+=.11*S(.506*p)*E(-14*t)+.053*band(685,3600)*E(-57*t)
        atk,rel=.0021,.37
    elif name=='reed':
        v=p+.085*S(TAU*5.44*t)*attack(t,.23)-.15*E(-40*t)
        y=(S(v)+.205*S(3*v)+.06*S(2*v)+.05*S(5*v)+.043*band(1130,3440))
        y*=.78+.14*E(-11*t)+.075*S(33*t)
        atk,rel=.042,.059
    elif name=='pizz':
        y=(S(p-.21*E(-23*t))+.34*S(2.003*p)*E(-11*t)+.16*S(3.003*p)*E(-17*t))
        y=(y+.09*band(580,2480)*E(-54*t))*E(-5*t)
        atk,rel=.003,.081
    elif name=='bow':
        y=(.55*S(.998*p)+.55*S(1.002*p+.84)+.23*S(2*p)+.083*S(3.997*p))
        y*=.93+.07*S(TAU*4.5*t)
        atk,rel=.072,.091
    elif name=='mallet':
        y=S(p)*E(-6*t)+.44*S(3.96*p)*E(-23*t)+.12*band(280,3940)*E(-61*t)
        atk,rel=.002,.11
    elif name=='brass':
        v=p-.82*attack(t,.018)+.06*S(29*t)
        y=np.tanh(1.3*(S(v)+.58*S(2*v)+.26*S(3*v)+.14*S(4*v)))
        y*=.74+.26*E(-10*t)
        atk,rel=.013,.025
    elif name=='tine':
        y=S(p+.85*S(2.006*p)*E(-5*t)+.032*S(26*t))+.17*S(1.004*p+.3)
        y+=.13*S(3.998*p)*E(-15*t)+.044*band(500,1470)*E(-33*t)
        y*=E(-.91*t)*(.9+.10*S(TAU*4.13*t))
        atk,rel=.009,.177
    elif name=='sub':
        y=np.tanh(1.36*(S(p)+.375*S(2*p)*E(-3*t)+.155*S(3*p)*E(-15*t)))
        atk,rel=.008,.035
    elif name=='bass':
        y=S(p+.19*attack(t,.013))+.43*S(2.004*p)*E(-2*t)+.24*S(3.01*p)*E(-6*t)
        y+=.061*band(200,1400)*E(-22*t)+.081*S(4.015*p)*E(-10*t)
        y*=E(-1.64*t)
        atk,rel=.005,.065
    elif name=='pulse':
        y=sum((S(p*k)/k)*E(-(k-1)*3.1*t) for k in (1,3,5,7,9))
        y*=E(-3.1*t)
        atk,rel=.002,.048
    elif name=='pad':
        y=.38*(S(p-.86)+S(p*1.004)+S(p*.995+1.37)+.34*S(2*p+.42))
        y*=.89+.11*S(TAU*4*t)
        atk,rel=.051,.083
    elif name=='lead':
        v=p+.046*S(TAU*5*t)
        y=S(v+.49*S(1.001*v)*E(-5*t))+.15*S(v*2.002)+.071*S(v*4.01)*E(-6*t)
        atk,rel=.011,.065
    elif name=='kick':
        y=S(TAU*(58*t+1.72*attack(t,.018)))*E(-13*t)+.16*band(680,2300)*E(-92*t)
        atk,rel=.001,.048
    elif name=='snare':
        y=.8*S(TAU*(179*t+.39*attack(t,.011)))*E(-24*t)+.54*band(870,6500)*E(-19*t)
        atk,rel=.001,.042
    elif name=='rim':
        y=(S(787*TAU*t)+.55*S(1402*TAU*t)+.38*S(349*TAU*t)+.34*band(520,3020))*E(-49*t)
        atk,rel=.001,.026
    elif name=='brush':
        y=band(987,6132)*E(-8.2*t)
        atk,rel=.045,.067
    elif name=='paper':
        y=band(3340,8400)*E(-47*t)
        atk,rel=.0018,.019
    elif name in ('ride','hat'):
        decay=5.7 if name=='ride' else 39
        y=.21*sum(S(TAU*i*t) for i in (1129,2540,3590,5521,5691,7139))
        y=(y+.67*band(4321,10580))*E(-decay*t)
        atk,rel=.001,.13
    else:raise ValueError(name)
    return fade_last(y*attack(t,atk)*release(t,length,rel),.032)

class Score:
    def __init__(self,genre,rng):
        self.rng=rng
        bpm,metre,bars=STORES[genre]
        self.genre=genre
        self.beat=60/bpm
        self.dry=np.zeros(seconds(metre*bars*self.beat))
        self.send=np.zeros_like(self.dry)
        self.scatter={'Maid':.009,'PC':.0008,'Discount':.003,'Parts':.013}[genre]
    def play(self,beat,ins,notes,duration,gain,wet=.19):
        if isinstance(notes,int):notes=[notes]
        for j,midi in enumerate(notes):
            start=self.beat*beat+self.rng.uniform(-1,1)*self.scatter+j*self.scatter*.52
            y=voice(ins,midi,self.beat*duration)
            level=gain*self.rng.uniform(.94,1.04)
            put(self.dry,start,y,level)
            put(self.send,start,y,level*wet)
    def mix(self):
        rt={'Maid':1.43,'PC':1.14,'Discount':.61,'Parts':1.03}[self.genre]
        field=room(self.send,self.rng,rt,[(11,.33),(16.4,-.21),(29,.27),(44,.17)])
        if self.genre=='PC':
            field+=.6*np.roll(self.send,seconds(.75*self.beat))+.25*np.roll(self.send,seconds(1.5*self.beat))
        x=cyclic(self.dry+field,[48,9200])
        # A mild, wrap-aware compressor. High pass leaves room for city bass.
        env=signal.sosfilt(signal.butter(1,3.1,fs=SR,output='sos'),np.r_[x[-SR:],x]**2)[SR:]
        x/=np.maximum(1,env/(1.23*x.std())**2)**.24
        return x

def maid(s):
    # D major, 24 bars in triple time. Chiming phrase, clarinet reply, coda.
    bars=[(43,[59,62,66,69]),(45,[57,61,64,67]),(42,[57,61,64,69]),(47,[57,62,66,71]),
          (40,[55,59,62,66]),(45,[55,61,64,71]),(38,[57,62,66,71]),(38,[57,60,66,69])]
    line=[[71,74,78,76],[73,69,71,73],[69,73,76,78],[74,71,69],
          [67,71,74,76],[73,76,79,76],[78,74,71,69],[72,69,66],
          [74,78,81,83],[81,76,79],[76,73,69,71],[74,73,71],
          [71,67,66,64],[67,69,73,76],[74,78,81],[84,81,78,76],
          [83,81,78,74],[76,73,69,73],[78,76,73],[71,74,78,81],
          [79,78,76,71],[73,69,76,73],[74,69,66],[62,66,69,74]]
    for i,melody in enumerate(line):
        root,chord=bars[i%8 if i!=23 else 6]
        a=3*i
        s.play(a,'bass',root,.92,.39,.06)
        for p in (1,2):
            s.play(a+p,'pizz',chord[:3],.59,.131 if p==1 else .113)
            s.play(a+p+.5,'paper',0,.09,.047)
        if i%4<3:s.play(a+2.5,'pizz',chord[-1],.27,.098)
        if i%4==3:s.play(a+1.5,'celesta',chord[-1]+12,.36,.117,.48)
        if i>=4:s.play(a-.025,'bow',chord[1:3],2.70,.076,.34)
        steps=([0,1.5,2] if i%2 else [0,.5,1.5]) if len(melody)==3 else ([0,.5,1.5,2] if i%2 else [0,1,1.5,2.5])
        for j,note in enumerate(melody):
            ins='reed' if 8<=i<16 else 'celesta'
            s.play(a+steps[j],ins,note,(steps+[3])[j+1]-steps[j]-.07,.32 if not j else .27,.32)
            if i>=16 and not j:s.play(a+.012,'reed',note-12,1.2,.124,.23)

def pc(s):
    # Broken pulse chords and a slow glass keyboard on the B section.
    changes=[(38,[57,60,65,69]),(34,[53,57,62,65]),(41,[53,57,60,67]),(36,[55,58,62,64]),
             (38,[53,57,60,64]),(31,[53,58,62,69]),(34,[53,57,62,65]),(33,[55,57,61,64])]
    hooks=[[77,76,72],[74,72,69],[69,72,79],[76,74,70],
           [69,72,77],[74,69,70],[72,69,65],[67,69,73]]
    for i in range(16):
        root,chord=changes[i%8]
        a=i*4
        s.play(a+.105,'pad',chord,3.77,.111,.22)
        for j in range(4):
            s.play(a+j,'kick',0,.24,.64,.014)
            s.play(a+j+.5,'hat',0,.16,.184,.18)
            s.play(a+j+.25,'paper',0,.10,.085)
            if j%2:s.play(a+j+.008,'snare',0,.19,.30,.14)
        for j,b in enumerate((0,.75,1.5,2.5,3.25)):
            s.play(a+b,'sub',root+(12 if j in (2,4) else 0),.46 if j%2 else .35,.33,.02)
        seq=[0,2,1,3,2,0,2,3] if i%4<2 else [3,1,0,2,1,3,2,0]
        for j,k in enumerate(seq):
            s.play(a+j*.5+.25,'pulse',chord[k]+12,.26,.135 if j%2 else .174,.31)
        if i>=8 or i in (3,7):
            for j,n in enumerate(hooks[i%8]):
                s.play(a+[0,1.75,2.5][j],'lead',n,[1.28,.42,1.15][j],.214,.43)
        if i%4==3:
            for k in range(3):s.play(a+3.25+.25*k,'snare',0,.11,.11+k*.03,.25)

def discount(s):
    # Marimba calls and short brass answers with a walking bass counterpoint.
    bars=[(41,[57,60,65]),(38,[53,57,60]),(43,[55,58,62]),(36,[55,58,64]),
          (41,[53,57,60]),(46,[53,58,62]),(43,[53,58,62]),(36,[55,58,64])]
    melody=[[72,69,65,69,72],[74,72,69,65],[67,70,74,77,74],[76,72,70,67],
            [69,72,77,79,77],[74,70,65,62],[67,70,74,72,70],[67,70,72,76]]
    for i in range(16):
        a=4*i
        root,chord=bars[i%8]
        for j in range(4):
            if j<3 or i%4<3:s.play(a+j,'kick',0,.19,.495,.053)
            s.play(a+j+.5,'hat',0,.13,.160)
            s.play(a+j+.75,'paper',0,.06,.089)
            if j%2:
                s.play(a+j,'snare',0,.21,.34,.19)
                s.play(a+j+.018,'rim',0,.09,.136,.27)
            s.play(a+j+.53,'brass',chord,.21,.107,.16)
        for j,b in enumerate((0,.75,1.5,2,2.75,3.5)):
            s.play(a+b,'bass',root+[0,12,7,0,7,12][j],.33,.35,.039)
        for j,midi in enumerate(melody[i%8]):
            part='brass' if (i//4)%2 and j>=2 else 'mallet'
            b=([0,.5,1.25,2.25,3] if i%2==0 else [.25,1,2,2.75])[j]
            s.play(a+b,part,midi,.37 if part=='mallet' else .52,.37 if part=='mallet' else .218,.21)
            if i>=8:s.play(a+b+.006,'mallet',midi+12,.34,.133,.25)
        if i%4==3:
            for k in range(4):s.play(a+3+k*.25,'rim',0,.095,.154+.033*k,.14)

def parts(s):
    # Laid-back electric piano. Top line voiced independently over ii-V changes.
    chords=[(41,[55,60,63,67]),(46,[56,60,62,65]),(39,[55,58,62,65]),(36,[55,58,62,63]),
            (41,[56,60,63,67]),(46,[56,62,65,72]),(39,[55,60,62,65]),(39,[55,58,61,65]),
            (44,[55,58,60,63]),(43,[53,56,59,62]),(36,[55,58,62,63]),(41,[55,57,60,63]),
            (41,[56,60,63,67]),(46,[56,62,65,69]),(39,[55,58,62,65]),(36,[58,61,64,67])]
    top=[[72,75],[74,72],[70,67],[63,67],[68,72],[74,70],[72,67],[67,73],
         [72,75],[71,68],[67,63],[60,69],[68,67],[65,74],[70,67],[64,67]]
    for i,(root,chord) in enumerate(chords):
        a=i*4
        for j in range(4):
            s.play(a+j,'ride',0,.23,.057 if j%2 else .082,.15)
            if j%2:
                s.play(a+j+2/3,'ride',0,.16,.068,.14)
                s.play(a+j+.016,'brush',0,.42,.141,.25)
                s.play(a+j+.014,'rim',0,.16,.137,.22)
            else:s.play(a+j,'kick',0,.19,.32,.026)
        for j,b in enumerate((0,1+2/3,2,3+2/3)):
            s.play(a+b,'bass',[root,root+7,root+12,chords[(i+1)%16][0]-1][j],[1.32,.23,1.21,.21][j],.38,.08)
        for b in ([2/3,2+2/3] if i%2 else [0,1+2/3,3]):
            s.play(a+b+.031,'tine',chord,.72,.144,.27)
        for j,n in enumerate(top[i]):
            s.play(a+[1,2+2/3][j]+.041,'tine',n,.83,.226,.37)
        if i%4==3 or 8<=i<=12:
            for j,n in enumerate(reversed(chord[:3])):
                s.play(a+2+j*2/3,'mallet',n+12,.51,.126,.31)

def music(name,rng):
    score=Score(name,rng)
    {'Maid':maid,'PC':pc,'Discount':discount,'Parts':parts}[name](score)
    return score.mix()

TRACK=math.hypot(1.,.103)
LENGTH=(392+.4375*16**2)*TRACK
DWELL=(36.,44.)
CARS=(-19.4,0.,19.4)
AXLES=[c+b+a for c in CARS for b in (-6.52,6.52) for a in (-1.15,1.15)]
RADIUS=.389
PERIOD=60.

def motion(t):
    east=np.where(t<20,14*t,np.where(t<36,392-.4375*(36-t)**2,
                                np.where(t<44,392.,392+.4375*(t-44)**2)))
    speed=np.where(t<20,14.,np.where(t<36,.875*(36-t),.875*np.maximum(0,t-44)))
    return east*TRACK,speed*TRACK

def crossing(s):
    x=(s%LENGTH)/TRACK
    if x<280:return x/14
    if x<392:return 36.-math.sqrt((392-x)/.4375)
    return 44.+math.sqrt((x-392)/.4375)

def contacts():
    # Twenty expansion joints per circuit. The stagger keeps tones non-periodic.
    for j in range(20):
        joint=(j+.34)*LENGTH/20+.76*math.sin(1.81*j)
        for a,offset in enumerate(AXLES):
            at=crossing(joint-offset)
            predicted,speed=motion(at)
            error=abs((predicted+offset-joint+LENGTH/2)%LENGTH-LENGTH/2)
            assert error<1e-7 and not 36<=at<44
            yield j,a,at,float(speed),joint

def wheel_hit(rng,axle,joint):
    # Two rails, transfer of the wheel load, chassis resonance, rail head ringing.
    t=time(.472)
    y=.81*S(TAU*(103+6*(axle%4))*t)*E(-15.5*t)
    y+=.61*S(TAU*(278+5*(joint%6))*t)*E(-26*t)
    y+=.29*S(TAU*728*t)*E(-38*t)+.13*S(TAU*1639*t)*E(-24*t)
    y+=.80*noise(rng,len(t),537,3600)*E(-73*t)
    y+=.14*noise(rng,len(t),3410,7230)*E(-29*t)
    y=fade_last(y*attack(t,.00074))
    dt=seconds(rng.uniform(.0054,.011))
    y[dt:]+=y[:-dt].copy()*.39
    return y

def phase(f,t):
    # Warp the phase by less than half a cycle over a minute for exact looping.
    cycles=np.cumsum(f)/SR
    return TAU*(cycles+(np.round(cycles[-1])-cycles[-1])*t/PERIOD)

def smooth(x):
    a=np.clip(x,0.,1.)
    return a*a*(3.-2.*a)

def train():
    rng=np.random.default_rng(812135)
    t=time(PERIOD)
    at,v=motion(t)
    u=v/(14.*TRACK)
    def band(a,b):return noise(rng,len(t),a,b)
    # Track-bound roughness, shared by successive wheelsets at the same location.
    rev=at/LENGTH*round(LENGTH/(TAU*RADIUS))
    surface=.94+.09*S(rev*TAU)+.054*S(at/LENGTH*TAU*round(LENGTH/(TAU*RADIUS)*2.5))+.052*S(at/LENGTH*TAU*377)
    texture=.46*band(42,142)+.31*band(153,491)+.18*band(679,2040)
    texture+=.063*band(2460,7150)
    wheel=texture*u**.76*surface
    # 5.76:1 reduction, two pole pairs, mesh tone and speed-dependent sidebands.
    # The fractional reduction and the drive settings are artistic estimates.
    rotor_hz=v/(TAU*RADIUS)*5.76
    regen=smooth((t-19.83)/.63)*smooth((36-t)/.36)
    traction=smooth((t-44)/.24)*smooth((59.94-t)/.40)
    load=.38+.44*regen+.61*traction
    shaft=phase(rotor_hz,t)
    electrical=phase(2*rotor_hz+2.7*traction-1.61*regen,t)
    mesh=phase(14*rotor_hz,t)
    speedgate=smooth(v/1.7)
    motor=(.21*S(2*electrical)+.138*S(4*electrical+.6*S(shaft)))
    motor+=.117*S(mesh+.37*S(shaft))+.058*S(2*mesh+.6*S(shaft))
    motor+=.057*S(mesh+electrical)+.049*S(mesh-electrical)
    pwm=phase(483+7.2*rotor_hz+210*traction+86*regen,t)
    motor+=.074*S(pwm+.98*S(electrical))+.039*S(2*pwm-1.48*S(electrical))
    wheel+=motor*speedgate*load
    # Disc ring evolving as the wheels slow; fade before the final halt.
    brake=smooth((t-29.8)/4.75)*smooth((36-t)/.38)
    angle=phase(1331+74*u+6.2*S(TAU*6*t)+2.7*S(TAU*11*t),t)
    wheel+=brake*(.094*S(angle)+.051*S(1.415*angle)+.18*band(902,3034))*(.75+.25*S(rev*TAU))
    for j,a,when,speed,joint in contacts():
        amp=(speed/(14.*TRACK))**.79*(.93-.014*abs(AXLES[a]))
        amp*=rng.uniform(.86,1.13)*(.69 if j%5 else 1.26)
        put(wheel,when,wheel_hit(rng,a,j),amp*1.45)
    # Cabin air extraction, compressor load and pneumatic pressure equalisation.
    comp=smooth((t-35.98)/.31)*smooth((43.1-t)/1.12)
    wheel+=(.058+.097*comp)*band(73,298)+.033*band(380,1100)
    wheel+=comp*(.073*S(TAU*95*t)+.047*S(TAU*190*t)+.035*S(TAU*387*t))
    for start,release_time,volume in [(35.29,.35,.26),(36.17,.51,.36),(42.91,.38,.33),(44.08,.25,.22)]:
        a=time(3.)
        breath=noise(rng,len(a),793,5426)+.68*noise(rng,len(a),241,799)
        put(wheel,start,fade_last(breath*attack(a,.035)*E(-a/release_time)),volume)
    for when in (35.95,36.17,43.92,44.32):
        put(wheel,when,wheel_hit(rng,0,7),.42)
    dry=cyclic(wheel,[41,10500])
    dry+=.14*room(dry,rng,.73,[(5.4,.31),(18.1,.26),(39.,-.24)])
    # A stationary diffuse roof reflection: distance-dependent delay slews the
    # frequencies through arrival and departure rather than time-stretching the clock.
    distance=np.sqrt((at-392*TRACK)**2+6.1**2)
    source=np.arange(len(t))-SR*(distance/343.+.015)
    moving=np.interp(source%len(t),np.arange(len(t)+1),np.r_[dry,dry[0]])
    level=smooth((107.-distance)/69.)*(6.1/distance)**.83
    reflecting=cyclic(moving*level,[89,5380])
    canopy=room(reflecting,rng,1.17,[(9.4,.34),(12.6,-.24),(23.2,.27),(48.2,.23),(65.8,-.17)])
    platform=.061*band(70,347)+.026*band(425,1776)+.012*band(1800,4256)
    platform*=.92+.078*S(TAU*t/12)+.047*S(TAU*t/5)
    platform+=canopy*.76+.21*reflecting
    # Pressure wash as the ends cross the platform's listening section.
    for x in (-29.,29.):
        when=crossing(392*TRACK+x)
        wave_t=time(2.4)
        wash=noise(rng,len(wave_t),71,520)+.34*noise(rng,len(wave_t),831,2530)
        put(platform,when-1.2,wash*S(math.pi*wave_t/2.4)**3,.22)
    return dry,cyclic(platform,[55,8600])

def samples(path):
    with wave.open(str(path),'rb') as fp:
        return np.frombuffer(fp.readframes(fp.getnframes()),'<i2')/32768.

def details(out):
    stats=[]
    for name,(bpm,metre,bars) in STORES.items():
        path=out/(name+'.wav')
        report=inspect(path,metre*bars*60/bpm)
        y=samples(path)
        n=seconds(60/bpm)
        assert len(y)==n*metre*bars
        bars_rms=[db(rms(a)) for a in y.reshape(bars,n*metre)]
        assert min(bars_rms)>-34 and report['peak_dbfs']<-1
        report.update(bpm=bpm,metre=metre,bars=bars,bar_range_dbfs=[min(bars_rms),max(bars_rms)])
        stats.append(report)
    for name in ('Rail','Platform'):
        path=out/(name+'.wav')
        y=samples(path)
        report=inspect(path,PERIOD)
        windows={'cruise':(3,16),'approach':(25,31),'braking':(32,35.7),'stop':(37.7,42.4),'start':(44.1,47.4),'accelerating':(50,55)}
        levels={k:db(rms(y[seconds(a):seconds(b)])) for k,(a,b) in windows.items()}
        report.update(window_rms_dbfs=levels)
        if name=='Rail':
            assert levels['stop']<levels['cruise']-6 and levels['stop']<levels['braking']-2
        else:assert levels['cruise']<levels['braking']-3
        stats.append(report)
    end,speed=motion(PERIOD)
    assert end==LENGTH and speed==motion(0)[1]
    times=list(contacts())
    assert len(times)==len(AXLES)*20
    err=0.
    for j,a,when,speed,joint in times:
        readback=motion(seconds(when)/SR)[0]+AXLES[a]
        err=max(err,float(abs((readback-joint+LENGTH/2)%LENGTH-LENGTH/2)))
    assert err<.00023
    return dict(audio=stats,track_length_metres=LENGTH,station_stop_x_displacement=392,
                dwell_seconds=list(DWELL),axles=len(AXLES),rail_joints=20,axle_events=len(times),
                max_sample_grid_joint_error_m=round(err,8),
                first_contact_after_departure_s=round(min(w for _,_,w,_,_ in times if w>=44),6),
                last_contact_before_arrival_s=round(max(w for _,_,w,_,_ in times if w<36),6),
                note='Composed PCM sources, not a runtime capture. All times use one 60 s local cycle.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=OUTPUT)
    p.add_argument('--verify',action='store_true')
    opt=p.parse_args()
    if not opt.verify:
        opt.output.mkdir(parents=True,exist_ok=True)
        for i,name in enumerate(STORES):
            rng=np.random.default_rng(612120+i)
            write(opt.output/(name+'.wav'),music(name,rng),-19.,rng)
        voice.cache_clear()
        rail,platform=train()
        for name,y,goal,seed in [('Rail',rail,-21.5,401327),('Platform',platform,-24.,401328)]:
            write(opt.output/(name+'.wav'),y,goal,np.random.default_rng(seed))
    stats=details(opt.output)
    if opt.verify:
        expected=json.loads(REPORT.read_bytes())
        assert stats==expected,'Audio masters or QA values differ from docs/SOUND6.json'
    elif opt.output==OUTPUT:
        REPORT.write_text(json.dumps(stats,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(stats,indent=2))
if __name__=='__main__':main()
