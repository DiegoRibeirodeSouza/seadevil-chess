"""blender -b --factory-startup -t 3 -P torno.py -- prova|final|arquivo [wK bK ...]"""
import os,sys,math
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=Path(__file__).resolve().parent
sys.path.insert(0,str(A))
sys.dont_write_bytecode=True
import desenha as D
args=sys.argv[sys.argv.index('--')+1:]
modo=args[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.threads_mode='FIXED'
S.render.threads=3
Z=1.04
RAD=dict(zip(D.ORDEM,[.685,.742,.749,.687,.651,.91]))
NOMES=dict(zip(D.ORDEM,['Rei','Dama','Torre','Bispo','Cavalo','Peão']))
def liga(me,n):
    o=bpy.data.objects.new(n,me)
    S.collection.objects.link(o)
    return o
def objeto(n,v,f):
    me=bpy.data.meshes.new(n)
    me.from_pydata(v,[],f)
    me.update()
    return liga(me,n)
def aplica(o):
    dg=bpy.context.evaluated_depsgraph_get()
    novo=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data=novo
def bisel(o,r):
    m=o.modifiers.new('Arestas polidas','BEVEL')
    m.width=r
    m.segments=4
    m.angle_limit=.46
    m.use_clamp_overlap=False
    m.harden_normals=True
    aplica(o)
    return o
def curva(p):
    v=[np.array(p[0][-2:],float)]
    for q in p[1:]:
        a=v[-1]
        if q[0]=='L':
            v.append(np.array(q[1:],float))
        else:
            b,c,e=np.array(q[1:],float).reshape(3,2)
            n=max(8,int(np.linalg.norm(e-a)*.9))
            v.extend((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*e for t in np.linspace(0,1,n+1)[1:])
    return v
def torno(k,p,N=112):
    c=curva(p)
    v=[(0,0,(90-c[0][1])*Z)]
    f=[(0,1+(j+1)%N,1+j) for j in range(N)]
    for i,(r,y) in enumerate(c[1:-1]):
        for j in range(N):
            a=math.tau*j/N
            v.append((r*RAD[k]*math.cos(a),r*RAD[k]*math.sin(a),(90-y)*Z))
            u=1+i*N+j
            w=1+i*N+(j+1)%N
            if i: f.append((u-N,w-N,w,u))
    h=len(v)
    v.append((0,0,(90-c[-1][1])*Z))
    f.extend((h-N+j,h-N+(j+1)%N,h) for j in range(N))
    return objeto(NOMES[k],v,f)
def bola(x,y,z,r):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36,ring_count=22,radius=r)
    o=bpy.context.object
    for vert in o.data.vertices: vert.co+=Vector((x,y,z))
    return o
def cruz():
    v=[(x*.78,y,(90-h)*Z) for y in (-2.6,2.6) for x,h in D.CRUZ]
    n=len(v)//2
    f=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    f.extend((j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n))
    return bisel(objeto('Cruz',v,f),.66)
def coroa():
    # Copa oca e festonada. Cada ponta é arredondada e termina numa pérola.
    N=224
    v=[];f=[]
    for j in range(N):
        a=math.tau*j/N
        onda=(1+math.cos(8*a))*.5
        h=58.4+onda**2*(11+2*math.sin(a)**2)
        r=20.6+5.1*onda**1.6
        for raio,z in [(16.8,54.7),(18.6,56),(r-.5,h-.8),(r-.65,h),(r-1.15,h+.4),
                        (r-2.9,h+.4),(r-3.4,h),(r-3.5,h-.7),(14.5,55.9),(14,54.7)]:
            v.append((raio*math.cos(a),raio*math.sin(a),z))
        for l in range(10):
            u=j*10+l;w=((j+1)%N)*10+l
            f.append((u,w,w-l+(l+1)%10,u-l+(l+1)%10))
    pecas=[objeto('Coroa',v,f)]
    for a in np.arange(8)*math.pi/4:
        pecas.append(bola(23.6*math.cos(a),23.6*math.sin(a),69.5+2*math.sin(a)**2,3.35))
    pecas+=[torno('q',[('M',0,37),('L',19,37),('C',19,26,6,26,5,17),('L',4,14),('L',0,14)]),
            bola(0,0,(90-D.PONTAS[2][1])*Z,4.9)]
    return pecas
def ameia(a):
    v=[];f=[]
    for j in range(13):
        t=a+(j-6)*.049
        for r,y in [(30,37.8),(30,25),(19,25),(19,37.8)]:
            v.append((r*RAD['r']*math.cos(t),r*RAD['r']*math.sin(t),(90-y)*Z))
        if j:
            for l in range(4):
                u=(j-1)*4+l;w=(j-1)*4+(l+1)%4
                f.append((u,u+4,w+4,w))
    f+=[(0,1,2,3),(51,50,49,48)]
    return bisel(objeto('Ameia',v,f),.48)
def fenda(o):
    # O corte é um prisma. As três faces internas recebem normais planas.
    bpy.ops.mesh.primitive_cube_add(size=1)
    c=bpy.context.object
    a=np.array([-2*RAD['b'],0,46*Z])
    u=Vector((15.5*RAD['b'],0,14*Z)).normalized()
    c.scale=(32,70,3.65)
    c.location=Vector(a)+16*u
    c.rotation_euler=(0,-math.atan2(u.z,u.x),0)
    m=o.modifiers.new('Fenda','BOOLEAN')
    m.operation='DIFFERENCE';m.object=c;m.solver='EXACT'
    aplica(o)
    bpy.data.objects.remove(c,do_unlink=True)
    bm=bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.085)
    bmesh.ops.triangulate(bm,faces=[p for p in bm.faces if len(p.verts)>4],ngon_method='BEAUTY')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    for p in o.data.polygons:
        if abs(p.normal.y)<1e-5 and abs(p.normal.x)>.3:
            p.use_smooth=False
