# the evening sky: Belfast Sunset (Poly Haven, CC0), its glow lifted above the roofs and turned to the sun of the square
import cv2, numpy as np, math
import os; HOME = os.path.expanduser('~').replace('\\', '/')
s=cv2.imread(HOME + '/.runo/ref/bt/t/belfast_4k.hdr',cv2.IMREAD_UNCHANGED)[...,::-1]; h,w=s.shape[:2]; W,H=4096,2048
y,x=np.mgrid[0:H,0:W].astype(np.float32); th=2*math.pi*(x+.5)/W-math.pi; el=math.pi*(.5-(y+.5)/H); dx,dy=-np.cos(th),np.sin(th); az=np.arctan2(dy,dx)
sun=np.array([.2556,.8913,.3746]); sun/=np.linalg.norm(sun); rot=2.4827693-math.atan2(.8913,.2556)
e=np.degrees(el); e2=np.where(e>0,np.maximum(.35,e*.80-9*np.exp(-e/28)),e); e2=np.where(e>0,np.minimum(e2,e),e)
a2=az+rot; u=(np.arctan2(np.sin(a2),-np.cos(a2))+math.pi)/(2*math.pi)*w-.5; v=(.5-np.radians(e2)/math.pi)*h-.5
o=cv2.remap(s,u.astype(np.float32),v.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
ce=np.cos(el); d=np.stack([dx*ce,dy*ce,np.sin(el)],-1)@sun; ang=np.degrees(np.arccos(np.clip(d,-1,1)))
o=np.minimum(o,14); lum=o.mean(-1,keepdims=True); o=lum+(o-lum)*1.25
glow=np.exp(-(ang/9)**1.1)*3.2+np.exp(-(ang/30)**1.2)*.55; o=o*(1+.0*ang[...,None])+glow[...,None]*np.array([1.,.62,.3])
haze=np.exp(-np.maximum(e,0)/9)[...,None]*.5; o=o*(1-haze)+haze*(np.array([.42,.30,.24])+np.exp(-(ang/38)**1.3)[...,None]*np.array([1.5,.86,.42]))
o[e<-1]=np.array([.10,.075,.06]); cv2.imwrite('art/sky.hdr',o[...,::-1].astype(np.float32)); t=1-np.exp(-o*1.1); cv2.imwrite('p_sky.jpg',cv2.resize((np.clip(t,0,1)**(1/2.2)*255)[...,::-1].astype(np.uint8),(1200,600)))
print(o.max(),o.mean())
