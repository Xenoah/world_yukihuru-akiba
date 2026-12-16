"""Compose and render Snow Circuit's original instrumental and acoustic loops.
No recorded, sampled or imported material. The score, instruments and mix are here.
Python 3.12, numpy 2.3.5 and scipy 1.17.0 were used for the distributed masters.
"""
from pathlib import Path
import argparse, hashlib, json, math, wave
import numpy as np
from scipy import signal as dsp

BASE = Path(__file__).resolve().parents[1]
OUTPUT = BASE/'Unity'/'Assets'/'City'/'Audio'
REPORT = BASE/'docs'/'AUDIO-qa.json'
SR, TAU, BPM = 32000, math.tau, 72
BEAT = 60/BPM
seconds = lambda s: round(s*SR)
def time(s):
    return np.arange(seconds(s))/SR
def hz(note):
    return 441.5*2**((note-69)/12)
def attack(t, a):
    return -np.expm1(-t/a)
def release(t, hold, decay):
    return np.exp(-np.maximum(t-hold, 0)/decay)
def fade_last(y, s=.035):
    n=min(seconds(s),len(y))
    y[-n:]*=np.linspace(1,0,n)**2
    return y
def put(dst, t, x, gain=1, pan=0):
    # Exact sample wrapping, including pickups and effects from the following cycle.
    i=seconds(t)%len(dst)
    if dst.ndim==2 and x.ndim==1:
        x=x[:,None]*np.sqrt([.5-.5*pan,.5+.5*pan])
    n=min(len(x),len(dst)-i)
    dst[i:i+n]+=gain*x[:n]
    if n<len(x):
        dst[:len(x)-n]+=gain*x[n:]