def modelo(k):
    p=D.PERFIS[k].copy()
    # Filete abaulado no pé, remate sob a coroa e molduras nas golas.
    r=p[1][1]
    p[2:3]=[('C',r+3,90,r+3.5,82.9,r+.3,82.45),
            ('C',r-.6,82.35,r-.55,82.05,r,82)]
    if k=='k':
        p[-1:]=[('C',30,30,29,29.5,28.8,29.4),('C',27.8,29.1,27.7,28.8,28.5,28.5),
                ('C',26,24,13,22,0,22)]
    if k=='r':
        p[5:]=[('L',25,73),('C',28,73,28,70.5,25,70.5),('L',22,48),
               ('C',25,48,26,46,26,45.5),('L',30,43),('L',30,37),
               ('L',18,37),('L',17,40),('L',0,40)]
    if k=='p':
        p[-1:]=[('C',12,65,12,63,9.8,63),('C',23,55,18,36,0,36)]
    if k=='n':
        p[4:]=[('C',r-1,80.5,r-2,80,r-3,80),('L',0,80)]
    if k=='b':
        p[-2:]=[('C',27,44,19,31,4,23),('C',13,19,9,11,0,11)]
        p=[tuple([q[0]]+[x*.895 if j%2==0 and x>23 else x for j,x in enumerate(q[1:])]) if i<5 else q for i,q in enumerate(p)]
    o=torno(k,p)
    partes=[o]
    if k=='b': fenda(o)
    if k=='k': partes.extend([cruz(),torno(k,[('M',0,23),('L',8,23),('C',10,23,10,20,7,20),('L',0,20)])])
    if k=='q': partes+=coroa()
    if k=='r': partes+=[ameia(math.tau*j/6+math.pi/6) for j in range(6)]
    if k=='n':
        with np.load(A/'cavalo.npz') as malha:
            cab=malha['v']*[RAD[k],.677,Z]
            q=objeto('Cabeça',cab.tolist(),malha['f'].tolist())
        # A grade implícita pode ligar duas mechas por uma aresta
        # microscópica. Unir apenas as extremidades dessas arestas.
        bm=bmesh.new()
        bm.from_mesh(q.data)
        ambiguas=[e for e in bm.edges if len(e.link_faces)>2]
        if ambiguas:
            assert all(e.calc_length()<.04 for e in ambiguas)
            bmesh.ops.remove_doubles(bm,verts=[v for e in ambiguas for v in e.verts],dist=.04)
        assert all(e.is_manifold for e in bm.edges)
        bm.to_mesh(q.data)
        bm.free()
        q.data.update()
        m=q.modifiers.new('Alisar','SMOOTH')
        m.factor=.65;m.iterations=5
        aplica(q)
        partes.append(q)
    for obj in partes:
        me=obj.data
        for pol in me.polygons:
            pol.use_smooth=not (k=='b' and abs(pol.normal.y)<1e-5 and abs(pol.normal.x)>.3)
        me.set_sharp_from_angle(angle=.59)
        me.update()
    bpy.ops.object.select_all(action='DESELECT')
    for obj in partes: obj.select_set(True)
    bpy.context.view_layer.objects.active=o
    if len(partes)>1: bpy.ops.object.join()
    o.name=NOMES[k]
    o.data.name=NOMES[k]
    return o
