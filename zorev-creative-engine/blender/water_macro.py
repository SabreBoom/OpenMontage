"""ZOREV creative engine — Blender (bpy) macro water shot, rendered headless with Cycles on CPU.
Slow-motion water drops landing in a dark basin, ripples spreading, coloured bokeh behind. Loops cleanly.
Nothing here depicts the product: it is an abstract water/sound opener.

usage: blender -b -P water_macro.py -- OUT_DIR FRAMES WIDTH HEIGHT SAMPLES [first_frame last_frame] [palette]
palette: cool (blue/cyan/violet, default) | warm
"""
import bpy, math, os, sys
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else '/tmp/water'
F = int(argv[1]) if len(argv) > 1 else 60
RW, RH = (int(argv[2]), int(argv[3])) if len(argv) > 3 else (720, 1280)
SPP = int(argv[4]) if len(argv) > 4 else 32
FA, FB = (int(argv[5]), int(argv[6])) if len(argv) > 6 else (1, F)
PAL = argv[7] if len(argv) > 7 else 'cool'
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SPP
sc.cycles.use_adaptive_sampling = True
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 10
sc.cycles.transmission_bounces = 10
sc.cycles.glossy_bounces = 6
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.cycles.blur_glossy = 1.0
sc.render.resolution_x, sc.render.resolution_y = RW, RH
sc.render.fps = 30
sc.frame_start, sc.frame_end = 1, F
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_depth = '8'
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.35

# ---------------------------------------------------------------- materials
def mat_water():
    m = bpy.data.materials.new('water'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (0.92, 0.97, 1.0, 1)
    bs.inputs['Roughness'].default_value = 0.02
    bs.inputs['IOR'].default_value = 1.333
    bs.inputs['Transmission Weight'].default_value = 1.0
    nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
    vol = nt.nodes.new('ShaderNodeVolumeAbsorption')
    vol.inputs['Color'].default_value = (0.35, 0.6, 0.95, 1) if PAL == 'cool' else (0.95, 0.6, 0.3, 1)
    vol.inputs['Density'].default_value = 30.0
    nt.links.new(vol.outputs['Volume'], out.inputs['Volume'])
    return m

def mat_emit_image(path, strength):
    m = bpy.data.materials.new('bokeh'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path)
    nt.links.new(tex.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return m

def mat_dark():
    m = bpy.data.materials.new('basin'); m.use_nodes = True
    bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.002, 0.003, 0.005, 1) if PAL == 'cool' else (0.006, 0.004, 0.003, 1)
    bs.inputs['Roughness'].default_value = 0.35
    return m

# ---------------------------------------------------------------- bokeh backdrop texture (own procedural image)
rng = np.random.default_rng(11)
TW, TH = 1024, 640
yy, xx = np.mgrid[0:TH, 0:TW].astype(np.float32)
img = np.zeros((TH, TW, 3), np.float32)
cols = [(0.25, 0.55, 1.0), (0.2, 0.9, 1.0), (0.55, 0.35, 1.0), (0.9, 0.95, 1.0)] if PAL == 'cool' else \
       [(1.0, 0.6, 0.25), (1.0, 0.8, 0.45), (0.9, 0.45, 0.2), (1.0, 0.95, 0.85)]
for _ in range(18):
    cx, cy, r = rng.uniform(0, TW), rng.uniform(TH * 0.25, TH * 0.75), rng.uniform(10, 34)
    c = cols[rng.integers(len(cols))]; a = rng.uniform(0.35, 1.0)
    disk = np.clip((r - np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)) / 2.0, 0, 1) * a
    img += disk[..., None] * np.array(c, np.float32)
img = np.clip(img, 0, 1.4) / 1.4
tex_path = os.path.join(OUT, '_bokeh.png')
im = bpy.data.images.new('bokeh_src', TW, TH, alpha=False)
im.pixels.foreach_set(np.concatenate([img[::-1], np.ones((TH, TW, 1), np.float32)], -1).ravel())
im.filepath_raw = tex_path; im.file_format = 'PNG'; im.save()

# ---------------------------------------------------------------- geometry
N = 300; S = 0.16  # 16 cm square of water
bpy.ops.mesh.primitive_grid_add(x_subdivisions=N, y_subdivisions=N, size=S, location=(0, 0, 0))
water = bpy.context.active_object; water.name = 'water'
water.data.materials.append(mat_water())
for p in water.data.polygons:
    p.use_smooth = True
