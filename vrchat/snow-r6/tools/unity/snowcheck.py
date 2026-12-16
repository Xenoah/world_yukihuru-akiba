"""Verify decoded flake positions in metres, independently of the raster bake."""
import math
import numpy as np

def measure(centres,data):
    x,y=centres.astype('f8').T
    west,south,east,north=data['snowBounds']
    # Largest corner of a 42 mm square, from the centre (any view rotation).
    corner=math.sqrt(2)*.021
    sx=.27+corner;sy=.13+corner
    assert np.all((x>west+sx)&(x<east-sx)&(y>south+sy)&(y<north-sy))
    if north>108:assert np.all((x<52-sx)|(y<108-sy))
    motion=math.hypot(.27,.13)+corner
    # Use geometric segment distance and winding tests. Limit broad-phase to
    # the one-metre shell of each roof, so the reported minimum is capped.
    minimum=1.
    for idx,ring in enumerate(data.get('roofs',[])):
        if len(ring)<3:continue
        polygon=np.array(ring)[:,:2]
        x0,y0=polygon.min(0)-1
        x1,y1=polygon.max(0)+1
        possible=(x>=x0)&(x<=x1)&(y>=y0)&(y<=y1)
        if not possible.any():continue
        px=x[possible];py=y[possible]
        inside=np.zeros(len(px),bool)
        for (ax,ay),(bx,by) in zip(polygon,np.roll(polygon,-1,axis=0)):
            dx=bx-ax;dy=by-ay
            l2=dx*dx+dy*dy
            if l2==0:continue
            t=np.clip(((px-ax)*dx+(py-ay)*dy)/l2,0,1)
            dist=np.hypot(px-ax-t*dx,py-ay-t*dy)
            minimum=min(minimum,float(dist.min()))
            if dy!=0:inside^=((ay>py)!=(by>py))&(px<(ax+(py-ay)*dx/dy))
        assert not inside.any(),f'Particles under roof {idx}'
    assert minimum>motion,(minimum,motion)
    closest=1e6
    for (ax,ay),(bx,by) in zip(data['bridge'],data['bridge'][1:]):
        dx=bx-ax;dy=by-ay
        l2=dx*dx+dy*dy
        if l2==0:continue
        t=np.clip(((x-ax)*dx+(y-ay)*dy)/l2,0,1)
        closest=min(closest,float(np.hypot(x-ax-t*dx,y-ay-t*dy).min()))
    assert closest>8+motion,closest
    result=dict(source='Decoded flurry vertices, full static sway and billboard radius envelope',
                roofPolygons=len(data.get('roofs',[])),maximumSwayAndCornerM=round(motion,6),
                minimumRoofDistanceM_cappedAtOne=round(minimum,6),minimumRailCenterlineM=round(closest,6),
                southParticles=int((y<=108).sum()),northParticles=int((y>108).sum()),outsideArea=0,
                maximumRenderedRangeM=49)
    if north>108:assert result['northParticles']>0
    return result
