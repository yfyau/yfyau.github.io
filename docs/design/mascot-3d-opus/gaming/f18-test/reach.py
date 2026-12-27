"""Why the hands are in this order: best two-handed grip found for each blade direction, with either hand at the guard. Bare body, chest upright, chin up 15 degrees.

blender -b --factory-startup --python-exit-code 1 -P reach.py          (under 2 minutes; prints only)
Error = overreach + cut into body + into head + arm through arm, in model units (a forearm is .49 long); 0.00 means a clean grip was found.
theta: 0 = blade to his left (screen right when he faces us), 90 = straight ahead, 180 = to his right (screen left). tilt: blade raised above level.
A random search, so a large error means "none found", not a proof.
"""
import sys, os, math
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f18_solve as F, solve as S
from f18_solve import arm, line, seg, nrm, rot, Z
def viol(x,d,front,SP,pit,full=False):
    H=np.eye(4); C=np.eye(4); M=C@S.about(S.ypr((0,pit,0)),S.NECK); p=np.array([.0,-.95,1.8])+.3*x[:3]; g={front:p+d*SP/2, ('L' if front=='R' else 'R'):p-d*SP/2}
    ref=np.array([0,-1.,0]) if abs(d[1])<.8 else Z; base=nrm(ref-d*(ref@d)); A={sd:arm(sd,C,g[sd],d,rot(d,60*x[3+i])@base,(.5+x[5+3*i],-.2+x[6+3*i],-.7+x[7+3*i])) for i,sd in enumerate('LR')}
    K={sd:[(A[sd]['P'][0],A[sd]['P'][1],.15),(A[sd]['P'][1],A[sd]['P'][2],.135),(g[sd]-d*.1,g[sd]+d*.1,.17)] for sd in 'LR'}; v=0; out=[]
    for sd,o in (('L','R'),('R','L')):
        a=A[sd]; sh,el,wr=a['P']; U,Fo,G=line(sh,el,7)[3:],line(el,wr,7),line(*K[sd][2][:2],4)
        b=min((S.off_body(U,H,C)-.13).min(),(S.off_body(Fo,H,C)-.13).min(),(S.off_body(G,H,C)-.21).min()); h=min((S.off_head(U,M)-.13).min(),(S.off_head(Fo,M)-.13).min(),(S.off_head(G,M)-.21).min())
        P=np.vstack([line(sh,el,7),Fo,G]); rP=np.r_[[.15]*7,[.135]*7,[.17]*4]; c=min((seg(P,a0,a1)-r-rP).min() for a0,a1,r in K[o])
        z=dict(over=max(0,a['reach']-.97)*.99, body=max(0,-b),head=max(0,-h),arm=max(0,-c)); v+=sum(z.values())+max(0,a['wrist']-75)*.004+max(0,abs(a['twist'])-150)*.003; out.append({k:round(float(q),2) for k,q in z.items()}|{'wrist':round(a['wrist'])})
    return (v,out) if full else v
rng=np.random.default_rng(1); LIMX=np.r_[[4]*3,[3]*2,[2]*6]
for front in 'RL':
    for SP,th,tilt in ((.68,0,0),(.58,0,0),(.58,40,0),(.58,90,0),(.58,40,60),(.68,180,0)):
        t,e=math.radians(th),math.radians(tilt); d=np.array([math.cos(t)*math.cos(e),-math.sin(t)*math.cos(e),math.sin(e)]); best=(9,None)
        for _ in range(4):
            x=rng.normal(size=11)*.8; c=viol(x,d,front,SP,-15); sig=.6; ok=0
            for i in range(1100):
                y=np.clip(x+(rng.random(11)<.35)*rng.normal(size=11)*sig,-LIMX,LIMX); cc=viol(y,d,front,SP,-15)
                if cc<c: x,c=y,cc; ok+=1
                if i%70==69: sig=max(.01,sig*(.7 if ok<9 else 1.1)); ok=0
            if c<best[0]: best=(c,x)
            if c<.005: break
        print({'R':'RIGHT','L':'LEFT'}[front],'hand at the guard, fists %.2f apart, theta %d, tilt %d: error %.2f'%(SP,th,tilt,best[0]),dict(zip('LR',viol(best[1],d,front,SP,-15,True)[1]))); sys.stdout.flush()