def madeira(claro):
    m = bpy.data.materials.new('Buxo' if claro else 'Ébano');m.use_nodes = True;t = m.node_tree;b = t.nodes['Principled BSDF'];co = t.nodes.new('ShaderNodeTexCoord');mp = t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value = (.106, .106, .009);mp.inputs['Rotation'].default_value = (.12, .08, 0)
    n = t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value = 2.2;n.inputs['Detail'].default_value = 7;w = t.nodes.new('ShaderNodeTexWave');w.inputs['Scale'].default_value = 1.1;w.inputs['Distortion'].default_value = 9;w.inputs['Detail'].default_value = 3
    r = t.nodes.new('ShaderNodeValToRGB');k = ((.36, .166, .052), (.71, .434, .183)) if claro else ((.011, .006, .005), (.055, .026, .019));mi = t.nodes.new('ShaderNodeMath');mi.operation = 'MULTIPLY_ADD';mi.inputs[1].default_value = .13;t.links.new(w.outputs['Fac'], mi.inputs[0])
    t.links.new(co.outputs['Object'], mp.inputs[0]);t.links.new(mp.outputs[0], n.inputs['Vector']);t.links.new(mp.outputs[0], w.inputs['Vector']);t.links.new(n.outputs['Fac'], mi.inputs[2]);t.links.new(mi.outputs[0], r.inputs[0]);t.links.new(r.outputs[0], b.inputs['Base Color'])
    for e, c, p in zip(r.color_ramp.elements, k, (.38, .78)):e.color = (*c, 1);e.position = p
    b.inputs['Roughness'].default_value = .34;b.inputs['Coat Weight'].default_value = .18;b.inputs['Coat Roughness'].default_value = .24;return m

