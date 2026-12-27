"""Pose interpolation, foot plants and two-link IK in chest space, in Blender Python."""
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
KEYS = [0,18,32,40,56,80]
AX = {'L':1, 'R':-1}
V.view(ps.F18)
Q = {}
for k in KEYS:
    with open(os.path.join(STILLS,'poses','F%02d.json'%(k%80))) as file:
        Q[k]=json.load(file)
        Q[k].setdefault('hands',2)
FLOOR = -.085
# Each interval is a swing, with the foot locked outside it.
STEPS = {'L':[(14,18),(19,24),(34,39),(48,55),(66,75)],
         'R':[(7,14),(24,31),(34,40),(40,48),(59,66)]}


def lerp(a,b,t):
    return np.asarray(a)*(1-t)+np.asarray(b)*t


def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)


def qrot(a,b,u):
    qa,qb=(Matrix(R).to_quaternion() for R in (a,b))
    return np.array(qa.slerp(qb,float(u)).to_matrix())


def progress(f):
    i=int(np.clip(np.searchsorted(KEYS,f,side='right')-1,0,4))
    a,b=KEYS[i:i+2]
    # Weight leads the cut. A short anticipation precedes each change of grip.
    start=[7,19,33,41,57][i]
    stop=[18,32,40,56,78][i]
    u=float(np.clip((f-start)/(stop-start),0,1))
    t=float(smooth(u))
    if i==1:
        t=smooth(.57*u+.43*u**3)
    return a,b,t


def bodies(f,feet,shoe,secondary=True):
    a,b,t=progress(f)
    q={name:lerp(Q[a][name],Q[b][name],t) for name in ('hip','hip_r','chest_r','head_r')}
    if f<=7:
        breath=math.sin(f*math.pi/7)**2
        q['hip'][2]-=.032*breath
        q['chest_r'][1]-=2*breath
        q['head_r'][1]-=2.6*breath
    if 7<f<18:
        lead=math.sin(math.pi*(f-7)/11)**2
        q['chest_r'][0]+=8*lead
        q['head_r'][0]-=7*lead
        q['chest_r'][1]-=4*lead
        q['head_r'][1]+=2*lead
    if 7<f<18 or 42<f<56:
        v=math.sin(math.pi*(f-7)/11)**2 if f<18 else math.sin(math.pi*(f-42)/14)**2
        q['chest_r'][2]-=(26 if f<18 else 21)*v
        q['head_r'][2]+=(8 if f<18 or not secondary else 2)*v
        q['chest_r'][1]-=9*v
        q['head_r'][1]+=3*v
    if secondary and 33<f<40:
        q['head_r'][1]+=6.2*math.sin((f-33)*math.pi/7)**2
    if secondary and 43<f<56:
        q['head_r'][1]+=5*math.sin((f-43)*math.pi/13)**2
    if 18<f<32:
        q['hip'][0]-=.085*math.sin((f-18)*math.pi/14)**2
    if 56<f<78:
        q['hip'][2]+=.062*math.sin((f-56)*math.pi/22)**2
    ankle={}
    for sd,s in AX.items():
        i=KEYS.index(a)
        start,end=STEPS[sd][i]
        v=smooth((f-start)/(end-start))
        yaw,pitch=[lerp(Q[a].get(n+sd,0),Q[b].get(n+sd,0),v) for n in ('toe','pitch')]
        loc=lerp(feet[a][sd],feet[b][sd],v)
        if start<f<end:
            r=rot(Z,yaw)@rot(X,pitch)
            ground=FLOOR-np.min(shoe[sd]@r[2])
            lift=(.165 if end-start>4 else .125)*math.sin(math.pi*(f-start)/(end-start))**1.3
            loc[2]=max(ground,loc[2])+lift
        ankle[sd]=loc
        q['toe'+sd]=yaw
        q['pitch'+sd]=pitch
    # Constrain planted hips first. Only airborne feet may be redirected for reach.
    H=S.body(q)[0]
    offsets={sd:ap(H,[s*bb.LX,0,.86])-q['hip'] for sd,s in AX.items()}
    for _ in range(6):
        for sd in AX:
            if any(l<f<r for l,r in STEPS[sd]):continue
            v=q['hip']+offsets[sd]-ankle[sd]
            q['hip']-=nrm(v)*max(0,np.linalg.norm(v)-.5975)
    for sd in AX:
        pivot=q['hip']+offsets[sd]
        v=ankle[sd]-pivot
        if np.linalg.norm(v)>.598 and any(l<f<r for l,r in STEPS[sd]):
            ankle[sd][:2]=pivot[:2]+nrm(v[:2])*math.sqrt(max(0,.597**2-v[2]**2))
        q['lift'+sd]=ankle[sd][2]-.26
        q['step'+sd]=ankle[sd][:2]-pivot[:2]
    H,C,M=S.body(q)
    return q,H,C,M,{sd:ps.leg(sd,H,q) for sd in AX}


def mirror(sd):
    return np.array([AX[sd],1,1])


