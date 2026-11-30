"""Advect vorticity and a thermal tracer in a local, periodic disk chart.
Usage: python3 disk_flow.py disk-flow.bin (requires NumPy).
The chart is (azimuth, log radius). Its radial guard band is outside the emitting disk.
This is a visual fluid model, not a GRMHD solver.
"""
import sys
import numpy as np

W,H,FRAMES,BLEND=1536,384,216,36
rng=np.random.default_rng(68102)
yy,xx=np.indices((H,W),dtype=np.float32)
ky=(np.fft.fftfreq(H)*2*np.pi).astype('f')[:,None]
kx=(np.fft.rfftfreq(W)*2*np.pi).astype('f')[None,:]
k2=kx*kx+ky*ky
inverse=1/np.maximum(k2,1.e-8); inverse[0,0]=0
radius=5.5*np.exp(((yy+.5)/H-.075)/.85*np.log(25/5.5))
# Mean orbital velocity, in chart cells per step.
mean_speed=(W/(2*np.pi))*1.134/(radius**1.5+.94)

def smooth_noise(sx,sy):
    a=np.fft.rfft2(rng.normal(size=(H,W)).astype('f'))
    b=np.fft.irfft2(a*np.exp(-.5*((kx*sx)**2+(ky*sy)**2)),s=(H,W)).astype('f')
    return (b-b.mean())/b.std()

def lookup(x,y):
    base_x=np.floor(x);base_y=np.floor(y)
    a=base_x.astype('i')%W;b=base_y.astype('i')%H
    c=(a+1)%W;d=(b+1)%H
    return (b*W+a,b*W+c,d*W+a,d*W+c,x-base_x,y-base_y)

def advect(pic,table):
    a,b,c,d,u,v=table; flat=pic.ravel()
    top=flat[a]+u*(flat[b]-flat[a]); bottom=flat[c]+u*(flat[d]-flat[c])
    return top+v*(bottom-top)

def normalized(pic): return (pic-pic.mean())/(pic.std()+1.e-6)

vorticity=.20*smooth_noise(19,12)+.085*smooth_noise(8,5)
dye=.58*smooth_noise(23,7)+.33*smooth_noise(7,3)+.13*smooth_noise(2,1.25)
base=smooth_noise(21,9)
small=smooth_noise(8,4)
fine=smooth_noise(2.5,1.3)
micro=.57*smooth_noise(11,6)+.31*smooth_noise(4,2.5)+.12*smooth_noise(1.5,1)
force=smooth_noise(18,11)
# Unsharp BFECC transport preserves thin folds in the tracer at the native chart resolution.
with open(sys.argv[1],'wb') as out:
    np.array([W,H,FRAMES,BLEND],dtype='<u4').tofile(out)
    for frame in range(-76,FRAMES+BLEND):
        spec=np.fft.rfft2(vorticity)*inverse
        vx=np.fft.irfft2(1j*ky*spec,s=(H,W)).astype('f')
        vy=np.fft.irfft2(-1j*kx*spec,s=(H,W)).astype('f')
        vx=np.clip(vx,-4.4,4.4)+mean_speed; vy=np.clip(vy,-3.7,3.7)
        back=lookup(xx-vx,yy-vy); fwd=lookup(xx+vx,yy+vy)
        pred=advect(dye,back)
        corrected=dye+.5*(dye-advect(pred,fwd))
        donors=[dye.ravel()[k] for k in back[:4]]
        dye=np.clip(advect(corrected,back),np.minimum.reduce(donors),np.maximum.reduce(donors))
        if frame%32==0:
            force=smooth_noise(18,11)+.30*smooth_noise(7,6)
        vorticity=advect(vorticity,back)*.992+.0055*force
        # Stochastic heat injection and radiative cooling of the passive scalar.
        dye=.989*dye+.012*np.roll(base,frame*2,axis=1)+.005*np.roll(small,frame,axis=1)+.0035*np.roll(fine,2*frame,axis=1)
        if frame>=0:
            T=np.clip(normalized(dye),-2.6,2.6)
            dx=np.roll(T,-1,axis=1)-np.roll(T,1,axis=1)
            dy=np.roll(T,-1,axis=0)-np.roll(T,1,axis=0)
            fold=1-np.exp(-(.85*np.sqrt(dx*dx+dy*dy)+.14*np.abs(normalized(vorticity))))
            # Sub-cell emissivity variations, carried by mean rotation and folded by the resolved tracer.
            wisp=advect(micro,lookup(xx-mean_speed*(frame+76)+18*T,yy+9*T+4*fold))
            data=np.stack((np.clip(.50+.17*T+.060*wisp,0,1),fold),axis=-1)
            (data*255+.5).astype('u1').tofile(out)
        if frame%36==0: print('gas step',frame,flush=True)