def mira(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def estudio():
    for nome,p,energia,tam,cor in [
         ('Janela',(-170,-148,232),860000,126,(1,.92,.82)),
         ('Preenchimento',(140,-135,112),206000,135,(.84,.92,1)),
         ('Recorte',(85,112,164),850000,96,(1,.95,.9)),
         ('Rebatedor',(-100,10,45),48000,95,(.85,.92,1))]:
        l=bpy.data.lights.new(nome,'AREA')
        l.shape='RECTANGLE';l.energy=energia;l.size=tam*.64;l.size_y=tam*1.3;l.color=cor
        o=liga(l,nome);o.location=p;mira(o,(0,0,40))
    w=bpy.data.worlds.new('Ateliê')
    S.world=w;w.use_nodes=True
    w.node_tree.nodes['Background'].inputs[0].default_value=(.52,.54,.59,1)
    w.node_tree.nodes['Background'].inputs[1].default_value=.29
    c=bpy.data.cameras.new('Frente');c.type='ORTHO';c.ortho_scale=103.5
    cam=liga(c,'Frente');S.camera=cam
    c.clip_end=3000
    S.render.engine='CYCLES'
    S.cycles.samples=32 if modo=='prova' else 256
    S.cycles.sample_clamp_indirect=2.5
    S.cycles.sample_clamp_direct=6
    S.cycles.max_bounces=4;S.cycles.use_denoising=False;S.cycles.use_preview_denoising=False
    S.cycles.use_adaptive_sampling=False
    S.render.film_transparent=True
    S.render.image_settings.file_format='PNG'
    S.render.image_settings.color_mode='RGBA'
    S.render.resolution_x=S.render.resolution_y=176 if modo=='prova' else 320
    S.render.resolution_percentage=100
    S.view_settings.view_transform='AgX'
    S.view_settings.look='AgX - Medium High Contrast'
    return cam

def fotos():
    for chave in args[1:] or [cor+k.upper() for cor in 'wb' for k in D.ORDEM]:
        cor,k=chave.lower()
        for letra,obj in modelos.items(): obj.hide_render=letra!=k
        obj=modelos[k]
        obj.data.materials.clear()
        obj.data.materials.append(cores[cor])
        obj.rotation_euler.z=math.radians(dict(n=14,b=-3,r=9,q=0).get(k,0))
        cam.data.ortho_scale=dict(k=103,q=104,n=105,b=106,r=106,p=104).get(k)
        h=dict(k=42.2,q=42.4,n=43.6,b=43.9,r=43,p=31.3)[k]
        cam.location=(0,-500,h+100)
        mira(cam,(0,0,h))
        S.render.filepath=str(A/'provas'/f'{modo}-{chave}.png')
        bpy.ops.render.render(write_still=True)
        obj.rotation_euler.z=0
modelos={k:modelo(k) for k in D.ORDEM}
cores={c:madeira(c=='w') for c in 'wb'}
cam=estudio()
if modo in ('prova','final'): fotos()

def guardar():
    # Cena editável. As coordenadas locais ficam centradas no pé de cada peça.
    for i,k in enumerate('kqbnrp'):
        o=modelos[k]
        o.location.x=(i-2.5)*64
        o.data.materials.append(cores['w' if i<3 else 'b'])
        o.data.materials.append(cores['b' if i<3 else 'w'])
        o.rotation_euler.z=math.radians(dict(n=14,b=-3,r=9,q=0).get(k,0))
    cam.data.ortho_scale=400
    cam.location=(0,-500,144)
    mira(cam,(0,0,44))
    S.render.resolution_x=1920;S.render.resolution_y=600
    S.render.filepath='//buxo-atelier.png'
    S.name='Buxo'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=modelos['k']
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=10
            space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
    for cor,rgb in [('w',(.66,.38,.15)),('b',(.06,.032,.023))]:
        cores[cor].diffuse_color=(*rgb,1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(A/'entrega/buxo.blend'),compress=True)

def oclusao(v,f,n):
    # Amostragem determinística no hemisfério da normal.
    bv=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    e=np.eye(3)[np.argmin(abs(n),axis=1)]
    u=np.cross(n,e)
    u/=np.linalg.norm(u,axis=1)[:,None]
    w=np.cross(n,u)
    ao=np.ones(len(n))
    origens=[Vector(p) for p in v+.18*n]
    total=20
    for j in range(total):
        a=j*2.39996323
        h=(j+.5)/total
        d=(u*np.cos(a)+w*np.sin(a))*np.sqrt(h)+n*np.sqrt(1-h)
        fundo=np.maximum(0,1+(v[:,2]+.18*n[:,2])/np.minimum(-1e-6,d[:,2])/32)*.72
        hit=np.fromiter((bv.ray_cast(o,Vector(r),21)[3] or 21 for o,r in zip(origens,d)),float)
        ao-=np.maximum(fundo,1-hit/21)/total
    return np.clip(ao,0,1)

def empacota(k,o):
    if k=='n':
        # Só a cópia para WebGL perde subdivisões.
        m=o.modifiers.new('Redução para WebGL','DECIMATE')
        m.ratio=.255
        aplica(o)
    me=o.data
    me.calc_loop_triangles()
    def matriz(campo,chave,q,tipo):
        x=np.empty(len(campo)*q,tipo)
        campo.foreach_get(chave,x)
        return x.reshape(-1,q)
    pos=matriz(me.vertices,'co',3,'f4')
    vi=matriz(me.loops,'vertex_index',1,'i4').ravel()
    coord=np.rint(pos[vi]*256).astype(int)
    norm=matriz(me.corner_normals,'vector',3,'f4').astype(float)
    norm/=np.linalg.norm(norm,axis=1)[:,None]
    q=np.rint(norm*511).astype(int)
    _,idx,inv=np.unique(np.c_[coord,q],axis=0,return_index=True,return_inverse=True)
    f=inv.ravel()[matriz(me.loop_triangles,'loops',3,'i4')]
    v=coord[idx]
    n=norm[idx]
    a,b,c=v[f].transpose(1,0,2)
    ok=np.any(np.cross(b-a,c-a)!=0,axis=1)
    f=f[ok]
    usados,compacto=np.unique(f,return_inverse=True)
    v=v[usados];n=n[usados];f=compacto.reshape(-1,3)
    assert len(v)<65535
    ao=oclusao(v/256,f,n)
    dados=np.zeros(len(v),dtype=[('p','<i2',3),('m','u1',2),('n','<u4')])
    dados['p']=v;dados['m'][:,1]=np.rint(ao*255)
    x,y,z=(np.rint(n*511).astype(int)&1023).T
    dados['n']=x|(y<<10)|(z<<20)
    indices=f.astype('<u2').tobytes()
    print(k,len(v),len(f),'altura',v[:,2].max()/256,'raio',np.linalg.norm(v[:,:2],axis=1).max()/256,flush=True)
    return [len(v),f.size],dados.tobytes()+indices+bytes((-len(indices))%4)
if modo=='arquivo':
    guardar()
    cab=[];blocos=[]
    for k,o in modelos.items():
        cont,corpo=empacota(k,o)
        cab.extend(cont);blocos.append(corpo)
    (A/'entrega/buxo.bin').write_bytes(b'SDC1'+np.array(cab,'<u4').tobytes()+b''.join(blocos))
