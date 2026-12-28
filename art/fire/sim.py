# Real burning gas, worked out by Blender's fluid solver, seen through from one side:
#   blender -b --factory-startup -P sim.py -- fire|blast
import bpy, sys, os, glob, shutil, numpy as np
import os; HOME = os.path.expanduser('~').replace('\\', '/')
KIND = sys.argv[sys.argv.index('--') + 1]; RES = int(os.environ.get('RES', '130')); TAG = os.environ.get('TAG', ''); FINE = 1 if os.environ.get('NOISE') == '0' else 2; WORK = HOME + '/.runo/lab/bt/fluid_' + KIND + TAG + '/'; V = eval('dict(' + os.environ.get('V', '') + ')')
if os.path.isdir(WORK): shutil.rmtree(WORK)
os.makedirs(WORK); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; N = V.get('n', 150 if KIND == 'fire' else 72); sc.frame_start, sc.frame_end = 1, N; sc.render.fps = 30
size = (1.8, 1.4, 2.9) if KIND == 'fire' else (7.6, 7.6, 6.8)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, size[2] / 2)); d = bpy.context.object; d.scale = size; bpy.ops.object.transform_apply(scale=True, location=False); d.name = 'domain'; m = d.modifiers.new('f', 'FLUID'); m.fluid_type = 'DOMAIN'; s = m.domain_settings; s.domain_type = 'GAS'; s.resolution_max = RES; s.use_adaptive_domain = False; s.cache_directory = WORK; s.cache_type = 'ALL'; s.cache_data_format = 'OPENVDB'; s.cache_frame_start, s.cache_frame_end = 1, N; s.openvdb_cache_compress_type = 'NONE' if False else s.openvdb_cache_compress_type
D = dict(vort=.18, alpha=.3, beta=3.2, burn=.25, smoke=.16, fvort=.6, dis=30, ts=1.0, vz=1.3, fuel=1.0, tmax=3.4) if KIND == 'fire' else dict(vort=.35, alpha=.05, beta=1.5, burn=.30, smoke=1.5, fvort=.7, dis=70, ts=.55, vz=1.0, fuel=2.6, tmax=3.2); D.update(V)
s.use_noise = FINE == 2; s.noise_scale = 2; s.noise_strength = .9; s.vorticity = D['vort']; s.alpha = D['alpha']; s.beta = D['beta']; s.burning_rate = D['burn']; s.flame_smoke = D['smoke']; s.flame_vorticity = D['fvort']; s.flame_max_temp = D['tmax']; s.flame_ignition = 1.4; s.use_dissolve_smoke = True; s.dissolve_speed = D['dis']; s.time_scale = D['ts']; s.use_adaptive_timesteps = True
for k in ('use_collision_border_front', 'use_collision_border_back', 'use_collision_border_left', 'use_collision_border_right', 'use_collision_border_top'): setattr(s, k, False)
s.use_collision_border_bottom = True
import random
rng = random.Random(3 if KIND == 'fire' else 8)
def flow(loc, r, fuel, vel, key=None, sz=1.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=loc); o = bpy.context.object; o.scale.z = sz; q = o.modifiers.new('f', 'FLUID'); q.fluid_type = 'FLOW'; f = q.flow_settings; f.flow_type = 'BOTH'; f.flow_behavior = 'INFLOW'; f.fuel_amount = fuel; f.density = D.get('dens', .35); f.temperature = 1.6; f.surface_distance = 1.0; f.use_initial_velocity = True; f.velocity_coord = vel; f.use_texture = True; t = bpy.data.textures.new('n', 'CLOUDS'); t.noise_scale = .16 if KIND == 'fire' else .5; f.noise_texture = t; f.texture_size = 1.0; f.texture_offset = 0; f.keyframe_insert('texture_offset', frame=1); f.texture_offset = 6; f.keyframe_insert('texture_offset', frame=N)
    if key:
        f.use_inflow = True; f.keyframe_insert('use_inflow', frame=key[0]); f.use_inflow = False; f.keyframe_insert('use_inflow', frame=key[1])
if KIND == 'fire':
    for i in range(6): a = i * 1.047; flow((.25 * np.cos(a) * rng.uniform(.5, 1.1), .18 * np.sin(a), .09), rng.uniform(.10, .17), rng.uniform(.8, 1.25) * D['fuel'], (0, 0, D['vz']), sz=.6)
else:
    for i in range(7): a, b = rng.random() * 6.28, rng.uniform(.1, 1.2); v = (np.cos(a) * np.cos(b) * 5.5 * D['vz'], np.sin(a) * np.cos(b) * 5.5 * D['vz'], (3.0 + np.sin(b) * 6) * D['vz']); flow((.35 * np.cos(a), .35 * np.sin(a), .35 + .2 * b), .32, D['fuel'], v, (1 + i % 2, 7 + i % 3))
bpy.context.view_layer.objects.active = d; d.select_set(True)
with bpy.context.temp_override(object=d, active_object=d, scene=sc): bpy.ops.fluid.bake_all()
import openvdb as vdb
fs = sorted(glob.glob(WORK + '**/*.vdb', recursive=True)); dn = [f for f in fs if 'noise' in f] or [f for f in fs if 'data' in f]; print('--', len(fs), len(dn), dn[0], [ (g.name) for g in vdb.readAllGridMetadata(dn[0])], flush=True)
data = [f for f in fs if 'fluid_data' in f and 'noise' not in f]; print('--', [g.name for g in vdb.readAllGridMetadata(data[0])] if data else '')
out = []
for f in dn:
    names = [g.name for g in vdb.readAllGridMetadata(f)]; row = []
    for want in (('flame_noise', 'flame'), ('density_noise', 'density')):
        n = next((w for w in want if w in names), None); g = vdb.read(f, n) if n else None; dim = [int(round(v / max(size) * RES)) * FINE for v in size]; a = np.zeros(dim, np.float32)
        if g: g.copyToArray(a, ijk=(0, 0, 0))
        row.append(a)
    fl, de = row; out.append(np.stack([fl.sum(1).T[::-1], de.sum(1).T[::-1], (de * np.linspace(0, 1, de.shape[1])[None, :, None]).sum(1).T[::-1]], -1) / fl.shape[1])
np.save(HOME + '/.runo/lab/bt/' + KIND + TAG + '.npy', np.array(out, np.float32)); print('--', np.array(out).shape, np.array(out).max((0, 1, 2)), flush=True)
