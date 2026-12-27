"""blender -b -P bronze.py : os STL de bronze do Codex -> leves/bronze-PEÇA.npz, com as arestas vivas preservadas."""
import bpy, os, sys, traceback, numpy as np
C = os.path.expanduser('~/Documentos/seadevil-pecas-codex/realista/malhas/')
try:
    for k in 'KQRBNP':
        bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.stl_import(filepath=C + k + '.stl');o = bpy.context.object;me = o.data
        import bmesh
        b = bmesh.new();b.from_mesh(me);aberta = sum(not e.is_manifold for e in b.edges);b.free()
        me.set_sharp_from_angle(angle=1.0 if k == 'N' else .7);bpy.ops.object.shade_smooth(keep_sharp_edges=True)
        w = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();w.calc_loop_triangles();L = len(w.loops)
        vi = np.empty(L, 'i4');w.loops.foreach_get('vertex_index', vi);v = np.empty(len(w.vertices) * 3, 'f4');w.vertices.foreach_get('co', v);v = v.reshape(-1, 3)[vi]
        n = np.empty(L * 3, 'f4');w.corner_normals.foreach_get('vector', n);n = n.reshape(-1, 3);f = np.empty(len(w.loop_triangles) * 3, 'i4');w.loop_triangles.foreach_get('loops', f)
        _, i, inv = np.unique(np.c_[np.round(v * 256), np.round(n * 60)].astype(int), axis=0, return_index=True, return_inverse=True)
        np.savez_compressed(f'leves/bronze-{k}.npz', v=v[i], n=n[i], ouro=np.ones(len(i), 'f4'), f=inv.ravel()[f].reshape(-1, 3));print('LEVE bronze', k, len(i), len(f) // 3, 'arestas abertas', aberta, flush=True)
except:traceback.print_exc()
finally:sys.stdout.flush();os._exit(0)
