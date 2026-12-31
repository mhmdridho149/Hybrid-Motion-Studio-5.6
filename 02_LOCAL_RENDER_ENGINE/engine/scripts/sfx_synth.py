"""Generate a compact original SFX library using Python standard library only."""
from pathlib import Path
import math, random, wave, struct, argparse
SR=48000; OUT=Path(__file__).resolve().parent.parent/'assets'/'sfx'
def write(name,fn,duration,seed=7):
    rnd=random.Random(seed); n=int(SR*duration); p=OUT/f'{name}.wav'; p.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(p),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR)
        block=[]
        for i in range(n):
            t=i/SR; x=max(-1,min(1,fn(t,duration,rnd)))
            block.append(struct.pack('<h',int(x*26000)))
            if len(block)>=8192: w.writeframes(b''.join(block));block=[]
        if block:w.writeframes(b''.join(block))
    return p

def _whoosh_dalam():
    lalu=[0.0]
    def fn(t,d,r):
        lalu[0]+=((r.random()*2-1)-lalu[0])*(.012+.05*math.sin(math.pi*t/d)**2)
        env=math.sin(math.pi*t/d)**1.6
        return (lalu[0]*2.4+math.sin(2*math.pi*(120-45*t/d)*t)*.22)*env
    return fn

def baru_56():
    """SFX tambahan 5.6 (riser_soft, whoosh_deep, chime_rise)."""
    write('riser_soft',lambda t,d,r:((r.random()*2-1)*.14+math.sin(2*math.pi*(220+260*t/d)*t)*.30+math.sin(2*math.pi*(330+390*t/d)*t)*.14)*(t/d)**2*min(1,(d-t)/.08),0.9,12)
    write('whoosh_deep',_whoosh_dalam(),0.75,13)
    write('chime_rise',lambda t,d,r:sum(math.sin(2*math.pi*f*(t-i*.13))*math.exp(-(t-i*.13)*3.6)*.2 for i,f in enumerate((523,659,784,1046)) if t>=i*.13),1.3,14)

def generate():
    baru_56()
    write('whoosh_soft',lambda t,d,r:(r.random()*2-1)*math.sin(math.pi*t/d)**1.8*.32,0.8,1)
    write('pop_card',lambda t,d,r:(math.sin(2*math.pi*(680-380*t/d)*t)*math.exp(-t*20))*.75,0.22,2)
    write('type_click',lambda t,d,r:((r.random()*2-1)*.32+math.sin(2*math.pi*170*t)*.4)*math.exp(-t*65),0.065,3)
    write('impact_low',lambda t,d,r:(math.sin(2*math.pi*(85-38*t/d)*t)*math.exp(-t*6))*.8,0.75,4)
    write('wisdom_chime',lambda t,d,r:sum((math.sin(2*math.pi*f*t)*math.exp(-t*(4+i*.45))*a for i,(f,a) in enumerate(((523,.35),(659,.24),(784,.17),(1046,.1)))),0.0),1.3,5)
    write('shimmer',lambda t,d,r:sum(math.sin(2*math.pi*f*t+math.sin(t*3+i)*.4)*math.exp(-t*2.1)*.12 for i,f in enumerate((880,1174,1568,1976))),1.1,6)
    write('ambient_room_tone',lambda t,d,r:(r.random()*2-1)*.008+math.sin(2*math.pi*58*t)*.004,4.0,7)
    write('rising_sparks',lambda t,d,r:(r.random()*2-1)*math.sin(math.pi*t/d)**1.2*.24+math.sin(2*math.pi*(420+900*t/d)*t)*math.exp(-((t/d-.75)*5)**2)*.15,0.65,8)
    write('paper_tear',lambda t,d,r:(r.random()*2-1)*.22*math.exp(-((t/d-.25)*2.2)**2)+math.sin(2*math.pi*(170+80*r.random())*t)*.08*math.exp(-t*2.8),0.52,9)
    write('counter_tick',lambda t,d,r:(math.sin(2*math.pi*1050*t)*.45+math.sin(2*math.pi*1450*t)*.2)*math.exp(-t*48),0.11,10)
    write('whoosh_fast',lambda t,d,r:(r.random()*2-1)*math.sin(math.pi*t/d)**1.5*.30,0.42,11)
    print('SFX dibuat:',', '.join(p.name for p in OUT.glob('*.wav')))
if __name__=='__main__': generate()
