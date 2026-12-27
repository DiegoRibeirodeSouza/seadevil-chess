"""blender -b -t 3 --factory-startup -P estudio.py -- prova|2d CONJUNTO PEÇAS   Prova: as peças lado a lado. 2d: imagens do programa."""
import bpy, sys, os, traceback, numpy as np
from math import *
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
modo, conj, pecas = A[0], A[1], A[2]
TONS = {  # corpo claro, corpo escuro, metal, rugosidade do corpo, verniz
    'marmore_i': [((.82, .80, .76), (.95, .62, .22)), ((.014, .014, .016), (.95, .62, .22))],
    'marmore': [((.90, .875, .82), (.95, .62, .22)), ((.014, .014, .016), (.95, .62, .22))],
    'cburnett': [((.88, .87, .84), (.012, .012, .014)), ((.014, .014, .017), (.86, .85, .82))],
    'catenaria': [((.80, .775, .72), (.95, .62, .22)), ((.012, .013, .017), (.95, .62, .22))],
    'aurea': [((.86, .80, .67), (.95, .62, .22)), ((.040, .016, .072), (.95, .62, .22))],
    'fibonacci': [((.90, .70, .40), (.78, .27, .07)), ((.016, .110, .150), (.36, .66, .70))],
    'nautilus': [((.80, .70, .56), (.80, .43, .25)), ((.010, .040, .052), (.80, .43, .25))]}
def material(c, lado):
    m = bpy.data.materials.new(c + 'wb'[lado]);m.use_nodes = True
    t = m.node_tree;b = t.nodes['Principled BSDF'];corpo, metal = TONS[c][lado]
    at = t.nodes.new('ShaderNodeAttribute');at.attribute_name = 'ouro'
    mix = t.nodes.new('ShaderNodeMix');mix.data_type = 'RGBA';mix.inputs[6].default_value = (*corpo, 1);mix.inputs[7].default_value = (*metal, 1)
    t.links.new(at.outputs['Fac'], mix.inputs[0]);t.links.new(mix.outputs[2], b.inputs['Base Color']);t.links.new(at.outputs['Fac'], b.inputs['Metallic'])
    b.inputs['Roughness'].default_value = .24;b.inputs['Coat Weight'].default_value = .35;b.inputs['Coat Roughness'].default_value = .08
    if c == 'marmore':
        # Veios finos, como na placa de vídeo do programa.
        tc = t.nodes.new('ShaderNodeTexCoord');rd = t.nodes.new('ShaderNodeTexNoise');ra = t.nodes.new('ShaderNodeValToRGB');e = ra.color_ramp.elements
        for n_, v_ in (('Scale', .055), ('Detail', 9), ('Roughness', .6), ('Distortion', .5)):rd.inputs[n_].default_value = v_
        l_ = .02 if not lado else .0045;e[0].position, e[1].position = .5 - l_, .5;e.new(.5 + l_);veio = ((.42, .43, .44), (.42, .40, .37))[lado]
        for i_, c_ in enumerate((corpo, veio, corpo)):e[i_].color = (*c_, 1)
        # O rosto do cavalo fica fora do veio mais grosso.
        mp = t.nodes.new('ShaderNodeMapping');mp.inputs['Location'].default_value = (37, 11, 58);t.links.new(tc.outputs['Object'], mp.inputs['Vector']);t.links.new(mp.outputs['Vector'], rd.inputs['Vector']);t.links.new(rd.outputs['Fac'], ra.inputs['Fac']);ao = t.nodes.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value = 3.2;ao.samples = 8;cv = t.nodes.new('ShaderNodeMix');cv.data_type = 'RGBA';cv.blend_type = 'MULTIPLY';cv.inputs[0].default_value = 1
        gr = t.nodes.new('ShaderNodeValToRGB');g_ = gr.color_ramp.elements;g_[0].position, g_[1].position = .25, .85;g_[0].color = (.20, .17, .15, 1) if not lado else (.4, .4, .4, 1)
        t.links.new(ao.outputs['AO'], gr.inputs['Fac']);t.links.new(ra.outputs['Color'], cv.inputs[6]);t.links.new(gr.outputs['Color'], cv.inputs[7]);t.links.new(cv.outputs[2], b.inputs['Base Color'])
    if not lado:b.inputs['Subsurface Weight'].default_value = .12;b.inputs['Subsurface Radius'].default_value = (2.5, 1.6, 1.)
    return m
def malha(c, k):
    d = np.load(f'malhas/{c}-{k}.npz');me = bpy.data.meshes.new(c + k)
    me.vertices.add(len(d['v']));me.vertices.foreach_set('co', d['v'].ravel())
    f = d['f'];me.loops.add(f.size);me.loops.foreach_set('vertex_index', f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3))
    me.update(calc_edges=True);me.validate();me.shade_smooth()
    if len(me.vertices) == len(d['v']):me.normals_split_custom_set_from_vertices(d['n'])
    a = me.attributes.new('ouro', 'FLOAT', 'POINT');a.data.foreach_set('value', d['ouro'])
    o = bpy.data.objects.new(c + k, me);bpy.context.scene.collection.objects.link(o);return o, d['v']