base = np.zeros(len(water.data.vertices) * 3, np.float32)
water.data.vertices.foreach_get('co', base)
base = base.reshape(-1, 3)

# flat water beyond the rippling patch, so the backdrop reflects all the way to the horizon (4 slabs around the hole)
BIG = 3.0
slabs = [((0, (S / 2 + BIG / 2) / 2), (BIG, BIG / 2 - S / 2)), ((0, -(S / 2 + BIG / 2) / 2), (BIG, BIG / 2 - S / 2)),
         (((S / 2 + BIG / 2) / 2, 0), (BIG / 2 - S / 2, S)), ((-(S / 2 + BIG / 2) / 2, 0), (BIG / 2 - S / 2, S))]
for (px, py), (sx_, sy_) in slabs:
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(px, py, 0))
    sl = bpy.context.active_object; sl.scale = (sx_, sy_, 1); sl.data.materials.append(water.data.materials[0])
bpy.ops.mesh.primitive_plane_add(size=BIG, location=(0, 0, -0.02))
basin = bpy.context.active_object; basin.data.materials.append(mat_dark())

bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 1.25, 0.26), rotation=(math.radians(90), 0, 0))
back = bpy.context.active_object; back.scale = (2.4, 0.9, 1.0)
back.data.materials.append(mat_emit_image(tex_path, 3.5))

world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.0, 0.0, 0.0, 1)
sc.view_settings.exposure = -0.3

# camera: macro, shallow depth of field
bpy.ops.object.camera_add(location=(0.0, -0.18, 0.042))
cam = bpy.context.active_object; sc.camera = cam
cam.data.lens = 50; cam.data.sensor_width = 36; cam.data.clip_start = 0.01
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt); tgt.location = (0.0, 0.015, 0.0)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 8.0  # macro with readable bokeh: a 50 mm at f/8 keeps far reflections as soft discs, not haze

# drops
SLOW = 0.16  # slow motion factor (real seconds per rendered second)
impacts = [(6, 0.0, 0.012), (26, 0.012, 0.022), (46, -0.010, 0.004)]  # frame, x, y — repeats every F frames
drops = []
for k, (f0, x0, y0) in enumerate(impacts):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0024, segments=32, ring_count=16, location=(x0, y0, 0.2))
    d = bpy.context.active_object; d.data.materials.append(water.data.materials[0])
    for p in d.data.polygons:
        p.use_smooth = True
    drops.append(d)

def wave(t_now):
    z = np.zeros(len(base), np.float32)
    for (f0, x0, y0) in impacts:
        for rep in (-1, 0, 1):  # previous/next loop copies keep the loop seamless
            dt = ((t_now - (f0 + rep * F)) / 30.0) * SLOW * 4.0  # seconds of simulated time
            if dt <= 0:
                continue
            r = np.sqrt((base[:, 0] - x0) ** 2 + (base[:, 1] - y0) ** 2)
            c_ = 0.045; k_ = 2 * math.pi / 0.0055
            front = c_ * dt
            env = np.exp(-dt / 0.9) * np.exp(-r / 0.05) * np.clip((front - r) / 0.004 + 1.0, 0, 1)
            z += 0.00055 * env * np.sin(k_ * (r - front)) * np.clip(1.0 - (r < 0.002) * 0.5, 0, 1)
    return z

def drop_z(fr, f0):
    # falls from 0.07 m to the surface over 9 frames, then disappears
    for rep in (-1, 0, 1):
        dfr = (f0 + rep * F) - fr
        if 0 <= dfr <= 9:
            return 0.07 * (dfr / 9.0) ** 2
    return None

def update(scene, depsgraph=None):
    fr = scene.frame_current
    co = base.copy(); co[:, 2] = wave(fr)
    water.data.vertices.foreach_set('co', co.ravel())
    water.data.update()
    for (f0, x0, y0), d in zip(impacts, drops):
        zz = drop_z(fr, f0)
        d.hide_render = zz is None
        d.location = (x0, y0, (zz if zz is not None else 0.2) + 0.0024)
        d.scale = (0.92, 0.92, 1.12)

bpy.app.handlers.frame_change_pre.append(update)

for fr in range(FA, FB + 1):
    sc.frame_set(fr)
    sc.render.filepath = os.path.join(OUT, f'f{fr:04d}.png')
    bpy.ops.render.render(write_still=True)
    print('frame', fr, flush=True)