def template(k,sd):
    q=Q[k]
    H,C,M=S.body(q)
    arm=ps.arms(q,C)[sd]
    R=[C[:3,:3].T@r for r in arm['R']]
    sh,el,wr=ap(np.linalg.inv(C),arm['P'])
    m=mirror(sd)
    gr=wr+R[-1]@((S.BAR-bb.WR)*m)
    off=el-sh-nrm(wr-sh)*((el-sh)@nrm(wr-sh))
    return dict(sh=sh,el=el,wr=wr,gr=gr,R=R,pole=nrm(off),
                u=nrm(el-sh),v=nrm(wr-el),twist=arm.get('twist',q.get('free',{}).get('roll',0.)))


ARMS={k:{sd:template(k,sd) for sd in AX} for k in KEYS}
L1,L2=np.linalg.norm(bb.EL-bb.SH),np.linalg.norm(bb.WR-bb.EL)
palm=ARMS[18]['L']['R'][2]
d0=-palm[:,1]
sword0=S.body(Q[18])[1][:3,:3].T@S.hilt_frame(S.hilt_dir(Q[18]['ang'],Q[18]['depth']),
                    math.sin(math.radians(Q[18]['ang']))*S.RIGHT-math.cos(math.radians(Q[18]['ang']))*S.UP)
PALM=palm.T@sword0


def poses(f):
    a,b,t=progress(f)
    ans={}
    for sd in AX:
        l,r=ARMS[a][sd],ARMS[b][sd]
        R=qrot(l['R'][2],r['R'][2],t)
        if sd=='L' and a==40:
            rel=Matrix(r['R'][2]@l['R'][2].T).to_quaternion()
            R=rot(np.array(rel.axis),math.degrees(rel.angle-2*math.pi)*t)@l['R'][2]
        ans[sd]=dict(R=R,pole=nrm(lerp(l['pole'],r['pole'],t)),
                     u=nrm(lerp(l['u'],r['u'],t)),v=nrm(lerp(l['v'],r['v'],t)),
                     twist=lerp(l['twist'],r['twist'],t))
    mid=lerp((ARMS[a]['L']['gr']+ARMS[a]['R']['gr'])/2,
             (ARMS[b]['L']['gr']+ARMS[b]['R']['gr'])/2,t)
    return ans,mid


def unit(v):
    return v/max(1e-12,math.sqrt(v@v))


def spin(v):
    return rot(v,math.degrees(math.sqrt(v@v)))


def joint(sd,u,v,R,tw):
    # Transport the hand frame down the chain. Split twist evenly over wrist and elbow.
    # This keeps the elbow plane continuous through the roll reversal at the clash.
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


def evaluate(f,base,x,secondary=True):
    ans,mid=base
    L,R=ans['L'],ans['R']
    hand=spin(x[:3])@L['R']
    d=-hand[:,1]
    if 18<=f<=40:
        center=mid+x[3:6]
        G=rot(d,math.degrees(x[6]))@S.swing_to(-R['R'][:,1],d)@R['R']
        arms={sd:ik(sd,center+AX[sd]*.525*d,hand if sd=='L' else G,
                  rot(unit(center-bb.SH*mirror(sd)),math.degrees(x[i]))@ans[sd]['pole'],
                  ans[sd]['twist']) for sd,i in (('L',7),('R',8))}
    else:
        arms={'L':arm('L',spin(x[3:6])@L['u'],spin(x[6:9])@L['v'],hand,L['twist']),
              'R':arm('R',spin(x[9:12])@R['u'],spin(x[12:15])@R['v'],spin(x[15:18])@R['R'],R['twist'])}
    if secondary and 42<f<50:
        a=arms['R']
        r=rot(X,3.2*math.sin(math.pi*(f-42)/8)**2)
        arms['R']=arm('R',r@a['u'],r@a['v'],r@a['R'],a['twist'])
    return arms


def sword(A):
    R=A['L']['R']@PALM
    M=np.eye(4)
    M[:3,:3]=R
    M[:3,3]=A['L']['gr']-.525*R[:,1]
    return M


def describe(A,H,C,M):
    out=[]
    for sd in AX:
        a=A[sd]
        ax=unit(a['wr']-a['sh'])
        pole=a['u']-ax*(ax@a['u'])
        out += [math.degrees(math.acos(np.clip(a['u']@a['v'],-1,1))),
              math.degrees(math.acos(np.clip(a['v']@(a['R']@nrm((bb.WR-bb.EL)*mirror(sd))),-1,1))),
              a['reach'],pole[0]*AX[sd],-pole[2]]
    W=C@sword(A)
    p=ap(W,np.array([[0,y,-.16*max(0,(y-.88)/2)**2] for y in np.linspace(-.84,2.88,25)]))
    xy=S.screen(p)
    out += [p[:,2].min(),S.clear_head(p[11:],M).min(),S.off_body(p,H,C).min(),S.off_head(p,M).min(),
              *xy[-1],*xy[0]]
    return np.array(out)
