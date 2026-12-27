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
# Keep a single view throughout, with room above the raised hands.
WIDTH,HEIGHT=616,480
FOCAL=1140.
SHIFT=-.035
LIFT=.059
BEE_Y=-1.23
BEE_X=.52
RES=np.array([WIDTH,HEIGHT])
VIEW=dict(cam=(.4971,5.,3.77,3.45,22.71))
V.view(VIEW)
S.LENS=36*FOCAL/WIDTH
square_screen=S.screen
def screen(points):
    return .5+(square_screen(points)-.5)*[1.,WIDTH/HEIGHT]-[SHIFT,-LIFT*WIDTH/HEIGHT]
S.screen=screen
CAM,RIGHT,UP,FWD=S.CAM,S.RIGHT,S.UP,S.FWD
LAST=120
HITS=(18,30,44,54,63,72,86)
LOADED=(*HITS,45,46,87,88,89)
RISE=(58,58,46,63,44,36,50)
SWEEP_TRAIL=tuple(range(48,59))
REST=25.
SPACE=.81
GUARD=SPACE/2+.290
BUTT=-SPACE/2-.209
EDGE=3.94
TIP=GUARD+EDGE
BEE_FIT=[-0.046207,-1.039751,2.313054,36.149058,8.552163,-27.164642,6.083143,3.103817]
SWIVEL=49.425867
FLOOR=-.085
SKID=.265
L1,L2=np.linalg.norm(bb.EL-bb.SH),np.linalg.norm(bb.WR-bb.EL)
# Approved left palm against the honeycomb guard. Opposite palm faces inward.
PALM=rot(Y,-18.382859)@np.diag([-1.,-1.,1.])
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
        A[sd]=ik(sd,center+s*SPACE*.5*d,R,pole,(-41,42)[i])
    return W,A

def pose_base(ang,yaw,drop,skid=0,lean=0,nod=0):
    q=dict(hip=[BEE_X-.025+skid,BEE_Y,-.265-drop],hip_r=[17,3,.37*(27-ang)])
    H=S.about(S.ypr(q['hip_r']),S.HIP,q['hip'])
    W,A=blade_fit(BEE_FIT,SWIVEL)
    tilt=45-ang
    for i in range(4):
        C=S.about(rot(Z,yaw)@rot(Y,tilt)@rot(X,lean),S.CHEST,ap(H,S.CHEST)-S.CHEST)
        tilt+=.89*(projected(C@W)-ang)
    gaze=curve(ang,(2,-4),(12,-6),(21,2),(30,10),(45,10),(58,8),(65,6))
    M=C@S.about(rot(Z,-7)@rot(X,-18.25-.05*nod)@rot(Y,-7.6)@rot(Z,gaze),S.NECK)
    return q,H,C,M,C@W,A


def projected(W):
    start,end=RES*S.screen(ap(W,[[0,.88,0],[0,1.28,0]]))
    return math.degrees(math.atan2(start[1]-end[1],end[0]-start[0]))

def curve(f,*keys):
    return float(np.interp(f,*zip(*keys)))

def track(keys):
    """Cubic Hermite channels with extrema clamped to avoid overshoot."""
    ticks=np.array(sorted(keys),float)
    values=np.array([keys[t] for t in ticks],float)
    dt=np.diff(ticks)[:,None]
    sec=np.diff(values,axis=0)/dt
    m=np.zeros_like(values)
    m[1:-1]=np.where(sec[1:]*sec[:-1]>0,
        np.sign(sec[1:])*np.minimum(2*np.minimum(abs(sec[1:]),abs(sec[:-1])),
            abs((sec[1:]*dt[:-1]+sec[:-1]*dt[1:])/(dt[1:]+dt[:-1]))),0)
    def sample(t):
        i=max(0,min(int(np.searchsorted(ticks,t))-1,len(ticks)-2))
        h=ticks[i+1]-ticks[i]
        u=min(max((t-ticks[i])/h,0),1)
        return lerp(values[i],values[i+1],smooth(u))+u*(1-u)*h*((1-u)*m[i]-u*m[i+1])
    return sample

