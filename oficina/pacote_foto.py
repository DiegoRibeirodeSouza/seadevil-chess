"""blender -b -P pacote_foto.py -- CONJUNTO : 3d/pecas -> Gambito/arte/malhas/CONJUNTO.bin, no formato SDC2.
Igual ao SDC1 (pacote3d.py), com 16 bytes por vértice: os dois últimos números são o lugar na textura (uint16)."""
import bpy, bmesh, sys, os, traceback, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
conj = sys.argv[sys.argv.index('--') + 1];H = os.path.expanduser('~/Documentos/')
def malha(nome, v, uv, f):
    q, inv = np.unique(np.round(v * 2048).astype(int), axis=0, return_inverse=True);inv = inv.ravel();g = inv[f];ok = (g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2]);f, g = f[ok], g[ok]
    me = bpy.data.meshes.new(nome);me.from_pydata((q / 2048).tolist(), [], g.tolist());l = me.uv_layers.new(name='uv')
    # from_pydata pode mudar a ordem dos cantos? Não: um canto por índice, na ordem das faces.
    l.data.foreach_set('uv', uv[f].astype('f4').ravel());o = bpy.data.objects.new(nome, me);bpy.context.scene.collection.objects.link(o);return o
try:
    cab, corpo = [], [];nr = 32;i = np.arange(nr) + .5;ph = i * 2.399963;D0 = np.c_[np.sqrt(i / nr) * np.cos(ph), np.sqrt(i / nr) * np.sin(ph), np.sqrt(1 - i / nr)]
    for k in 'KQRBNP':
        p = H + f'seadevil-pecas-vertex/3d/pecas/{conj}-{k}.npz'
        if not os.path.exists(p):p = H + f'seadevil-pecas-vertex/3d/pecas/{conj}-P.npz';print('FALTA', k)
        bpy.ops.wm.read_factory_settings(use_empty=True);d = np.load(p);o = malha(k, d['v'], d['uv'], d['f'])
        if len(d['fenda']):
            x0, z0, x1, z1, m, cu, cv = d['fenda'];u = np.array([x1 - x0, z1 - z0]);L = np.hypot(*u);u /= L;n = np.array([-u[1], u[0]]);a = np.linspace(0, np.pi, 13)
            c = [np.array([x0, z0]) + m * (np.cos(t) * n - np.sin(t) * u) for t in a];c = [np.array([x0, z0]) + n * m + u * 30] + c + [np.array([x0, z0]) - n * m + u * 30];N = len(c)
            v = np.array([(q[0], s, q[1]) for s in (-30, 30) for q in c]);f = [(j, (j + 1) % N, N + (j + 1) % N) for j in range(N)] + [(j, N + (j + 1) % N, N + j) for j in range(N)] + [(0, j + 1, j) for j in range(1, N - 1)] + [(N, N + j, N + j + 1) for j in range(1, N - 1)]
            w = malha('corte', v, np.tile([[cu, cv]], (len(v), 1)), np.array(f))
            for x in (o, w):
                b = bmesh.new();b.from_mesh(x.data);bmesh.ops.recalc_face_normals(b, faces=b.faces);b.to_mesh(x.data);b.free()
            mo = o.modifiers.new('c', 'BOOLEAN');mo.object = w;mo.operation = 'DIFFERENCE';mo.solver = 'EXACT'
        dg = bpy.context.evaluated_depsgraph_get();me = bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();o.data = me
        b = bmesh.new();b.from_mesh(me);aberta = sum(not e.is_manifold for e in b.edges)
        if k != 'R' and not aberta:bmesh.ops.recalc_face_normals(b, faces=b.faces)
        b.to_mesh(me);b.free();bpy.context.view_layer.objects.active = o;o.select_set(True);me.set_sharp_from_angle(angle=.75);bpy.ops.object.shade_smooth(keep_sharp_edges=True)
        me.calc_loop_triangles();L = len(me.loops);vi = np.empty(L, 'i4');me.loops.foreach_get('vertex_index', vi);v = np.empty(len(me.vertices) * 3, 'f4');me.vertices.foreach_get('co', v);v = v.reshape(-1, 3)[vi]
        n = np.empty(L * 3, 'f4');me.corner_normals.foreach_get('vector', n);n = n.reshape(-1, 3);uv = np.empty(L * 2, 'f4');me.uv_layers[0].data.foreach_get('uv', uv);uv = uv.reshape(-1, 2);f = np.empty(len(me.loop_triangles) * 3, 'i4');me.loop_triangles.foreach_get('loops', f)
        _, j, inv = np.unique(np.c_[np.round(v * 256), np.round(n * 40), np.round(uv * 8192)].astype(int), axis=0, return_index=True, return_inverse=True);v, n, uv, f = v[j], n[j], uv[j], inv.ravel()[f].reshape(-1, 3)
        n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None];t = BVHTree.FromPolygons(v.tolist(), f.tolist());ao = np.empty(len(v))
        a = np.where((abs(n[:, 0]) < .8)[:, None], [1., 0, 0], [0, 1., 0]);u = np.cross(n, a);u /= np.linalg.norm(u, axis=1)[:, None];w = np.cross(n, u)
        for j in range(len(v)):
            D = D0[:, :1] * u[j] + D0[:, 1:2] * w[j] + D0[:, 2:] * n[j];q0 = v[j] + n[j] * .25;s = 0.
            for d_ in D:
                q = max(0., 1 + q0[2] / d_[2] / 34) * .75 if d_[2] < -1e-3 else 0.
                h = t.ray_cast(Vector(q0), Vector(d_), 22)[3];s += q if h is None else max(q, 1 - h / 22)
            ao[j] = 1 - s / nr
        c = v[f].mean(1);f = f[np.lexsort((np.arctan2(c[:, 1], c[:, 0]), np.round(c[:, 2] / 2)))];assert len(v) < 65536, len(v)
        B = np.zeros(len(v), dtype=[('p', '<i2', 3), ('m', 'u1', 2), ('n', '<u4'), ('t', '<u2', 2)]);B['p'] = np.round(v * 256);B['m'][:, 1] = np.round(ao.clip(0, 1) * 255);B['t'] = np.round(uv.clip(0, 1) * 65535)
        q = np.round(n * 511).astype(np.int64) & 1023;B['n'] = (q[:, 0] | q[:, 1] << 10 | q[:, 2] << 20).astype('u4');I = f.astype('<u2').tobytes();I += b'\0' * (-len(I) % 4)
        cab += [len(v), f.size];corpo += [B.tobytes(), I];print('PACOTE', conj, k, len(v), len(f), 'abertas', aberta, 'altura %.1f' % v[:, 2].max(), 'ao %.2f' % ao.mean(), flush=True)
    b = b'SDC2' + np.array(cab, '<u4').tobytes() + b''.join(corpo);open(H + f'Gambito/arte/malhas/{conj}.bin', 'wb').write(b);print('PRONTO', conj, len(b))
except:traceback.print_exc()
finally:sys.stdout.flush();os._exit(0)
