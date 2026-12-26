"""Synthesize seamless environmental effects from original noise and test signals."""
from pathlib import Path
import wave
import numpy as np
from scipy.signal import butter,sosfilt

out=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Sound'
out.mkdir(exist_ok=True)
rng=np.random.default_rng(8849)
rate=24000
def noise(t,lo,hi):
    signal=sosfilt(butter(3,[lo,hi],btype='bandpass',fs=rate,output='sos'),rng.standard_normal(len(t)))
    return signal/np.std(signal)
def write(name,a):
    assert np.isfinite(a).all()
    a=a/np.max(np.abs(a))*.78
    with wave.open(str(out/(name+'.wav')),'wb') as stream:
        stream.setparams((1,2,rate,0,'NONE','not compressed'))
        stream.writeframes(np.int16(32767*a).tobytes())
def loop(name,a):
    fade=rate
    amp=np.linspace(0,np.pi/2,fade)
    a[:fade]=a[:fade]*np.sin(amp)+a[-fade:]*np.cos(amp)
    write(name,a[:-fade])
t=np.arange(rate*13)/rate
gust=.54+.22*np.sin(1.71*t)+.21*np.sin(.705*t+.4)
loop('Ridge',noise(t,75,385)*gust+.13*noise(t,500,2300)*gust**2)
loop('Meadow',noise(t,165,481)*gust*.45+.34*noise(t,1500,4100)*gust**2)
loop('Falls',noise(t,102,680)*.66+noise(t,845,6900)*(.26+.12*gust))
loop('Lake',noise(t,140,620)*(.34+.21*np.sin(3.6*t))+.41*noise(t,1400,3400)*gust**4)
ice=noise(t,87,260)*gust*.43
for start in [.53,2.98,6.8,8.12,10.91]:
    u=np.maximum(0,t-start)
    ice+=np.sin(2*np.pi*(1100*u+3100*u*u))*np.exp(-34*u)*1.7
loop('Ice',ice)
t=np.arange(rate)/rate
for name,freqs in [('Radio',[760,1180]),('Broken',[760]),('Align',[1550])]:
    a=np.zeros_like(t)
    for i,f in enumerate(freqs):
        u=np.maximum(0,t-.04-i*.27)
        a+=np.sin(2*np.pi*f*u)*np.sin(np.pi*np.minimum(1,u/.145))**2
    write(name,a)
print('8 original effects. Mono, 24 kHz PCM.')

