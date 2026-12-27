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
# A narrower camera gate preserves vertical projection, blade length and pose.
WIDTH,HEIGHT=754,480
GATE_LEFT=16
SHIFT=(GATE_LEFT+WIDTH/2-432)/WIDTH
RES=np.array([WIDTH,HEIGHT])
VIEW=dict(cam=(.4971,5.,3.77,3.45,22.71))
V.view(VIEW)
S.LENS*=864/WIDTH
square_screen=S.screen
def screen(points):
    return .5+(square_screen(points)-.5)*[1.,WIDTH/HEIGHT]-[SHIFT,0]
S.screen=screen
CAM,RIGHT,UP,FWD=S.CAM,S.RIGHT,S.UP,S.FWD
HITS=(12,20,29,36,42,48,57)
RISE=(38,23,36,29,39,21,40)
PREP=(15,4,12,8,17,3,3)
REST=27.
SPACE=0.96
GUARD=SPACE/2+.342
BUTT=-SPACE/2-.283
EDGE=4.20
TIP=GUARD+EDGE
BEE_FIT=[-.04728,-1.09476,2.29009,28.53286,4.73587,-25.68408,5.74834,3.04992]
SWIVEL=43.59713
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
        A[sd]=ik(sd,center+s*SPACE*.5*d,R,pole,(-18,14)[i])
    return W,A

def pose_base(ang,yaw,drop,skid=0,lean=0,nod=0):
    q=dict(hip=[-.025+skid,0,-.33-drop],hip_r=[17,3,.37*(27-ang)])
    H=S.about(S.ypr(q['hip_r']),S.HIP,q['hip'])
    W,A=blade_fit(BEE_FIT,SWIVEL)
    tilt=45-ang
    for i in range(4):
        C=S.about(rot(Z,yaw)@rot(Y,tilt)@rot(X,lean),S.CHEST,ap(H,S.CHEST)-S.CHEST)
        tilt+=.89*(projected(C@W)-ang)
    gaze=curve(ang,(2,-9),(12,-6),(21,2),(30,10),(43,15))
    M=C@S.about(rot(Z,-7)@rot(X,-17.71-.57*nod-.66*max(0,lean-27)/3)@rot(Y,-6.2)@rot(Z,gaze),S.NECK)
    return q,H,C,M,C@W,A


def projected(W):
    start,end=RES*S.screen(ap(W,[[0,.88,0],[0,1.28,0]]))
    return math.degrees(math.atan2(start[1]-end[1],end[0]-start[0]))

def curve(f,*keys):
    return float(np.interp(f,*zip(*keys)))

def impulse(f):
    # Six fast catches, one loaded catch. Cloth responds two frames late.
    for i,k in enumerate(HITS):
        age=f-k
        if -2<=age<=3 and i<6:
            return i,(-.30,.04,1.,.72,-.15,0.)[age+2]
    return 6,curve(f,(54,0),(55,-.5),(56,.10),(57,1.4),(58,1.24),(59,.56),(60,-.4),(63,0))

def step(f,sd):
    a,b=(62,66) if sd=='L' else (67,71)
    slip=smooth((f-57)/4)
    phase=max(0,min((f-a)/(b-a),1))
    return SKID*(smooth(phase)-slip),.097*math.sin(phase*math.pi)

def timing(f):
    i,t=impulse(f)
    age=f-HITS[i]
    if i<6:
        aim=(PREP[i],PREP[i]+.39*(RISE[i]-PREP[i]),RISE[i],RISE[i]+3.1,RISE[i]-8.,REST)[age+2]
    else:
        aim=curve(f,(53,REST),(54,15),(55,PREP[i]),(56,15),(57,RISE[i]),(58,43.1),
                  (59,33),(60,21),(61,17),(62,14),(65,REST))
    weight=curve(f,(54,0),(56,.14),(57,.36),(58,.68),(59,1),(61,.88),(66,.35),(71,0))
    settle=math.exp(-((f-73)/2.6)**2) if 65<f<80 else 0
    skid=SKID*(.46*smooth((f-62)/4)+.54*smooth((f-67)/4)-smooth((f-57)/4))
    wave=math.sin(math.pi*f/20)**2
    # Drive both hands from the knees and the shoulder line. Compression follows the point.
    recoil=impulse((f-1)%80)[1]
    yaw=30.7+(2,-4,4,-2,3,-5,3)[i]*t+1.1*recoil
    drop=.027-.101*t+.068*recoil+.091*weight+.032*settle+.016*wave-.048*max(0,1-abs(f-58))
    lean=25-3.1*t+2.7*recoil+2*weight+.65*wave
    push=-.060*t if i<6 else curve(f,(53,0),(55,.065),(57,0))
    return aim,yaw,drop,skid+push,lean,1.65*recoil+.95*settle

def action(f):
    q,H,C,M,W,A=pose_base(*timing(f))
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
    return q,H,C,M,legs,W,A
