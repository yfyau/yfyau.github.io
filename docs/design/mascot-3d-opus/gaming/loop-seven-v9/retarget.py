"""Retarget the approved splines in shoulder space, in bridge units."""
import json, subprocess
from pathlib import Path
import numpy as np
import partner as p
out=Path(__file__).resolve().parent
size=.858
N=212
F=np.arange(N+1)
hits=[26,42,58,95,114,136,167]
sample=json.loads(subprocess.check_output(['node','-e',"""
const m=require('./motion.js')
console.log(JSON.stringify(Array.from({length:213},(_,i)=>m.attacker(i/20))))
"""],cwd=out))
def channel(k):return np.array([v['q'][k] for v in sample])
def smooth(x):
    u=np.clip(x,0,1)
    return u*u*(3-2*u)
def window(a,b,c,d):
    return smooth((F-a)/(b-a))*smooth((d-F)/(d-c))
def unit(a):return a/np.linalg.norm(a,axis=-1,keepdims=True)
def dot(a,b):return (a*b).sum(-1)
def vec(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)
lean=channel('lean')
yaw=channel('twist')
# The torso leans in the rotated shoulder frame.
spine=np.array([p.rot(p.Z,y)@p.rot(p.Y,-l) for y,l in zip(yaw,lean)])
S=spine[:,:,2]*(1.86*.9*size)
p.SHOULDERS=([0,-.625,.90],[0,.625,.90])
sockets=np.array(p.SHOULDERS)*[1,1,1.86]*size@spine.transpose(0,2,1)
pole=np.array([[.35,-.8,-.7],[.35,.8,-.7]])
def ik(H,u):
    grip=H[...,None,:]+np.array(p.GRIPS)[:,None]*size*u[...,None,:]
    shoulder=sockets.reshape((len(F),)+(1,)*(H.ndim-2)+(2,3))
    v=grip-shoulder
    d=np.linalg.norm(v,axis=-1)
    n=unit(v)
    a=((p.UPPER**2-p.LOWER**2)*size**2+d*d)/(2*d)
    e=np.sqrt(np.maximum(0,(p.UPPER*size)**2-a*a))
    elbow=shoulder+a[...,None]*n+e[...,None]*unit(pole-n*dot(n,pole)[...,None])
    wrist=np.degrees(np.arccos(np.clip(dot(unit(grip-elbow),u[...,None,:]),-1,1)))
    return d,wrist,elbow
a,t,th=np.radians([channel(k) for k in ('a','tau','th')])

a+=np.radians(5*window(108,114,115,121))
u=vec(-np.cos(a),-np.sin(a)*np.sin(t),np.sin(a)*np.cos(t))
edge=vec(-np.sin(a),np.cos(a)*np.sin(t),-np.cos(a)*np.cos(t))
# Turn the edge for the rising horizontal sweep and recover it on the next lift.
roll=np.pi*window(63,76,95,106)
edge=edge*np.cos(roll[:,None])+np.cross(u,edge)*np.sin(roll[:,None])
axes=np.stack([np.cross(u,edge),u,edge],axis=2)
r=channel('r')*.036
nominal=S+vec(-r*np.cos(th),-.036*channel('w'),r*np.sin(th))-.15*u
base=vec(3.65+.033*channel('hx'),-3.55,.026*channel('hy'))
def solve(start):
    # Continuous corrections in hand space, with a bounded coordinate neighbourhood.
    h=start.copy()
    offsets=np.array(np.meshgrid(*([np.arange(-2,3)]*3))).reshape(3,-1).T
    for step in [.18,.14,.10,.08,.06,.04,.025,.015,.01,.006,.003,.002,.002,.002,.001,.001,.001,.001]:
        opt=h[:,None,:]+offsets*step
        d,w,_=ik(opt,u[:,None,:])
        error=np.maximum(24.6-w,0)+np.maximum(w-121.4,0)
        violation=np.maximum(d-2.20,0)+np.maximum(.15-d,0)
        cost=(error**2+10000*violation**2).sum(-1)
        cost+=dot(opt-start[:,None],opt-start[:,None])
        for adj in [-1,1]:
            target=np.roll(h-start,adj,axis=0)[:,None,:]+start[:,None,:]
            cost+=1.5*dot(opt-target,opt-target)
        h=opt[F,cost.argmin(1)]
    d,w,e=ik(h,u)
    print('reach',d.max(),'wrists',w.min(),w.max(),'corrections',np.linalg.norm(h-start,axis=1).max())
    assert d.max()<size*2.59 and w.min()>24 and w.max()<122
    return h,e
nominal+=vec(-.38*window(53,57,58,63)-.5*window(127,134,138,142),
             -.45*window(127,133,138,142),
              .31*window(85,90,92,96)+.54*window(108,114,115,122))
