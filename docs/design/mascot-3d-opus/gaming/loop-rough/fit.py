"""Offline, bounded fit. Find smooth offsets for the analytic IK tracks."""
import sys,os,bpy
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from motion import *
from reference import read
refs,feet,shoe=read()
D=bpy.data.objects
g=bee_rig.co
theta=np.linspace(0,2*np.pi,64,endpoint=False)
directions=np.array([np.cos(theta),np.sin(theta)])
face=np.vstack([g(D[n])[::4] for n in ['Glasses.rims','Mouth','Nose']])
blade=g(D['Katana blade']).reshape(-1,5,3)[::4].reshape(-1,3)
blade=np.vstack((blade,g(D['Katana blade'])[-5:]))
guard=g(D['Katana guard'])
guard=guard[guard[:,1]>.78][:16]
grip=np.array([[0,y,0] for y in np.linspace(-.91,.88,13)])
def system(f):
    q,H,C,M,legs=bodies(f,feet,shoe,secondary=False)
    base=poses(f)
    shell=(S.screen(ap(M,face))@directions).max(0)
    c,cloud=S.head_outline(M)
    hull=((c+cloud)@directions).max(0)
    def dist(p,bound):
        return (S.screen(p)@directions-bound).max(1)
    def errors(x):
        A=evaluate(f,base,x,secondary=False)
        residual=[]
        points=[]
        for sd,a in A.items():
            ax=unit(a['wr']-a['sh'])
            pole=a['u']-ax*(ax@a['u'])
            residual.extend([.6325-a['u']@a['v'],.878-a['v']@(a['R']@nrm((bb.WR-bb.EL)*mirror(sd))),
                3*(a['reach']-.975),.015-pole[0]*AX[sd],.019-pole[2]*-1])
            points.extend([(a['sh']+a['el'])/2,a['el'],(a['el']+a['wr'])/2,a['wr'],a['gr']])
        W=C@sword(A)
        B=ap(W,blade)
        G=ap(W,grip)
        P=ap(C,points)
        T=np.vstack([P,G])
        r=np.array([.106,.155,.154,.17,.242]*2+[.106]*12+[.226])
        residual.extend(r-S.off_body(T,H,C))
        residual.extend(r-S.off_head(T,M))
        upper=ap(C,A['L']['sh']+.201*A['L']['u'])
        residual.append(.121-S.off_body(upper,H,C)[0])
        if 21<=f<=37:
            residual.append(.119-S.off_body(ap(C,A['R']['sh']+.201*A['R']['u']),H,C)[0])
        if f<18 or f>40:
            residual.extend(.118-S.off_body(B,H,C))
            # Keep the edge on the lens side until it clears the front shoe.
            if f<=12 or f>=49:
                residual.extend(np.minimum(B[:,1]+.76,1.62-B[:,0])*.31)
            if f in [15,16,45,46]:
                residual.append(6*(S.screen(ap(M,[0,-1.25,2.7]))[1]+.019-S.screen(G)[0,1]))
        residual.extend([.025-B[:,2].min(),.04-G[:,2].min(),
                         5*(.009-dist(B,hull).min()),5*(.018-dist(G,shell).min()),
                         5*(.032-dist(P[[4,9]],shell).min()),
                         5*(.03-dist(G[-1:],shell).min())])
        xy=S.screen(B)
        residual.extend([4*(.03-xy.min()),4*(xy.max()-.968)])
        if f<16 or f>43:
            residual.extend([.235-np.linalg.norm(G-P[9],axis=1).min(),
                             .216-np.linalg.norm(B-P[9],axis=1).min()])
        if 9<=f<=16 or 45<=f<=52:
            # Carry the pommel outside the cheek on the downstroke.
            s=np.interp(f,[9,10,11,12,13,14,15,16,45,46,47,48,49,50,51,52],
                          [-.94,-.8,-.46,.05,.64,.88,.92,.90,.66,.89,.94,.87,.52,-.09,-.58,-.87])
            residual.append(.28*(abs(W[0,1]-s)-.07))
        if f<18 or f>40:
            residual.extend(6*(.008-dist(ap(W,guard),hull)))
        else:
            residual.extend(7*(.003-dist(ap(W,guard),hull)))
        return np.maximum(0,residual)
    return errors

def fit(first,last,n,steps=40):
    frames=range(first,last+1)
    funcs=[system(f) for f in frames]
    X=np.zeros((len(frames),n))
    if first in (8,42):
        for j,f in enumerate(frames):
            q,H,C,M,legs=bodies(f,feet,shoe,secondary=False)
            X[j,:3]=C[:3,:3].T@np.array([1.,0,0])*(-.31*math.sin(math.pi*(f-7)/11)**2 if first==8 else -.3*math.sin(math.pi*(f-41)/15)**2)
    # Enforce smooth deviations from initial paths, using padded zero endpoints.
    accel=np.diff(np.pad(np.eye(len(X)),((2,2),(0,0))),2,axis=0)
    G=np.eye(len(X))+120*accel.T@accel
    block=np.kron(G,np.eye(n))
    def cost(x):
        return weight*sum(v@v for v in [fn(p) for fn,p in zip(funcs,x)])+(x*(G@x)).sum()
    lam=5
    for j in range(steps):
        weight=14**2*min(300,1.18**j)
        J=block+np.eye(X.size)*lam
        rhs=G@X
        for i,(fn,p) in enumerate(zip(funcs,X)):
            y=fn(p)
            if not max(y):continue
            d=np.zeros((n,len(y)))
            subset=18 if first==42 else 9
            d[:subset]=np.array([(fn(p+e)-y)*1e4 for e in np.eye(n)[:subset]*1e-4])
            sl=slice(i*n,(i+1)*n)
            J[sl,sl]+=weight*d@d.T
            rhs[i]+=weight*d@y
        v=np.linalg.solve(J,-rhs.ravel()).reshape(X.shape)
        c=cost(X)
        for k in (1,.5,.25,.125,.0625):
            if cost(X+v*k)<c:
                X+=v*k
                lam=max(lam*.65,.05)
                break
        else:lam*=10
        if np.max(abs(v))<.00004:break
    for f,p,fn in zip(frames,X,funcs):
        y=fn(p)*140
        q,H,C,M,legs=bodies(f,feet,shoe,secondary=False)
        d=describe(evaluate(f,poses(f),p,secondary=False),H,C,M)
        print('%2d'%f, ' '.join('%4.2f'%i for i in d[[0,1,2,5,6,7,10,11,13,14,15]]),'bad',[(i,round(float(v),2)) for i,v in enumerate(y) if v>.1])
    return {f:p.round(8).tolist() for f,p in zip(frames,X)}

if __name__=='__main__':
    offsets={}
    for a,b,n in [(8,17,18),(20,31,9),(34,39,9),(42,55,18)]:
        offsets.update(fit(a,b,n))
    with open(os.path.join(ROOT,'offsets.json'),'w') as file:
        json.dump(offsets,file,indent=1)