def noise(rng,n,lo,hi):
    # Prime the filter and overlap its ends, keeping constant power at the seam.
    pad=min(n//3,SR//4)
    x=dsp.sosfilt(dsp.butter(2,[lo,hi],btype='band',fs=SR,output='sos'),
                  rng.standard_normal(n+3*pad))[pad:]
    r=np.arange(pad)/pad*TAU/4
    y=x[pad:n+pad].copy()
    y[:pad]=x[n+pad:]*np.cos(r)+y[:pad]*np.sin(r)
    return y/y.std()

def echo(x,beat,weight):
    return np.roll(x[:,::-1],seconds(beat*BEAT),axis=0)*weight

def cabin(x,seed,size=2.8):
    # Two synthetic stereo room impulses. Delay the late field, filter out highs,
    # exponentially decay the ray density and fold the wet tail into the next cycle.
    rng=np.random.default_rng(seed)
    t=time(size)
    src=x.mean(axis=1)
    out=np.empty_like(x)
    for i in range(2):
        ir=noise(rng,len(t),170,4100)
        ir*=attack(np.maximum(0,t-.029),.043)*np.exp(-6.9*t/size)
        for ms,v in [(17,.11),(31,.15),(64,.26),(100,.3)]:
            ir[seconds((ms+5*rng.random())/1000)]+=rng.choice([-1,1])*v*35
        ir/=np.linalg.norm(ir)
        wet=dsp.oaconvolve(src,ir)
        out[:,i]=wet[:len(src)]
        out[:len(ir)-1,i]+=wet[len(src):]
    return out

def keys(rng,midi,duration,velocity,bright=False):
    # Soft struck tines. Vary the partial's decay separately from the fundamental.
    f=hz(midi+rng.uniform(-.022,.022))
    t=time(duration+2.1)
    p=TAU*f*t
    bend=.05*np.sin(TAU*4.4*t)
    body=np.sin(p+bend+(.42+.60*velocity)*np.exp(-t/.33)*np.sin(2.003*p))
    bell=.14*np.sin(2.005*p)*np.exp(-t/.8)+.13*np.sin(3.993*p)*np.exp(-t/.15)
    tine=.105*np.sin(5.07*p)*np.exp(-t/.081)+.036*noise(rng,len(t),900,3600)*np.exp(-t/.022)
    a=.008 if bright else .014
    y=(body+.085*np.sin(.998*p))*(.86*np.exp(-t/1.68)+.14)
    y+=bell*velocity+tine*velocity*(1.27 if bright else .74)
    y*=attack(t,a)*release(t,duration,.31)*(.96+.04*np.sin(TAU*4.7*t))
    return fade_last(y*velocity)

def struck(midi,vol=.5):
    t=time(3.1);p=TAU*hz(midi)*t
    y=np.sin(p)*np.exp(-2.6*t)+.27*np.sin(2.007*p)*np.exp(-4*t)
    y+=.065*np.sin(3.839*p)*np.exp(-11*t)+.067*np.sin(.502*p)*np.exp(-8*t)
    return fade_last(y*attack(t,.006)*vol)

def bass(midi,length):
    t=time(length+.6)
    p=TAU*hz(midi)*t+.036*np.sin(TAU*4*t)
    sound=.92*np.sin(p)+.25*np.sin(2*p)*np.exp(-1.65*t)+.12*np.sin(3*p)*np.exp(-3.3*t)
    return fade_last(sound*attack(t,.031)*release(t,length,.085)*np.exp(-t/2.5))

def pad(rng,midi,length):
    t=time(length+1.9)
    p=TAU*hz(midi)*t
    y=np.sin(p*1.002)+np.sin(p*.9975+1.3)+.15*np.sin(p*2.004)
    y+=.035*noise(rng,len(t),1400,5900)
    return fade_last(y*attack(t,.58)*release(t,length,.39)*.47)

# 24 bars, 4/4. Bass / electric key voicings. Phrases leave room for street sound.
HARMONY = [
    (31,(50,57,59,66)), (30,(49,52,57,61)), (35,(50,54,57,61)), (33,(52,55,59,62)),
    (40,(50,55,59,66)), (30,(49,52,57,61)), (31,(47,54,57,62)), (33,(50,52,55,59)),
    (38,(49,54,57,64)), (31,(50,54,59,62)), (35,(50,54,57,61)), (33,(49,52,59,66)),
    (36,(52,55,59,62)), (35,(50,54,57,61)), (40,(47,54,55,62)), (33,(49,52,55,59)),
    (35,(50,54,57,61)), (33,(50,54,57,64)), (31,(47,54,57,62)), (30,(49,52,57,61)),
    (31,(47,54,57,62)), (40,(50,55,59,66)), (33,(50,52,55,59)), (38,(47,52,54,61))]
# Bar, beat, semitone pitch, held beats. Highest voice plays on a narrower phantom stage.
MELODY = [
 (0,2.58,71,.28),(0,3.06,69,.7),(1,.51,64,.66),(1,1.57,66,1.3),
 (2,.06,73,.38),(2,1.07,71,1.22),(2,2.85,66,.28),(3,.04,64,1.42),
 (4,.59,67,.67),(4,1.59,71,.41),(4,2.14,76,1.45),(5,.5,73,.33),(5,1.06,69,1.36),
 (6,1.6,66,.28),(6,2.1,62,1.42),(7,.04,64,.68),
 (8,1.07,69,.48),(8,1.83,71,.37),(8,2.58,73,.28),(9,.08,74,1.35),(9,2.63,71,.72),
 (10,1.03,69,.28),(10,1.55,66,.57),(10,2.63,62,.76),(11,.08,64,1.85),
 (12,.07,67,.63),(12,1.11,71,.48),(12,2.09,74,1.48),(13,.08,73,.44),(13,.85,71,.37),
 (13,1.58,69,1.1),(14,.53,67,.33),(14,1.05,64,1.4),(15,1.57,61,.88),
 (16,2.57,71,.31),(16,3.09,69,.74),(17,.55,64,.79),(17,1.58,66,1.6),
 (18,.07,74,.84),(18,1.63,71,.48),(18,2.57,69,.68),(19,.05,64,1.42),
 (20,.57,67,.43),(20,1.56,71,.33),(20,2.09,74,1.34),(21,.61,71,.36),
 (21,1.03,67,.65),(21,2.59,64,.33),(22,.06,62,.69),(22,1.04,61,1.15),(23,.08,62,1.6)]

def music(rng):
    n=seconds(24*4*BEAT)
    keys_bus=np.zeros((n,2))
    base=np.zeros_like(keys_bus)
    air=np.zeros_like(keys_bus)
    for i,(low,chord) in enumerate(HARMONY):
        at=i*4*BEAT
        after=.91 if i not in (7,15,23) else .60
        put(base,at+.016,bass(low,BEAT*(2.47 if i%4!=3 else 1.96)),.63*after)
        if 8<=i<15 and i!=11:
            put(base,at+2.6*BEAT,bass(low+12,BEAT*.63),.26)
        for j,key in enumerate(chord):
            lag=.021*j+rng.uniform(-.01,.01)
            hold=BEAT*(2.05+rng.uniform(-.24,.24))*after
            put(keys_bus,at+lag,keys(rng,key,hold,rng.uniform(.53,.77)),.35,pan=(-.3,.04,.25,-.18)[j])
            if j in (1,3) and i%4 in (0,2):
                put(air,at-.17,pad(rng,key+12,2.47*BEAT),.063,pan=(-.72 if j==1 else .73))
        if i%4==1 or i in (2,8,10,12,18):
            put(keys_bus,at+2.61*BEAT,keys(rng,chord[-1],.48,.51),.29,pan=.39)
    for i,b,note,length in MELODY:
        put(keys_bus,(4*i+b)*BEAT+rng.uniform(-.016,.016),
            keys(rng,note,length*BEAT,rng.uniform(.65,.89),True),.565,pan=.085)
    for i,b,note in [(1,3.31,81),(3,2.60,76),(6,3.31,78),(9,3.6,83),(11,2.61,81),
                     (14,3.35,78),(15,3.05,76),(18,3.58,81),(21,3.18,83),(23,.68,76)]:
        put(air,(4*i+b)*BEAT,struck(note),.18,rng.uniform(-.52,.52))
    # Warm low-passed electronic pulse, brushed taps. Pull back before each turnaround.
    for i in list(range(4,7))+list(range(8,15))+list(range(16,21)):
        for b in ([.01,2.58] if i%2 else [.01]):
            t=time(.5)
            kick=np.sin(TAU*(52*t+1.37*(1-np.exp(-t/.026))))*np.exp(-14*t)*attack(t,.005)
            put(base,(4*i+b)*BEAT,fade_last(kick),.43)
        for b in [1.04,3.05]:
            t=time(.33)
            wire=noise(rng,len(t),800,4300)*np.exp(-34*t)*attack(t,.002)
            tap=wire*.49+np.sin(TAU*262*t)*np.exp(-39*t)
            put(base,(4*i+b)*BEAT,fade_last(tap),.104,-.31)
        for b in [.56,1.57,2.555,3.58]:
            if rng.random()<.25:continue
            t=time(.26)
            dust=noise(rng,len(t),4500,9200)*np.exp(-42*t)*attack(t,.002)
            put(base,(4*i+b)*BEAT,fade_last(dust),rng.uniform(.024,.051),.39)
    # No library reverb or impulse responses.
    wet=cabin(keys_bus+.6*air,19,3.6)
    reflected=echo(keys_bus,.75,.085)+echo(keys_bus,1.5,.057)
    return keys_bus+base+air+reflected+.29*wet+.12*echo(wet,.75,1)

def street(rng):
    t=time(37);n=len(t)
    p=TAU*t/37
    air=noise(rng,n,79,590)*(.64+.11*np.cos(p*3)+.15*np.sin(5*p-.45))
    floor=noise(rng,n,42,136)*(.5+.1*np.sin(2*p+.64))
    soft=noise(rng,n,592,2990)*(.122+.021*np.cos(p*7)+.015*np.sin(9*p+1.1))
    y=air+floor+soft
    # Air movement around the corner. Inverse-distance attenuation and radial phase.
    for start,speed,offset,note in [(4.1,7.,17,117),(21.7,8.7,13,91),(29,6.4,28,128)]:
        tau=time(10)-5
        d=np.hypot(offset,speed*tau)
        envelope=np.cos(tau*TAU/20)**2*(offset/d)**1.3
        phase=TAU*note*(tau-d/343)
        spray=noise(rng,len(tau),465,4100)+.34*noise(rng,len(tau),3200,9200)
        rubber=noise(rng,len(tau),88,701)
        motor=np.sin(phase)+.28*np.sin(2*phase)+.11*np.sin(4*phase)
        put(y,start-5,envelope*(.40*spray+.39*rubber+.105*motor))
    for tm in [1.14,1.53,9.06,17.3,20.1,25.28,32.61]:
        t=time(.13)
        water=np.sin(TAU*rng.uniform(560,760)*(t+2.8*t*t))*np.exp(-45*t)*attack(t,.0014)
        put(y,tm,fade_last(water),.44)
    return y

def hum(rng):
    t=time(11)
    theta=TAU*t/11
    fan=TAU*87*t+.33*np.sin(2*theta)
    y=.44*noise(rng,len(t),90,630)+.14*noise(rng,len(t),630,3500)
    y+=.49*np.sin(fan)+.23*np.sin(2*fan+.2)+.075*np.sin(4*fan+.83)
    y*=.89+.034*np.cos(3*theta)+.016*np.cos(17*fan)
    return y+.14*np.sin(TAU*50*t)+.165*np.sin(TAU*100*t+.48)+.08*np.sin(TAU*200*t+.09)

def chime(rng):
    y=np.zeros(seconds(1.7))
    for dt,midi,amp in [(.013,71,.7),(.177,78,.52),(.267,76,.37)]:
        tone=struck(midi)
        put(y,dt,fade_last(tone[:seconds(1.36)],.19),amp)
    t=time(.25)
    clunk=attack(t,.0017)*np.exp(-28*t)*(np.sin(TAU*205*t)+.33*noise(rng,len(t),280,3600))
    put(y,.495,fade_last(clunk),.32)
    return y

def db(x):return round(float(20*np.log10(max(1.e-12,x))),3)
def rms(x):return np.sqrt(np.mean(x*x))

def write(path,y,target_db,rng):
    y-=y.mean(axis=0)
    y*=10**(target_db/20)/rms(y)
    y=.88*np.tanh(y/.88)
    y+=((rng.random(y.shape)-rng.random(y.shape))/65536)
    encoded=np.rint(y*32767).astype('<i2')
    with wave.open(str(path),'wb') as fp:
        fp.setnchannels(y.shape[1] if y.ndim>1 else 1)
        fp.setsampwidth(2)
        fp.setframerate(SR)
        fp.writeframes(encoded.tobytes())

def inspect(path,seconds_expected):
    with wave.open(str(path),'rb') as fp:
        assert fp.getsampwidth()==2 and fp.getframerate()==SR
        assert fp.getnframes()==seconds(seconds_expected), path
        assert fp.getnchannels()==(2 if path.stem=='Night' else 1)
        y=np.frombuffer(fp.readframes(fp.getnframes()),'<i2').reshape(-1,fp.getnchannels())/32768
    peak=np.max(np.abs(y));level=rms(y);dc=np.max(np.abs(y.mean(axis=0)))
    jump=np.max(np.abs(y[0]-y[-1]));delta=np.diff(y,axis=0)
    assert .008<level<.20 and peak<.91 and dc<.001, (path,peak,level,dc)
    loop=path.stem!='Chime'
    if loop:
        assert jump<max(.001,np.quantile(np.abs(delta),.995)), (path,'wrap',jump)
        assert rms(y[-SR//10:])>.001 and rms(y[:SR//10])>.001
    else:
        assert np.max(np.abs(y[:100]))<.001 and np.max(np.abs(y[-100:]))<.001
    result={'file':path.name,'length_seconds':len(y)/SR,'rate_hz':SR,
            'channels':y.shape[1],'peak_dbfs':db(peak),'rms_dbfs':db(level),
            'max_dc':round(float(dc),7),'loop':loop,
            'seam_delta_dbfs':db(jump),'sample_delta_99_5_percentile_dbfs':db(np.quantile(np.abs(delta),.995)),
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    if y.shape[1]==2:
        result['stereo_correlation']=round(float(np.corrcoef(y.T)[0,1]),4)
        result['mono_fold_dbfs']=db(rms(y.mean(axis=1)))
        assert db(rms(y.mean(axis=1)))>db(level)-3.
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true',help='Check the existing masters and compare SHA-256 to the released manifest.')
    parser.add_argument('--output',type=Path,default=OUTPUT,help='Optional output folder for an independent rebuild.')
    opts=parser.parse_args()
    masters=[('Night',80,music,-20.5),('Street',37,street,-20.0),
             ('Hum',11,hum,-22.0),('Chime',1.7,chime,-22.0)]
    report=[]
    if not opts.verify:
        opts.output.mkdir(parents=True,exist_ok=True)
    for i,(name,secs,synth,level) in enumerate(masters):
        path=opts.output/(name+'.wav')
        if not opts.verify:
            rng=np.random.default_rng([45644,45645,45647,45648][i])
            write(path,synth(rng),level,rng)
        info=inspect(path,secs)
        print(json.dumps(info,ensure_ascii=False),flush=True)
        report.append(info)
    if opts.verify:
        previous=json.loads(REPORT.read_text())
        assert [r['sha256'] for r in report]==[r['sha256'] for r in previous['audio']]
    elif opts.output==OUTPUT:
        REPORT.write_text(json.dumps({'audio':report,
                                      'tested':'PCM file metrics and wrap step vs in-loop differences; no Unity playback or headset test.'},indent=2)+'\n')
if __name__=='__main__':main()