# Shift the waist away from the pommel at the end of the sweep.
waist=.32*window(89,95,96,101)+.37*window(108,114,138,143)+.13*window(110,114,116,121)+.24*window(128,133,138,142)
base[:,0]+=waist
base[:,2]+=.41*window(86,90,92,95)
nominal[:,0]-=waist
H,E=solve(nominal)
# Back the pelvis away from the two tight folds without moving the grip.
retreat=-.18*window(96,100,100,105)+.21*window(87,89,96,100)+.345*window(127,134,138,142)
H[:,0]-=retreat
base[:,0]+=retreat
lateral=.10*window(87,89,95,98)
H[:,1]-=lateral
base[:,1]+=lateral
rise=.18*window(74,86,91,105)-.41*window(86,90,92,95)
base[:,2]+=rise
H[:,2]-=rise
spine=np.array([p.rot(p.Z,y)@p.rot(p.Y,-l) for y,l in zip(yaw,lean)])
sockets=np.array(p.SHOULDERS)*[1,1,1.86]*size@spine.transpose(0,2,1)
dist,_,E=ik(H,u)
assert dist.max()<size*2.59
def elbows():
    phi=np.radians(np.arange(-178,181,2))
    for i,g in enumerate(p.GRIPS):
        grip=H+size*g*u
        n=unit(grip-sockets[:,i])
        center=sockets[:,i]+n*dot(E[:,i]-sockets[:,i],n)[:,None]
        radius=E[:,i]-center
        candidates=center[:,None]+radius[:,None]*np.cos(phi[:,None])+np.cross(n,radius)[:,None]*np.sin(phi[:,None])
        wrist=np.degrees(np.arccos(np.clip(dot(unit(grip[:,None]-candidates),u[:,None]),-1,1)))
        cost=phi**2+1e8*((wrist<24.1)|(wrist>121.9))
        upper=candidates-sockets[:,i,None]
        U=unit(upper@spine)
        L=unit((grip[:,None]-candidates)@spine)
        valid=(wrist>=24.05)&(wrist<=121.95)
        for t in np.linspace(.32,1,18):
            pt=(sockets[:,i,None]+t*upper)@spine
            z=pt[:,:,2]
            rx=np.interp(z/1.596,[-.2,.04,.42,.81,.946,1],[.36,.396,.47,.583,.568,.395])*.858*.69
            ry=np.interp(z/1.596,[-.2,.04,.42,.81,.946,1],[.46,.49,.574,.76,.76,.50])*.858*.69
            d=(pt[:,:,0]/(rx+.076))**2+(pt[:,:,1]/(ry+.076))**2
            valid&=(d>=1)|(z>1.596)|(z<-.319)
            cost+=10*np.maximum(1.32-d,0)**2
        cost+=30*np.maximum(0,upper[:,:,2]+.15)**2
        cost+=300*window(127,132,138,142)[:,None]*np.maximum(upper[:,:,2]+.58,0)**2
        for t in np.linspace(0,1,13):
            pt=(candidates*(1-t)+grip[:,None]*t)@spine
            pt[:,:,2]-=np.clip(pt[:,:,2],0,1.5)
            clearance=np.linalg.norm(pt,axis=2)-(.321+.25-.12*t**3)
            cost+=np.maximum(0,-clearance)**2*1e5
            cost+=window(84,87,98,101)[:,None]*np.maximum(0,.046-clearance)**2*1e6
        # Keep bracers off the heel of the blade.
        if i==1:
            for t in [.15,.25,.35,.5,.65,.85,1.]:
                rel=(candidates-grip[:,None])*t
                near=rel-u[:,None]*np.maximum(dot(rel,u[:,None]),.23)[:,:,None]
                cost+=1e6*np.maximum(.30-np.linalg.norm(near,axis=2),0)**2
        # Continuity costs are in physical space, including pole singularities.
        cost[0,phi!=0]=np.inf
        cost[-1,phi!=0]=np.inf
        cost[~valid]=np.inf
        print("no candidate",i,F[~valid.any(1)])
        prev=[]
        wr=unit(np.cross(grip[:,None]-candidates,u[:,None]))
        for j in range(1,N+1):
            delta=candidates[j-1,:,None]-candidates[j,None]
            step=wr[j-1]@wr[j].T
            score=cost[j-1,:,None]+80*dot(delta,delta)+80*(1-step)+1e10*(step<.58)
            limit=np.cos(np.radians(34.95))
            score[(U[j-1]@U[j].T<limit)|(L[j-1]@L[j].T<limit)]=np.inf
            prev.append(score.argmin(0))
            cost[j]+=score.min(0)
            assert np.isfinite(cost[j]).any(),("no continuous swivel",i,j)
        k=cost[-1].argmin()
        for j in reversed(range(N+1)):
            E[j,i]=candidates[j,k]
            if j:k=prev[j-1][k]
elbows()
tip=H+size*(4.31*u-.477*edge)
def feet():
    result=[]
    for side in [-1,1]:
        target=base.copy()
        target[:,0]-=(.79-.4*window(83,88,93,99))*side
        target[:,1]+=.34*side
        target[:,2]=.145*size-.085
        foot=target.copy()
        i=0
        while i<N:
            if 155<=i<166:
                foot[i+1]=target[i+1]
                foot[i+1,2]+=.65*np.sin(np.pi*(i+1-155)/11)
                i+=1
            elif np.linalg.norm(target[i+1,:2]-foot[i,:2])>(.33 if side>0 else .42) or (i>=N-5 and np.linalg.norm(foot[i]-target[0])>.005):
                j=min(i+4,N)
                if i<155:j=min(j,155)
                for k in range(i+1,j+1):
                    q=(k-i)/(j-i)
                    foot[k]=foot[i]+(target[j if j<N-2 else 0]-foot[i])*smooth(q)
                    foot[k,2]+=.16*np.sin(q*np.pi)
                i=j
            else:
                foot[i+1]=foot[i]
                i+=1
        result.append(foot)
    return np.array(result)
def pose(f,feet,send,scale):
    p.stance[f]=(np.zeros(3),spine[f],lean[f],yaw[f])
    p.footwork=lambda _:[(*((feet[i,f]-base[f])/size-[0,0,.06]),0,28 if not i else 18) for i in (0,1)]
    W=np.eye(4)
    W[:3,:3]=axes[f]
    W[:3,3]=H[f]/size
    original=p.chain
    def bend(a,b,l1,l2,v):
        if l1==p.UPPER:
            i=int(a@sockets[f,1]>a@sockets[f,0])
            return E[f,i]/size
        return original(a,b,l1,l2,v+[0,-1.1*window(94,99,101,106)[f],0])
    p.chain=bend
    try:p.pose_partner(f,W,send,scale)
    finally:p.chain=original
