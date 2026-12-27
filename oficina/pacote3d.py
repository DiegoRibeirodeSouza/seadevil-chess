"""blender -b -P pacote3d.py -- CONJUNTO FACES : malhas/ -> leves/ com sombra de contato -> Gambito/arte/malhas/CONJUNTO.bin
Formato: 'SDC1', depois por peça KQRBNP: nº de vértices, nº de índices; depois, por peça, vértices (12 bytes) e índices de 16 bits.
Vértice: x, y, z em 1/256 mm (int16), ouro e luz ambiente (2 bytes), normal 10-10-10."""
import bpy, sys, os, traceback, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:];conj = A[0]
C = os.path.expanduser('~/Documentos/seadevil-pecas-codex/madeira-3d/trabalho/')
SAIDA = os.path.expanduser('~/Documentos/Gambito/arte/malhas/')
def codex(k):
    """Os modelos de madeira do Codex, do STL, com a mesma quebra de aresta que ele usou."""
    bpy.ops.wm.read_factory_settings(use_empty=True);os_ = []
    for sx in ([k, 'busto'] if k == 'N' else [k]):
        bpy.ops.wm.stl_import(filepath=(C + {'K': 'ajuste2/novos/', 'Q': 'ajuste1/novos/'}.get(k, '')) + conj + '-' + sx + '.stl');o = bpy.context.object;ru = conj == 'entalhe'
        if not ru:
            if sx != 'busto':o.data.set_sharp_from_angle(angle=.56)
            bpy.ops.object.shade_smooth(keep_sharp_edges=True)
        n = len(o.data.polygons);alvo = 16000 if sx == 'busto' else 9000
        if n > alvo:
            m = o.modifiers.new('d', 'DECIMATE');m.ratio = alvo / n
        if sx != 'busto' or ru:
            m = o.modifiers.new('b', 'BEVEL');m.width = .28 if ru else .135;m.segments = 1;m.limit_method = 'ANGLE';m.angle_limit = .31 if ru else .61;m.harden_normals = True
        os_.append(o)
    V, N, F, G = [], [], [], [];b = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for o in os_:
        w = o.evaluated_get(dg).to_mesh();w.calc_loop_triangles();L = len(w.loops)
        vi = np.empty(L, 'i4');w.loops.foreach_get('vertex_index', vi);v = np.empty(len(w.vertices) * 3, 'f4');w.vertices.foreach_get('co', v);v = v.reshape(-1, 3)[vi]
        n = np.empty(L * 3, 'f4');w.corner_normals.foreach_get('vector', n);n = n.reshape(-1, 3)
        f = np.empty(len(w.loop_triangles) * 3, 'i4');w.loop_triangles.foreach_get('loops', f)
        q = np.c_[np.round(v * 256), np.round(n * 60)].astype(int);u, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
        V.append(v[i]);N.append(n[i]);F.append(inv.ravel()[f].reshape(-1, 3) + b);b += len(i)
    V, N, F = map(np.vstack, (V, N, F));return V, N, np.zeros(len(V)), F
try:
    os.makedirs(SAIDA, exist_ok=True);cab, corpo = [], []
    rg = np.random.default_rng(3);nr = 40
    i = np.arange(nr) + .5;ct = np.sqrt(1 - i / nr);st = np.sqrt(i / nr);ph = i * 2.399963
    H = np.c_[st * np.cos(ph), st * np.sin(ph), ct]
    for k in 'KQRBNP':
        if conj in ('staunton', 'entalhe'):v, n, g, f = codex(k)
        else:d = np.load(f'leves/{conj}-{k}.npz');v, n, g, f = d['v'], d['n'], d['ouro'], d['f']
        n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        t = BVHTree.FromPolygons(v.tolist(), f.tolist());ao = np.empty(len(v))
        for j in range(len(v)):
            nn = n[j];a = np.array([1., 0, 0]) if abs(nn[0]) < .8 else np.array([0, 1., 0]);u = np.cross(nn, a);u /= np.linalg.norm(u);w = np.cross(nn, u)
            D = H[:, :1] * u + H[:, 1:2] * w + H[:, 2:] * nn;o = v[j] + nn * .25;s = 0.
            for d_ in D:
                # O tabuleiro (z = 0) também tapa luz, mais quanto mais perto.
                q = 0.
                if d_[2] < -1e-3:q = max(0., 1 + o[2] / d_[2] / 34) * .75
                h = t.ray_cast(Vector(o), Vector(d_), 22)[3]
                if h is not None:q = max(q, 1 - h / 22)
                s += q
            ao[j] = 1 - s / nr
        # ordem das faces boa para a placa (Morton por altura e ângulo)
        c = v[f].mean(1);f = f[np.lexsort((np.arctan2(c[:, 1], c[:, 0]), np.round(c[:, 2] / 2)))]
        assert len(v) < 65536
        B = np.zeros(len(v), dtype=[('p', '<i2', 3), ('m', 'u1', 2), ('n', '<u4')])
        B['p'] = np.round(v * 256);B['m'][:, 0] = np.round(np.clip(g, 0, 1) * 255);B['m'][:, 1] = np.round(np.clip(ao, 0, 1) * 255)
        q = np.round(n * 511).astype(np.int64) & 1023;B['n'] = (q[:, 0] | q[:, 1] << 10 | q[:, 2] << 20).astype('u4')
        I = f.astype('<u2').tobytes();I += b'\0' * (-len(I) % 4)
        cab += [len(v), f.size];corpo += [B.tobytes(), I];print('PACOTE', conj, k, len(v), len(f), round(float(v[:, 2].max()), 1), 'ao', round(float(ao.min()), 2), round(float(ao.mean()), 2), flush=True)
    b = b'SDC1' + np.array(cab, '<u4').tobytes() + b''.join(corpo);open(SAIDA + conj + '.bin', 'wb').write(b);print('PRONTO', conj, len(b), flush=True)
except:traceback.print_exc()
finally:sys.stdout.flush();os._exit(0)