def impulse(f):
    i=min(range(7),key=lambda i:abs(f-HITS[i]))
    age=f-HITS[i]
    return i,curve(age,(-4,0),(-2,-.24),(0,1),(2,.62),(4,0)) if i<6 else curve(age,(-5,0),(-2,-.4),(0,1.2),(3,.7),(6,-.5),(9,0))

def step(f,sd):
    a,b=(94,100) if sd=='L' else (101,107)
    slip=smooth((f-86)/4)
    phase=max(0,min((f-a)/(b-a),1))
    return SKID*(smooth(phase)-slip),.097*math.sin(phase*math.pi)

# Screen blade elevation, chest yaw, compression, weight shift, lean, gaze.
guard=track({
    0:[25,35,-.025,0,30,0],
    11:[15,34,.047,.025,34,0],
    14:[14,34,.064,.027,35,0],
    16:[26,36,.025,.06,31,0],
    18:[58,42,-.044,.054,20,0],
    20:[71,48,-.027,.054,17,0],
    23:[39,36,.022,-.02,26,0],
    26:[25,34,.012,.012,31,0],
    28:[38,42,-.025,.027,26,0],
    30:[58,53,-.053,.035,16,0],
    32:[72,61,-.027,.08,13,0],
    34:[64,55,.01,.06,17,0],
    38:[32,35,.044,.02,30,0],
    41:[36,34,.04,0,30,0],
    43:[45,36,-.038,-.01,26,0],
    44:[46,36,-.049,-.015,26,0],
    45:[31,35,.003,-.015,31,0],
    46:[19,34,.024,-.10,34,0],
    # Finish the downward parry before lifting into the horizontal cut.
    47:[4,35,.035,-.10,42,0],
    49:[20,36,.048,.025,37,0],
    51:[40,37,-.022,.008,30,0],
    54:[63,41,.067,.087,27,0],
    56:[56,41,.067,.1,29,0],
    59:[54,38,.023,.061,27,0],
    61:[56,38,-.015,-.025,26,0],
    63:[44,33,-.02,-.08,27,0],
    64:[34.5,33,.004,-.071,30,0],
    66:[23,34,.034,-.04,32,0],
    69:[15,34,.052,-.02,34,0],
    70:[15,34,.044,.055,34,0],
    71:[17,35,.025,-.025,33,0],
    72:[36,38,-.017,-.09,31,0],
    75:[56,41,-.02,-.11,24,0],
    79:[23,35,.03,0,32,0],
    81:[15,35,.066,0,35,0],
    83:[19,35,.06,.01,34,0],
    86:[50,37,.025,-.074,27,0],
    87:[48,37,.056,-.133,28,0],
    88:[43,37,.102,-.226,30,0],
    89:[38,37,.13,-.282,32,0],
    92:[55,40,.011,-.118,25,0],
    94:[47,38,.018,-.13,27,0],
    97:[18,35,.063,-.127,34,0],
    102:[25,35,.01,-.108,30,0],
    108:[26,35,-.014,0,30,0],
    112:[24,35,.017,0,31,1],
    120:[25,35,-.025,0,30,0],
})
def timing(f):return guard(f)

def action(f):
    q,H,C,M,W,A=pose_base(*timing(f))
    legs={}
    for sd,sign in AX.items():
        shift,lift=step(f,sd)
        foot=np.array([.69 if sd=='L' else -.71,-.015 if sd=='L' else .03])
        hip=ap(H,[sign*bb.LX,0,.86])
        q['step'+sd]=foot+[shift+BEE_X,BEE_Y]-hip[:2]
        q['lift'+sd]=lift
        q['toe'+sd]=46 if sd=='L' else -32
        q['pitch'+sd]=0.
    for sd in AX:
        legs[sd]=ps.leg(sd,H,q)
        assert legs[sd]['reach']<.998, (f,sd,legs[sd]['reach'])
    return q,H,C,M,legs,W,A
