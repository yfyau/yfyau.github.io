"""Seven parries. Centred, locked two-hand grip with analytic elbow poles."""
import json, os, sys, math
import numpy as np
from mathutils import Matrix, Quaternion

ROOT = os.path.dirname(os.path.abspath(__file__))
STILLS = os.path.join(ROOT, '..', 'poses-v2')
sys.path.insert(0, STILLS)
sys.dont_write_bytecode = True
import poses_solve as ps
from poses_solve import V, S, bb, ap, nrm, rot, X, Z
import bee_rig
Y = S.Y
AX={'L':1,'R':-1}
VIEW=dict(cam=(.4971,5.,1.29,2.28,13.75))
V.view(VIEW)
CAM,RIGHT,UP,FWD=S.CAM,S.RIGHT,S.UP,S.FWD
HITS=(12,20,29,36,42,48,57)
RISE=(37,24,36,22,35,24,40)
YAW=(7,-6,6,-8,5,-6,9)
FLOOR=-.085
SKID=.265
L1,L2=np.linalg.norm(bb.EL-bb.SH),np.linalg.norm(bb.WR-bb.EL)
# Approved left palm against the honeycomb guard. Opposite palm faces inward.
PALM=rot(Y,-8.2157)@np.diag([-1.,-1.,1.])
def lerp(a,b,t):
    return (1-t)*np.array(a)+t*np.array(b)

def smooth(t):
    u=min(1,max(0,t))
    return u*u*(3-2*u)

def mirror(sd):
    return np.array([AX[sd],1,1])

def unit(v):
    return v/max(1e-12,math.sqrt(v@v))


def spin(v):
    return rot(v,math.degrees(math.sqrt(v@v)))


def joint(sd,u,v,R,tw):
    # Transport the hand frame down the chain. Split twist evenly over wrist and elbow.
    m=mirror(sd)
    rest1,rest2=nrm((bb.EL-bb.SH)*m),nrm((bb.WR-bb.EL)*m)
    F=rot(v,-tw*.5)@S.swing_to(R@rest2,v)@R
    U=rot(u,-tw*.5)@S.swing_to(F@rest1,u)@F
    return U,F,R


def arm(sd,u,v,R,tw):
    sh=bb.SH*mirror(sd)
    el=sh+u*L1
    wr=el+v*L2
    g=wr+R@((S.BAR-bb.WR)*mirror(sd))
    return dict(sh=sh,el=el,wr=wr,gr=g,u=u,v=v,R=R,twist=tw,reach=np.linalg.norm(wr-sh))


def ik(sd,g,R,pole,tw):
    m=mirror(sd)
    wr=g-R@((S.BAR-bb.WR)*m)
    sh=bb.SH*m
    D=np.linalg.norm(wr-sh)
    ax=unit(wr-sh)
    cos=min(1,(L1*L1+D*D-L2*L2)/(2*D*L1))
    u=cos*ax+math.sqrt(max(0,1-cos*cos))*unit(pole-ax*(pole@ax))
    result=arm(sd,u,unit(wr-sh-L1*u),R,tw)
    result['reach']=D
    return result



def blade_fit(x,swivel):
    """Blade centre, altitude and azimuth in chest coordinates. Degrees throughout."""
    center=x[:3]
    d=rot(Z,x[4])@rot(Y,-x[3])@X
    W=np.eye(4)
    W[:3,:3]=rot(d,x[5])@S.hilt_frame(d,-Z)
    W[:3,3]=center
    A={}
    for i,(sd,s) in enumerate(AX.items()):
        frame=PALM if i==0 else rot(Y,swivel)@np.diag([1.,-1.,-1.])
        R=W[:3,:3]@frame
        pole=rot(Y,s*x[6+i])@(X*s)
        A[sd]=ik(sd,center+s*.525*d,R,pole,(-18,14)[i])
    return W,A

def stance(yaw=0,drop=0,skid=0,lean=0,nod=0):
    q=dict(hip=[-.025+skid,0,-.33-drop],hip_r=[19,3,-yaw*.63],
           chest_r=[22+yaw*.71,13+lean,13-yaw*.08],head_r=[-14-yaw*.40,-14.4-.73*lean+nod,-10.1+yaw*.08])
    return (q,*S.body(q))

def projected(W):
    start,end=S.screen(ap(W,[[0,.88,0],[0,1.28,0]]))
    return math.degrees(math.atan2(start[1]-end[1],end[0]-start[0]))

def curve(f,*keys):
    return float(np.interp(f,*zip(*keys)))

def impulse(f):
    """Anticipation, catch and immediate two-to-three degree return."""
    for i,k in enumerate(HITS):
        d=f-k
        if -2<=d<=3 and i!=6:
            return i,(-.23,.30,1.,1-2.45/abs(RISE[i]-30),.16,0.)[d+2]
    return 6,curve(f,(53,0),(54,-.28),(55,-.17),(56,.23),(57,1),(58,.79),(59,.77),(60,.51),(62,-.16),(65,0))

def step(f,sd):
    a,b=(62,66) if sd=='L' else (67,71)
    slip=smooth((f-57)/4)
    phase=max(0,min((f-a)/(b-a),1))
    return SKID*(smooth(phase)-slip),.097*math.sin(phase*math.pi)

def timing(f):
    i,t=impulse(f)
    yaw=YAW[i]*t
    ang=30+(RISE[i]-30)*t
    weight=curve(f,(53,0),(55,-.05),(56,.04),(57,.5),(58,.86),(59,1),(61,.92),(66,.35),(71,0))
    settle=math.exp(-((f-73)/2.6)**2) if 65<f<80 else 0
    skid=SKID*(.46*smooth((f-62)/4)+.54*smooth((f-67)/4)-smooth((f-57)/4))
    wave=math.sin(math.pi*f/20)**2
    drop=.020*abs(t)-.008*(ang-30)+.105*weight+.033*settle+.013*wave
    lean=2.6*weight+.6*wave
    return ang-settle,yaw,drop,skid,lean,settle*4.5

def action(f,params):
    ang,yaw,drop,skid,lean,nod=timing(f)
    q,H,C,M=stance(yaw,drop,skid,lean,nod)
    legs={}
    for sd,sign in AX.items():
        shift,lift=step(f,sd)
        foot=np.array([.78 if sd=='L' else -.79,-.015 if sd=='L' else .03])
        hip=ap(H,[sign*bb.LX,0,.86])
        q['step'+sd]=foot+[shift,0]-hip[:2]
        q['lift'+sd]=lift
        q['toe'+sd]=46 if sd=='L' else -32
        q['pitch'+sd]=0.
    for sd in AX:
        legs[sd]=ps.leg(sd,H,q)
        assert legs[sd]['reach']<.998, (f,sd,legs[sd]['reach'])
    lo,mid,hi=params['poses']
    x=lerp(mid,hi,(ang-30)/10) if ang>=30 else lerp(mid,lo,(30-ang)/8)
    W,A=blade_fit(x,params['swivel'])
    return q,H,C,M,legs,C@W,A
