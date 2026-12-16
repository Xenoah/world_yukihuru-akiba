"""Create a 50 s dry stereo audition from the six released mono PCM masters.

Usage: python -B tools/listen.py OUTPUT.wav
Only Python's standard library is needed. The source files are never replaced.
"""
from array import array
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import wave

ROOT=Path(__file__).resolve().parents[1]
AUDIO=ROOT/'Unity'/'Assets'/'City'/'Audio'
SR=32000
SECTIONS=(('Maid',28.8),('PC',18.),('Discount',15.),('Parts',20.))

def excerpt(name,begin,duration,hashes):
    src=AUDIO/(name+'.wav')
    if hashlib.sha256(src.read_bytes()).hexdigest()!=hashes[src.name]:
        raise ValueError('Unexpected master '+src.name)
    with wave.open(str(src),'rb') as f:
        assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(SR,1,2)
        f.setpos(round(begin*SR))
        x=array('h',f.readframes(round(duration*SR)))
        assert len(x)==round(duration*SR)
        if sys.byteorder!='little':x.byteswap()
        return x

def edge(i,n):
    # Eighty milliseconds in, 190 ms out; half cosine avoids clicks.
    u=min(1.,i/(.08*SR),(n-1-i)/(.19*SR))
    return .5-.5*math.cos(math.pi*u)

def render(dst):
    hashes={r['file']:r['sha256'] for r in json.loads((ROOT/'docs/SOUND6.json').read_bytes())['audio']}
    data=array('h')
    for name,begin in SECTIONS:
        x=excerpt(name,begin,5,hashes)
        for i,v in enumerate(x):
            y=round(v*edge(i,len(x))*.77)
            data.append(y)
            data.append(y)
    rail=excerpt('Rail',22,30,hashes)
    canopy=excerpt('Platform',22,30,hashes)
    for i,(r,c) in enumerate(zip(rail,canopy)):
        t=22+i/SR
        # Keep both stems audible for comparison. Pan by longitudinal position.
        dx=.4375*(max(0,t-44)**2-max(0,36-t)**2)
        pan=.62*dx/math.hypot(14.,dx)
        a=edge(i,len(rail))
        for side in (-1,1):
            data.append(round(a*(r*.86*math.sqrt(1+side*pan)+c*.57)))
    assert len(data)==SR*2*50
    peak=max(abs(min(data)),max(data))
    assert peak<32000
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.suffix.lower()!='.wav' or AUDIO.resolve() in dst.resolve().parents:
        raise ValueError('Use a new WAV destination outside the production Audio folder')
    if sys.byteorder!='little':data.byteswap()
    with wave.open(str(dst),'wb') as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.tobytes())
    with wave.open(str(dst),'rb') as f:
        assert f.getnframes()==SR*50 and f.readframes(SR*50)==data.tobytes()
    print(dst.name,dst.stat().st_size,hashlib.sha256(dst.read_bytes()).hexdigest(),
          'PCM peak',round(20*math.log10(peak/32768),3),'dBFS')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    render(cli.parse_args().output)
