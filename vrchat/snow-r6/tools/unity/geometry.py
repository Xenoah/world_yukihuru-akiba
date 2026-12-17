"""Bake visible geometry, non-convex collision walls, bounded particles and static lighting."""
import math, re
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, distance_transform_edt
from defaults import CITY, HEADER, output, native_meta

def v3(t):
    return '{x: %.9g, y: %.9g, z: %.9g}' % tuple(t)
def xyz(t):
    return t[0],t[2],t[1]
def vec(t):
    return v3(xyz(t))
def mesh(label,verts,indices,channels,expand=None,explicit_bounds=None):
    path=CITY/'Meshes'/(label+'.asset')
    verts=np.ascontiguousarray(verts,dtype='<f4')
    assert len(verts)>0 and verts.shape[1]==sum(channels)
    assert np.all(np.isfinite(verts)) and indices.size%3==0
    assert int(np.max(indices))<len(verts) and int(np.min(indices))>=0
    small=len(verts)<65536
    triangles=np.ascontiguousarray(indices,dtype='<u2' if small else '<u4')
    low,high=verts[:,:3].min(0),verts[:,:3].max(0)
    if expand is not None:
        low=low+np.minimum(expand,0)
        high=high+np.maximum(expand,0)
    if label.startswith('Commuter_'):
        # Include the turn, arm arcs and stance change in the culling volume.
        low=low-np.array([1.2,.20,1.2])
        high=high+np.array([1.2,.20,1.2])
    if label.startswith('Flurry_'):
        low=low-np.array([.4,.15,.4])
    if label in ('ReflectedPrint','FrontWet8'):
        # All reflected points lie between their panel and either eye.
        low=low-np.array([58,0,58])
        high=high+np.array([58,0,58])
        low[1]=-.03
    if explicit_bounds is not None: low,high=explicit_bounds
    center=v3((high+low)*.5)
    extent=v3(np.maximum((high-low)*.5,.005))
    ch=[]; offset=0
    for dim in list(channels)+[0]*(14-len(channels)):
        ch.append(f'    - stream: 0\n      offset: {offset if dim else 0}\n      format: 0\n      dimension: {dim}')
        offset+=dim*4
    emptyArrays=''.join(f'    m_{key}: {{m_NumItems: 0, m_Range: 0, m_Start: 0, m_Data: , m_BitSize: 0}}\n' if key in ('Vertices','UV','Normals','Tangents','FloatColors') else f'    m_{key}: {{m_NumItems: 0, m_Data: , m_BitSize: 0}}\n' for key in ('Vertices','UV','Normals','Tangents','Weights','NormalSigns','TangentSigns','FloatColors','BoneIndices','Triangles'))
    text=HEADER+f'''--- !u!43 &4300000
Mesh:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_Name: {label}
  serializedVersion: 10
  m_SubMeshes:
  - serializedVersion: 2
    firstByte: 0
    indexCount: {triangles.size}
    topology: 0
    baseVertex: 0
    firstVertex: 0
    vertexCount: {len(verts)}
    localAABB:
      m_Center: {center}
      m_Extent: {extent}
  m_Shapes:
    vertices: []
    shapes: []
    channels: []
    fullWeights: []
  m_BindPose: []
  m_BoneNameHashes:
  m_RootBoneNameHash: 0
  m_BonesAABB: []
  m_VariableBoneCountWeights:
    m_Data:
  m_MeshCompression: 0
  m_IsReadable: {int(label=='WallCollision')}
  m_KeepVertices: {int(label=='WallCollision')}
  m_KeepIndices: {int(label=='WallCollision')}
  m_IndexFormat: {int(not small)}
  m_IndexBuffer: {triangles.tobytes().hex()}
  m_VertexData:
    serializedVersion: 3
    m_VertexCount: {len(verts)}
    m_Channels:
{chr(10).join(ch)}
    m_DataSize: {verts.nbytes}
    _typelessdata: {verts.tobytes().hex()}
  m_CompressedMesh:
{emptyArrays}    m_UVInfo: 0
  m_LocalAABB:
    m_Center: {center}
    m_Extent: {extent}
  m_MeshUsageFlags: 0
  m_BakedConvexCollisionMesh:
  m_BakedTriangleCollisionMesh:
  m_MeshMetrics[0]: 1
  m_MeshMetrics[1]: 1
  m_MeshOptimizationFlags: -1
  m_StreamData:
    serializedVersion: 2
    offset: 0
    size: 0
    path:
'''
    output(path,text); native_meta(path,4300000)
    return dict(name=label,vertices=len(verts),triangles=triangles.size//3,bytes=verts.nbytes+triangles.nbytes)

def unpack(binary,item):
    begin=item['offset']; count=item['count']
    assert count%3==0 and begin%4==0
    return np.frombuffer(binary,dtype='<f4',offset=begin,count=12*count).reshape(count,12)
def render_mesh(label,raw,travel=None):
    # The sole axis reflection is Z-up -> Y-up. Swap corners 1 and 2 afterwards.
    data=np.ascontiguousarray(raw[:,[0,2,1,3,5,4,6,7,8,9,10,11]])
    verts,ix=np.unique(data.view('V48').reshape(-1),return_inverse=True)
    return mesh(label,verts.view('<f4').reshape(-1,12),ix.reshape(-1,3)[:,[0,2,1]],(3,3,0,0,2,4),travel)
def reflections(data,binary,label='ReflectedPrint'):
    # Merge a small subset of printed surfaces into one projected decal draw.
    # Paired triangles form the quads used by the storefront generator.
    panels=np.concatenate([unpack(binary,m) for m in data['meshes'] if m['material']=='print']).reshape(-1,3,12)
    area=.5*np.linalg.norm(np.cross(panels[:,1,:3]-panels[:,0,:3],panels[:,2,:3]-panels[:,0,:3]),axis=1)
    permit=(panels[:,0,11]>.48)&(area>.52)&(panels[:,:,2].max(axis=1)<24)
    panel=panels[permit]
    # Per-quad art bounds confine the rippled UV to its own atlas cell.
    lo=panel[:,:,6:8].min(1);hi=panel[:,:,6:8].max(1)
    bounds=np.repeat(np.concatenate([lo,hi],axis=1),3,axis=0)
    corners=np.concatenate([panel.reshape(-1,12)[:,[0,2,1,3,5,4,6,7,8,9,10,11]],bounds],axis=1)
    raw,ix=np.unique(np.ascontiguousarray(corners).view('V64').reshape(-1),return_inverse=True)
    result=mesh(label,raw.view('<f4').reshape(-1,16),ix.reshape(-1,3)[:,[0,2,1]],(3,3,0,0,2,4,4))
    result['material']='reflection'
    return result
def walls(rings):
    # Build exterior-facing wall quads. For a CCW plan edge (dx,dz),
    # cross(up,edge) points to the right of the edge in XZ.
    vertices=[];faces=[]
    for ring in rings:
        a=np.asarray(ring,dtype='f8')[:,:2]
        if len(a)<3: continue
        sign=(a[:,0]*np.roll(a[:,1],-1)-a[:,1]*np.roll(a[:,0],-1)).sum()
        if sign<0: a=a[::-1]
        for (x,z),(u,v) in zip(a,np.roll(a,-1,axis=0)):
            if (x-u)**2+(z-v)**2<1e-8: continue
            j=len(vertices)
            vertices.extend([[x,-.20,z],[x,5,z],[u,5,v],[u,-.20,v]])
            faces.extend([[j,j+1,j+2],[j,j+2,j+3]])
    if not faces:return
    return mesh('WallCollision',np.array(vertices),np.array(faces),(3,))
def district_cells(bounds):
    """The northern extension occupies only the west side of the old edge."""
    west,south,east,north=bounds
    if north<=108 or east<=52:return [tuple(bounds)]
    return [(west,south,east,108),(west,108,52,north)]

def exclusion(data,n,ny=None):
    ny=ny or n
    x0,y0,x1,y1=data['snowBounds']
    def pixel(p):return round((p[0]-x0)*n/(x1-x0)),round((p[1]-y0)*ny/(y1-y0))
    mask=Image.new('L',(n,ny),0);pen=ImageDraw.Draw(mask)
    for ring in data.get('roofs',[]):
        if len(ring)>=3:pen.polygon([pixel(p) for p in ring],fill=255)
    if len(data.get('bridge',[]))>1:
        # Mark the rail corridor in metres before going to non-square texels.
        for (ax,ay),(bx,by) in zip(data['bridge'],data['bridge'][1:]):
            span=math.hypot(bx-ax,by-ay)
            if span<1e-6:continue
            dx=8*(by-ay)/span;dy=-8*(bx-ax)/span
            corners=[(ax-dx,ay-dy),(ax+dx,ay+dy),(bx+dx,by+dy),(bx-dx,by-dy)]
            pen.polygon([pixel(p) for p in corners],fill=255)
            pen.ellipse([pixel((ax-8,ay-8)),pixel((ax+8,ay+8))],fill=255)
            pen.ellipse([pixel((bx-8,by-8)),pixel((bx+8,by+8))],fill=255)
    return np.asarray(mask)
def flurries(data):
    rng=np.random.default_rng(614728)
    n=2048;x0,y0,x1,y1=data['snowBounds']
    ny=3072 if y1-y0>260 else 2048
    allowed=distance_transform_edt(exclusion(data,n,ny)==0,sampling=((y1-y0)/ny,(x1-x0)/n))>.60
    width=x1-x0;height=y1-y0
    # Retain the original particle density without generating particles in the
    # unused north-east quadrant. Keep the entire shader sway inside the border.
    draws=[]
    for a,b,c,d in district_cells(data['snowBounds']):
        count=round((c-a)*(d-b)*1.8)
        draws.append([rng.uniform(a,c,count),rng.uniform(b,d,count)])
    x,z=np.concatenate(draws,axis=1)
    ok=allowed[((z-y0)*ny/height).astype(int),((x-x0)*n/width).astype(int)]
    ok&=(x>x0+.30)&(x<x1-.30)&(z>y0+.16)&(z<y1-.16)
    if y1>108:ok&=(z<107.84)|(x<51.70)
    x=x[ok]; z=z[ok]
    sectors=((x-x0)//54 + math.ceil(width/54)*((z-y0)//54)).astype(int)
    result=[]
    for k in np.unique(sectors):
        sel=sectors==k;count=sel.sum()
        sx=x[sel];sz=z[sel]
        if count==0:continue
        v=np.zeros((count,4,9),'f4')
        v[:,:,0]=sx[:,None];v[:,:,2]=sz[:,None];v[:,:,3:5]=[[0,0],[1,0],[1,1],[0,1]]
        v[:,:,5:]=rng.random((count,1,4))
        ix=(np.arange(count)*4)[:,None]+np.array([0,1,2,0,2,3])
        # Include all possible shader displacements even when the flakes are above eye level.
        v[:,:,1]=np.array([0,0,15.2,15.2])  # shader reconstructs shared centre Y from seed
        result.append(mesh('Flurry_%03d'%k,v.reshape(-1,9),ix,(3,0,0,0,2,4),(.4,.15,.4)))
    return result
PLATFORM=(104,-12,168,24)
def spill(data,binary,upper=False):
    """Static, world-aligned illumination lookup derived only from generated luminous surfaces."""
    n=512 if upper else 1024
    domain=PLATFORM if upper else data['snowBounds']
    x0,y0,x1,y1=domain
    ny=2048 if not upper and y1-y0>260 else n
    sx=n/(x1-x0);sy=ny/(y1-y0)
    level=8.28 if upper else 0.
    field=np.zeros((ny,n,3),'f4')
    contacts=[Image.new('L',(n,ny),0) for _ in range(2)]
    brush=[ImageDraw.Draw(layer) for layer in contacts]
    shadowFaces=0
    atlas=np.asarray(Image.open(CITY/'Textures/Print.png').convert('RGB').resize((128,128),Image.Resampling.BOX),dtype='f4')[::-1]/255
    def scatter(pos,energy):
        x=((pos[:,0]-x0)*sx).astype(int);y=((pos[:,1]-y0)*sy).astype(int)
        ok=(x>=0)&(y>=0)&(x<n)&(y<ny)
        np.add.at(field,(y[ok],x[ok]),energy[ok])
    for m in data['meshes']:
        if m['name'].startswith('Stroll'):continue  # moving pedestrians must not leave a static contact shadow
        if m['material'] in ('train','asphalt','board','halo','glass'):continue
        a=unpack(binary,m).reshape(-1,3,12)
        if upper:
            in_range=(a[:,:,0].max(1)>=x0)&(a[:,:,0].min(1)<=x1)&(a[:,:,1].max(1)>=y0)&(a[:,:,1].min(1)<=y1)
            a=a[in_range]
            if not len(a):continue
            a[:,:,2]-=level
        if m['material']=='solid':
            # Two short-range contact layers from actual object silhouettes. Ignore
            # paint, curbs, tactile tiles and continuous horizontal floor slabs.
            near=a[(a[:,:,2].max(1)>.17)&(a[:,:,2].max(1)<2.25)&(a[:,:,2].min(1)>-.02)]
            span=np.ptp(near[:,:,:2],axis=1)
            near=near[(span.max(1)<8)&(span.max(1)>.055)]
            point=np.rint((near[:,:,:2]-[x0,y0])*[sx,sy]).astype(int).reshape(-1,6).tolist()
            for xy,layer in zip(point,(near[:,:,2].mean(1)>.82).astype(int)):
                brush[layer].polygon(xy,fill=255)
            shadowFaces+=len(point)
        avgZ=a[:,:,2].mean(1)
        luminous=(a[:,:,11].mean(1)>.18)&(avgZ<(5 if upper else 24))&(avgZ>=0)
        if not upper and data.get('station_walk'):
            # Shield the ground hall from the platform canopy lighting.
            luminous&=~((a[:,:,0].mean(1)>109)&(a[:,:,1].mean(1)>-5)&(a[:,:,1].mean(1)<14)&(avgZ>8)&(avgZ<13))
        a=a[luminous]
        if not len(a):continue
        p=a.mean(1)
        area=.5*np.linalg.norm(np.cross(a[:,1,:3]-a[:,0,:3],a[:,2,:3]-a[:,0,:3]),axis=1)
        light=(np.minimum(7,area)*np.minimum(3,p[:,11])/(1+np.square(p[:,2]/8)))[:,None]
        if m['name']=='GlowRun_solid':
            # Time mean of max(0,cos(x))^6 over a full turn is 5/32.
            phases=(p[:,6]<=-5)&(p[:,6]>=-6)&(p[:,7]==1)
            light[phases]*=.62+.95*5/32
        tint=np.square(p[:,8:11])
        if m['material']=='print':
            # Triangles have neutral white vertex colour. Sample each luminous panel's
            # artwork instead; a neutral field would wash out adjoining facades.
            u,v=np.clip((p[:,6:8]*128).astype(int),0,127).T
            pigment=atlas[v,u]**2.2
            bright=pigment.max(1,keepdims=True)
            tint*=np.clip(pigment*1.4-.34*pigment.mean(1,keepdims=True),.002,1)
            tint*=.22+np.minimum(1,bright*3)
        scatter(p,tint*light)
    for l in data['lights']:
        x,y,z=l['position']
        if upper and not (level<=z<level+5):continue
        if not upper and data.get('station_walk') and x>109 and -5<y<14 and 8<z<13:continue
        scatter(np.asarray([l['position']]),np.square([l['rgb']])*l['power']*2.3)
    glow=np.zeros_like(field)
    for metres,gain in ([(1.15,.54),(2.6,.72)] if upper else [(.8,.61),(3.4,.92)]):
        glow+=gaussian_filter(field,(sy*metres,sx*metres,0))*sx*sy*gain
    if upper:occ=np.full((ny,n),.92,dtype='f4')
    else:
        mask=(exclusion(data,n,ny)>0).astype('f4')
        occ=1-.29*gaussian_filter(mask,(.8*sy,.8*sx))-.22*gaussian_filter(mask,(3.2*sy,3.2*sx))
    for stencil,(size,amt) in zip(contacts,[(.18,.69),(.50,.43)]):
        contact=gaussian_filter(np.asarray(stencil,dtype='f4')/255,(sy*size,sx*size))
        occ*=1-contact*amt
    rgba=np.empty((ny,n,4),'u1')
    rgba[:,:,:3]=np.rint(255*(1-np.exp(-glow)))
    rgba[:,:,3]=np.rint(255*occ)
    Image.fromarray(rgba[::-1]).save(CITY/('Lighting/Upper.png' if upper else 'Lighting/Spill.png'))
    return dict(size=[n,ny],domain=domain,max=int(rgba[:,:,:3].max()),contactFaces=shadowFaces,elevation=level)


def commuter_mesh(label,parts,walker):
    # Preserve all 12 original floats. Pack the local joint height and swing in
    # TEXCOORD2 so the five rigid groups cost only one draw per walking person.
    pose={'legL':(.80,.39),'legR':(.80,-.39),'armL':(1.39,-.31),'armR':(1.39,.31),'body':(0.,0.)}
    assert set(key for key,_ in parts)==set(pose)
    chunks=[]
    for key,raw in parts:
        ordered=raw[:,[0,2,1,3,5,4,6,7,8,9,10,11]]
        chunks.append(np.column_stack((ordered,np.tile(np.array(pose[key],dtype='f4'),(len(raw),1)))))
    data=np.ascontiguousarray(np.concatenate(chunks),dtype='<f4')
    verts,ix=np.unique(data.view('V56').reshape(-1),return_inverse=True)
    vector=[b-a for a,b in zip(walker['start'],walker['end'])]
    return mesh(label,verts.view('<f4').reshape(-1,14),ix.reshape(-1,3)[:,[0,2,1]],(3,3,0,0,2,4,2),np.array(xyz(vector)))
