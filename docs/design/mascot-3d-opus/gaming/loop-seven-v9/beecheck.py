"""Evaluated bee self-clearance and motion continuity, including quarter frames."""
def audit_guard():
    history=[]
    topo={}
    for j in range(849):
        q=j/4
        sc.frame_set(j//4,subframe=q%1)
        ma=mat(B)
        v=world(ma,data[B][0])
        blade=tree(v,data[B][1])
        bones=ev('BeeRig').pose.bones
        hands=np.array([(ev('BeeRig').matrix_world@bones['hand.'+s].head)[:] for s in 'LR'])
        history.append(np.vstack([ma[:3,1],ma[:3,2],hands]))
        if min(v[:,2].min(),hands[:,2].min())<-.085:errors.setdefault('deck',[]).append(q)
        for k in bee:
            obj=ev(k)
            m=mat(k)
            bounds=world(m,np.array(obj.bound_box))
            if (bounds.min(0)>v.max(0)).any() or (bounds.max(0)<v.min(0)).any():continue
            if k not in topo:topo[k]=[p.vertices[:] for p in obj.data.polygons]
            if blade.overlap(tree(world(m,verts(obj)),topo[k])):errors.setdefault('self '+k,[]).append(q)
    for stride in [1,4]:
        h=np.array(history)
        delta=h[stride:]-h[:-stride]
        step=np.linalg.norm(delta,axis=2)
        reverse=np.linalg.norm(delta[:-stride]-delta[stride:],axis=2)
        print('bee step/reversal',stride,step.max(0),reverse.max(0))
        for kind,values,bounds in [('step',step,[.6,.9,.6,.6]),('reversal',reverse,[.6,.9,.6,.6])]:
            for idx in np.flatnonzero((values>np.array(bounds)*stride/4).any(1)):
                errors.setdefault('bee '+kind,[]).append(idx/4)
audit_guard()
