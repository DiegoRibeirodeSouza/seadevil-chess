"""blender -b -P leves.py -- CONJUNTO FACES  ->  leves/CONJUNTO-PEÇA.npz (posição, normal, ouro, faces)"""
import bpy, sys, os, traceback, numpy as np
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:];conj, alvo = A[0], int(A[1])
C = os.path.expanduser('~/Documentos/seadevil-pecas-codex/madeira-3d/trabalho/')
def nova(v, f):
    me = bpy.data.meshes.new('m');me.vertices.add(len(v));me.vertices.foreach_set('co', v.ravel())
    me.loops.add(f.size);me.loops.foreach_set('vertex_index', f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3))
    me.update(calc_edges=True);me.validate();o = bpy.data.objects.new('m', me);bpy.context.scene.collection.objects.link(o);return o
def tira(me, nome, n, t='f'):
    a = np.empty(n, t);return a
try:
    os.makedirs('leves', exist_ok=True)
    for k in (A[2] if len(A) > 2 else 'KQRBNP'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        d = np.load(f'malhas/{conj}-{k}.npz');v, f, n, g = d['v'], d['f'], d['n'], d['ouro']
        # Solda os anéis repetidos nas emendas do perfil: sem isso a simplificação abriria frestas.
        _, um, inv = np.unique(np.round(v * 2000).astype(int), axis=0, return_index=True, return_inverse=True);v0, n0, g0 = v, n, g
        v, g, f = v[um], g[um], inv.ravel()[f];f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        # Cada corpo solto (torneado, cruz, crina, barbatana) tem a sua cota de faces, para um não comer a do outro.
        from mathutils.bvhtree import BVHTree
        pai = np.arange(len(v))
        while True:
            novo = pai.copy();m0 = pai[f].min(1)
            for j in range(3):np.minimum.at(novo, f[:, j], m0)
            novo = novo[novo]
            if (novo == pai).all():break
            pai = novo
        ids, qual = np.unique(pai[f[:, 0]], return_inverse=True)
        area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1);tot = np.array([area[qual == i].sum() for i in range(len(ids))])
        cota = alvo * np.sqrt(tot) / np.sqrt(tot).sum()
        VV, FF, b0 = [], [], 0
        for i in range(len(ids)):
            fi = f[qual == i];u, inv = np.unique(fi, return_inverse=True);vi, fi = v[u], inv.reshape(-1, 3);gi = g[u]
            o = nova(vi, fi);q = gi[fi];mud = np.ptp(q, axis=1) > .15;p = np.zeros(len(vi), bool);p[fi[mud].ravel()] = True
            vg = o.vertex_groups.new(name='g');vg.add(np.nonzero(p)[0].tolist(), 1., 'REPLACE');vg.add(np.nonzero(~p)[0].tolist(), .0, 'REPLACE')
            m = o.modifiers.new('d', 'DECIMATE');m.ratio = min(1, cota[i] / len(fi))
            if mud.any() and len(A) > 3:m.vertex_group = 'g';m.invert_vertex_group = True;m.vertex_group_factor = float(A[3]) if len(A) > 3 else .02
            w = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();w.calc_loop_triangles()
            V = np.empty(len(w.vertices) * 3, 'f4');w.vertices.foreach_get('co', V);F = np.empty(len(w.loop_triangles) * 3, 'i4');w.loop_triangles.foreach_get('vertices', F)
            VV.append(V.reshape(-1, 3));FF.append(F.reshape(-1, 3) + b0);b0 += len(VV[-1])
        V, F = np.vstack(VV), np.vstack(FF)
        t = BVHTree.FromPolygons(V.tolist(), F.tolist());err = [t.find_nearest(c)[3] for c in v0[::max(1, len(v0) // 9000)].tolist()]
        v, n, g = v0, n0, g0
        kd = KDTree(len(v))
        for i, c in enumerate(v):kd.insert(c, i)
        kd.balance()
        # normal da malha fina mais próxima, preferindo a que olha para o mesmo lado da face
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]);vn = np.zeros_like(V)
        for j in range(3):np.add.at(vn, F[:, j], fn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]
        N = np.empty_like(V);G = np.empty(len(V), 'f4')
        for i, c in enumerate(V):
            viz = kd.find_n(c, 6);j = max(viz, key=lambda t:n[t[1]] @ vn[i] - 2 * t[2])[1];N[i] = n[j];G[i] = g[viz[0][1]]
        np.savez_compressed(f'leves/{conj}-{k}.npz', v=V, n=N, ouro=G, f=F);print('LEVE', conj, k, len(V), len(F), 'corpos', len(ids), 'desvio mm: máx', round(max(err), 3), 'médio', round(float(np.mean(err)), 4), flush=True)
except:traceback.print_exc()
finally:sys.stdout.flush();os._exit(0)
