"""Surface-following validation against serialized Unity collision shapes, in metres.

For every directed segment, transform samples into each collider's local
coordinates. A vertical capsule segment against a box is equivalent to the
feet-origin against the same box extended in Y by the capsule's vertical span.
Use the enclosing local AABB of the complete interval for a conservative bound.
No dependency on the geometry builder or the path-finding implementation.
"""
import math
import numpy as np

def vector(t):
    return np.array([t[k] for k in 'xyz'],dtype='f8')

def sweep(lookup,edges,waypoints):
    boxes=[];names=[]
    for name,obj in lookup.items():
        if 'BoxCollider' not in obj:continue
        t=obj['Transform'][0]
        shape=obj['BoxCollider'][0]
        assert shape['m_Enabled'] and not shape['m_IsTrigger']
        assert np.all(vector(shape['m_Center'])==0)
        assert np.all(vector(t['m_LocalScale'])==1)
        q=t['m_LocalRotation']
        assert q['x']==0 and q['z']==0
        angle=math.atan2(q['y'],q['w'])*2
        x,h,z=vector(t['m_LocalPosition'])
        width,height,depth=vector(shape['m_Size'])/2
        boxes.append([x,z,width,depth,h-height,h+height,math.cos(angle),math.sin(angle)])
        names.append(name)
    bx,bz,w,d,base,top,c,s=np.array(boxes).T
    wallStart=edges[:,0,:][:,[0,2]].astype('f8')
    delta=edges[:,3,:][:,[0,2]].astype('f8')-wallStart
    ex,ez=wallStart.T
    u,v=delta.T
    den=u*u+v*v
    assert den.min()>0
    radius=.30
    rows=[]
    for index,leg in enumerate(waypoints['legs']):
        kind=leg['kind']
        raised=kind in ('station','return')
        stride=.04 if raised else .08
        positions=np.array([[p['x'],p['y'],p['z']] for p in leg['points']])
        samples=[positions[:1]]
        for a,b in zip(positions,positions[1:]):
            n=max(1,math.ceil(np.linalg.norm(b-a)/stride))
            samples.append(np.linspace(a,b,n+1)[1:])
        trace=np.concatenate(samples)
        assert len(trace)>=2
        minimum=math.inf;capsule=math.inf;jump_space=100.;heights=[];supports=set()
        for start in range(0,len(trace)-1,80):
            # Adjacent chunks share their last and first sample so no interval is omitted.
            chunk=trace[start:start+81]
            x,y,z=[p[:,None] for p in chunk.T]
            dx=x-bx;dz=z-bz
            qx=dx*c-dz*s;qz=dx*s+dz*c
            # Same 64 cm raised ray start and 1.26 m query as Proof.cs.
            hit=(np.abs(qx)<=w+1e-7)&(np.abs(qz)<=d+1e-7)&(top<=y+.64)&(top>=y-.62)
            heightsHere=np.where(hit,top,-np.inf)
            h=heightsHere.max(1)
            if not np.isfinite(h).all():
                loc=chunk[~np.isfinite(h)][0]
                raise AssertionError(f'Missing floor under {kind} {index} at {loc}')
            supports.update(np.argmax(heightsHere,axis=1).tolist())
            heights.extend(h[1 if start else 0:].tolist())
            if np.max(np.abs(np.diff(h)))>.161:
                k=np.argmax(np.abs(np.diff(h)))
                raise AssertionError(f'Height discontinuity {kind} {index} {chunk[k:k+2]} measured {h[k:k+2]}')
            low=np.minimum(h[1:],h[:-1])[:,None]
            high=np.maximum(h[1:],h[:-1])[:,None]
            # The distance to the segment's convex bounding box is a lower bound.
            def gap(values,half):
                return np.maximum(0,np.maximum(np.minimum(values[1:],values[:-1])-half,
                                             -np.maximum(values[1:],values[:-1])-half))
            ddx=gap(qx,w);ddz=gap(qz,d)
            horizontal=ddx*ddx+ddz*ddz
            # Minimum free height above a standing 1.80 m reference capsule.
            # Only overhead obstacles can be newly encountered in a vertical jump.
            above=(horizontal<radius*radius)&(base>high+1.50)
            if above.any():
                margin=base-high-1.50-np.sqrt(np.maximum(0,radius*radius-horizontal))
                jump_space=min(jump_space,float(margin[above].min()))
            ddy=np.maximum(0,np.maximum(base-high-1.50,low+.465-top))
            dist2=horizontal+ddy*ddy
            closest=math.sqrt(float(dist2.min()))
            if closest<radius-.00001:
                k,i=np.unravel_index(np.argmin(dist2),dist2.shape)
                raise AssertionError(f'{kind} {index} blocked by {names[i]} at {chunk[k:k+2]} floors {h[k:k+2]}, distance bound {closest}')
            # Report side clearance separately. Low stair risers and the floor
            # are tested by the full capsule above, not counted as side walls.
            walls=(top>high+.40)&(base<low+1.8)
            side=math.sqrt(float(np.where(walls,horizontal,np.inf).min()))
            ax=x-ex;az=z-ez
            par=np.clip((ax*u+az*v)/den,0,1)
            sep=np.hypot(ax-par*u,az-par*v)
            halfDistance=np.linalg.norm(np.diff(chunk[:,[0,2]],axis=0),axis=1)[:,None]*.5
            edge=np.maximum(0,np.minimum(sep[1:],sep[:-1])-halfDistance)
            # Wall collider is static from -20 cm to 5 m. Pass above its roof.
            wallGap=np.hypot(edge,np.maximum(0,low+.465-5))
            if wallGap.min()<radius-.00001:
                raise AssertionError(f'{kind} {index} approaches a facade at {chunk[wallGap.min(axis=1).argmin()]}')
            edgeDist=float(np.where(low+.40<5,edge,np.inf).min())
            minimum=min(minimum,side,edgeDist)
            capsule=min(capsule,closest,float(wallGap.min()))
        rise=np.diff(heights)
        rows.append(dict(kind=kind,jumpOverheadM=round(jump_space,4) if jump_space<100 else None,leg=index,samples=len(trace),maxSpacingM=stride,
                         horizontalLengthM=round(float(np.linalg.norm(np.diff(positions[:,[0,2]],axis=0),axis=1).sum()),4),
                         minimumHorizontalClearanceBoundM=round(minimum,6),
                         minimumCapsuleAxisDistanceBoundM=round(capsule,6),
                         minimumSupportM=round(min(heights),6),maximumSupportM=round(max(heights),6),
                         maximumObservedStepM=round(float(np.max(np.abs(rise))),7),supportColliders=len(supports),
                         risesAbove13cm=int((rise>.13).sum()),dropsAbove13cm=int((rise<-.13).sum())))
    assert rows
    heights=[r for r in rows if r['kind'] in ('station','return')]
    if heights:
        assert len(heights)==2
        assert all(abs(r['maximumSupportM']-8.28)<.03 for r in heights)
        assert heights[0]['risesAbove13cm']==heights[1]['dropsAbove13cm']==52
    sections={}
    for kind in sorted(set(row['kind'] for row in rows)):
        records=[r for r in rows if r['kind']==kind]
        sections[kind]=dict(legs=len(records),samples=sum(r['samples'] for r in records),
            distanceXZ=round(sum(r['horizontalLengthM'] for r in records),4),
            minimumCapsuleAxisDistanceBoundM=min(r['minimumCapsuleAxisDistanceBoundM'] for r in records),
            minimumHorizontalClearanceBoundM=min(r['minimumHorizontalClearanceBoundM'] for r in records))
    report=dict(method='Decoded Unity oriented boxes and facade segments. Floor ray samples and conservative 3-D capsule-distance bounds over every interval. No Unity physics or avatar simulation.',
        jumpImpulse=3.,ballisticRiseM=round(9/(2*9.81),5),
        jumpOverheadUnderBallisticRise=[r['leg'] for r in rows if r['jumpOverheadM'] is not None and r['jumpOverheadM']<9/(2*9.81)],
        legs=len(rows),samples=sum(r['samples'] for r in rows),avatarRadiusM=radius,
        capsuleBottomAboveFloorM=.165,capsuleTopAboveFloorM=1.80,maxSpacingM=max(r['maxSpacingM'] for r in rows),
        minimumHorizontalClearanceBoundM=min(r['minimumHorizontalClearanceBoundM'] for r in rows),
        minimumCapsuleAxisDistanceBoundM=min(r['minimumCapsuleAxisDistanceBoundM'] for r in rows),
        minimumSupportM=min(r['minimumSupportM'] for r in rows),maximumSupportM=max(r['maximumSupportM'] for r in rows),
        maximumObservedStepM=max(r['maximumObservedStepM'] for r in rows),sections=sections,station=heights)
    return report,rows
