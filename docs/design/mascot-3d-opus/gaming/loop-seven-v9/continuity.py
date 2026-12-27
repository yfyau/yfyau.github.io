"""Whole-loop angular and translational outlier audit."""
def continuity():
    nodes=[o.name for o in D if o.animation_data and o.animation_data.action]
    arms=['Upper 0','Upper 1','Lower 0','Lower 1']
    history=[];local=[];bad={}
    def fault(k,f):bad.setdefault(k,[]).append(int(f))
    for f in range(213):
        sc.frame_set(f)
        bones=ev('BeeRig').pose.bones
        history.append([mat(k) for k in nodes]+[np.array(b.matrix) for b in bones])
        coat=mat('Coat')
        rot=coat[:3,:3]/np.linalg.norm(coat[:3,:3],axis=0)
        local.append([rot.T@unit(mat(k)[:3,2]) for k in arms])
        for k in arms[:2]:
            m=mat(k)
            p=(m[:3,3]+np.linspace(.32,1,18)[:,None]*m[:3,2]-coat[:3,3])@rot
            # Axial arm capsule inside the flared robe, excluding the shoulder ball.
            rx=np.interp(p[:,2]/1.596,[-.2,.04,.42,.81,.946,1],[.36,.396,.47,.583,.568,.395])*.858*.69
            ry=np.interp(p[:,2]/1.596,[-.2,.04,.42,.81,.946,1],[.46,.49,.574,.76,.76,.50])*.858*.69
            d=(p[:,0]/(rx+.075))**2+(p[:,1]/(ry+.075))**2
            if np.any((d<1)&(p[:,2]>-.319)&(p[:,2]<1.596)):fault('core '+k,f)
    def degrees(x):return np.degrees(np.arccos(np.clip(x,-1,1)))
    a=np.array(local)
    swing=degrees((a[1:]*a[:-1]).sum(-1))
    print('arm swings',swing.max(0),'at',swing.argmax(0)+1)
    for f,i in zip(*np.where(swing>35)):fault('swing '+arms[i],f+1)
    names=nodes+[b.name for b in bones]
    h=np.array(history)
    r=h[:,:,:3,:3]
    r=r/np.maximum(1e-9,np.linalg.norm(r,axis=2,keepdims=True))
    turn=degrees(((r[1:]*r[:-1]).sum((2,3))-1)/2)
    velocity=np.diff(h[:,:,:3,3],axis=0)
    reverse=np.linalg.norm(np.diff(velocity,axis=0),axis=-1)
    for f,i in zip(*np.where(turn>75)):fault('rotation '+names[i],f+1)
    for f,i in zip(*np.where(reverse>1.65)):fault('spike '+names[i],f+1)
    print('continuity', {k:v[:15] for k,v in bad.items()},flush=True)
    errors.update(bad)
continuity()