def luz(p, e, w, h, cor):
    l = bpy.data.lights.new('l', 'AREA');l.shape = 'RECTANGLE';l.energy = e;l.size, l.size_y = w, h;l.color = cor
    o = bpy.data.objects.new('l', l);bpy.context.scene.collection.objects.link(o);o.location = p
    o.rotation_euler = (Vector((0, 0, 40)) - o.location).to_track_quat('-Z', 'Y').to_euler()
try:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene;s.render.engine = 'CYCLES';s.cycles.device = 'CPU';s.render.threads_mode = 'FIXED';s.render.threads = 3
    s.cycles.use_denoising = True;s.cycles.denoiser = 'OPENIMAGEDENOISE';s.cycles.max_bounces = 5;s.cycles.use_adaptive_sampling = True;s.cycles.adaptive_threshold = .05
    s.render.film_transparent = True;s.render.image_settings.color_mode = 'RGBA';s.view_settings.view_transform = 'AgX';s.view_settings.look = 'AgX - Medium High Contrast'
    s.world = bpy.data.worlds.new('w');s.world.use_nodes = True;s.world.node_tree.nodes['Background'].inputs[0].default_value = (.2, .21, .23, 1)
    luz((-150, -120, 170), 420000, 90, 130, (1, .95, .88));luz((130, 60, 120), 300000, 40, 150, (1, .94, .85));luz((90, -170, 60), 70000, 120, 120, (.86, .92, 1))
    cam = bpy.data.cameras.new('c');cam.type = 'ORTHO';cam.clip_end = 4000;co = bpy.data.objects.new('c', cam);s.collection.objects.link(co);s.camera = co
    def mira(graus, cy, escala, x=0):
        a = radians(graus);co.rotation_euler = (pi / 2 - a, 0, 0);co.location = (x, -cos(a) * 600 + sin(a) * cy, sin(a) * 600 + cos(a) * cy);cam.ortho_scale = escala
    mats = [material(conj, i) for i in (0, 1)]
    if modo == 'prova':
        graus = float(A[3]) if len(A) > 3 else 8;n = len(pecas);passo = 46
        for j in (0, 1):
            for i, k in enumerate(pecas):
                o, v = malha(conj, k);o.data.materials.append(mats[j]);o.location = ((i - (n - 1) / 2) * passo, 0, 0)
                if k == 'N':o.rotation_euler.z = radians(12 if graus < 30 else 32)
                o.hide_render = False;o['lado'] = j
        s.cycles.samples = 24;q = float(os.environ.get('ESC', 1));s.render.resolution_x = int(300 * n * q);s.render.resolution_y = int(660 * q)
        mira(graus, 47 if graus < 30 else 34, passo * n)
        for j in (0, 1):
            for o in s.collection.objects:
                if 'lado' in o:o.hide_render = o['lado'] != j
            s.render.filepath = os.path.abspath(f'provas/{conj}-{pecas}-{int(graus)}-{"wb"[j]}.png');bpy.ops.render.render(write_still=True)
    if modo == '2d':
        # De frente, um pouco de cima, 320 px. Cada peça ocupa a altura que os outros conjuntos do programa usam.
        ALT = dict(K=.92, Q=.89, B=.84, N=.87, R=.74, P=.69);LARG = dict(K=1.16, Q=1.16, B=1.16, N=1.1, R=1.16, P=1.12)
        s.render.threads = int(os.environ.get('FIOS', 3));s.cycles.samples = 28;s.render.resolution_x = s.render.resolution_y = 640
        for k in pecas:
            o, v = malha(conj, k);o.data.materials.append(mats[0]);r = radians((16 if conj == 'marmore' else 9) if k == 'N' else 0);f = LARG[k];o.rotation_euler.z = r;o.scale = (f, f, 1)
            a = radians(8);x = (v[:, 0] * cos(r) - v[:, 1] * sin(r)) * f;y = (v[:, 0] * sin(r) + v[:, 1] * cos(r)) * f;q = y * sin(a) + v[:, 2] * cos(a)
            esc = float(np.ptp(q)) / ALT[k];mira(8, float(q.min()) + .45 * esc, esc, float(x.max() + x.min()) / 2)
            for j in (0, 1):
                o.data.materials[0] = mats[j];s.view_settings.exposure = .55 if conj == 'marmore' and not j else 0;s.render.filepath = os.path.abspath(f'provas/2d-{conj}-{"wb"[j]}{k}.png');bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(o)
except:traceback.print_exc()
finally:sys.stdout.flush();os._exit(0)
