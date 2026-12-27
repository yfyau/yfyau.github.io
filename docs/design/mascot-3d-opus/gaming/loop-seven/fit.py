"""Optional bounded solve for three bracketing parries. Blender Python."""
import bpy,os,sys
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from seven import *
G=bpy.data.objects
guard=bee_rig.co(G['Katana guard'])
guard=guard[guard[:,1]>.81][:16]
blade=bee_rig.co(G['Katana blade'])[::3]
edge=np.vstack([guard,blade])
directions=np.linspace(0,2*np.pi,80,endpoint=False)
axes=np.array([np.cos(directions),np.sin(directions)])
def score(aim,yaw,lean,drop):
    q,H,C,M=stance(yaw,drop,0,lean)
    face=np.vstack([bee_rig.co(G[n])[::6] for n in ['Head','Glasses.rims','Hair','Glasses.metal']])
    hull=(S.screen(ap(M,face))@axes).max(0)
    def cost(x):
        W,A=blade_fit(x,swivel)
        U=C@W
        penalty=[]
        test=[]
        for sd,a in A.items():
            u,v=a['u'],a['v']
            ax=unit(a['wr']-a['sh'])
            off=u-ax*(ax@u)
            test.extend([a['sh']+.201*u,a['el'],(a['el']+a['wr'])/2,a['wr'],a['gr']])
            pen=[(.666 if sd=='L' else .622)-u@v,.88-v@(a['R']@nrm((bb.WR-bb.EL)*mirror(sd))),
                 4*(a['reach']-.967),.015+off[2],.095-off[0]*AX[sd]]
            penalty.extend(pen)
        points=ap(C,test)
        penalty.extend(np.array([.121,.164,.17,.18,.25,.115,.164,.17,.18,.25])-S.off_body(points,H,C))
        penalty.extend(np.array([.152,.17,.18,.17,.26]*2)-S.off_head(points,M))
        gap=(S.screen(ap(U,edge))@axes-hull).max(1).min()
        penalty.extend([5*(.012-gap),.19-S.off_body(ap(U,guard),H,C).min()])
        penalty.extend([.68-(ap(M,[0,-1.2,2.7])[2]-U[2,3])])
        return np.r_[np.maximum(0,penalty)*180,(projected(U)-aim)*1.5]
    return cost

def optimize(x,fn):
    scale=np.array([.15,.15,.20,12,12,30,16,16])
    ref=x.copy()
    def r(x):
        return np.r_[fn(x),.46*(x-ref)/scale]
    lam=.01
    for j in range(35):
        y=r(x)
        d=np.array([(r(x+e)-y)*10000 for e in np.diag(scale)*.0001])
        v=scale*np.linalg.solve(d@d.T+np.eye(len(x))*lam,-d@y)
        for t in (1,.5,.2,.1,.02):
            b=r(x+t*v)
            if b@b<y@y:
                x+=t*v
                lam=max(lam*.7,.001)
                break
        else:
            lam*=8
        if np.linalg.norm(v)<.0002:break
    return x
def trial(sw):
    global swivel
    swivel=sw
    peaks=[]
    poses=[]
    for aim,yaw,lean,drop in [(22,-8,0,0),(30,0,0,0),(40,9,3,.05)]:
        fn=score(aim,yaw,lean,drop)
        v=optimize(np.array([-.077,-1.078,2.275,31.,5.4,-33.,9.,2.7]),fn)
        peaks.append(max(abs(fn(v))))
        poses.append(v)
        print(sw,aim,v.round(3),[(k,round(float(r),2)) for k,r in enumerate(fn(v)) if abs(r)>.10])
    return max(peaks),dict(swivel=sw,poses=np.round(poses,7).tolist())
best=min((trial(sw) for sw in [61,63,65]),key=lambda t:t[0])
print('best',best)
with open(os.path.join(ROOT,'guard.json'),'w') as fp:json.dump(best[1],fp,indent=1)
