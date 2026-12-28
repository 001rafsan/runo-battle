# Cleans the baked light with Open Image Denoise, by way of Blender's compositor:
#   blender -b --factory-startup -P denoise.py
import bpy, os, numpy as np
import os; HOME = os.path.expanduser('~').replace('\\', '/')
WORK = os.environ.get('BT_WORK', HOME + '/.runo/lab/bt/'); z = np.load(WORK + 'fill.npz'); out = {}
sc = bpy.context.scene; sc.use_nodes = True; t = sc.node_tree; sc.render.engine = 'BLENDER_WORKBENCH'; sc.view_settings.view_transform = 'Raw'; sc.render.threads_mode = 'FIXED'; sc.render.threads = 10
for k in z.files:
    a = z[k]; H, W = a.shape[:2]; t.nodes.clear(); im = bpy.data.images.new(k, W, H, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; b = np.ones((H, W, 4), np.float32); b[..., :3] = a if a.ndim == 3 else a[..., None]; im.pixels.foreach_set(b.ravel()); im.update()
    i = t.nodes.new('CompositorNodeImage'); i.image = im; d = t.nodes.new('CompositorNodeDenoise'); d.use_hdr = True; d.prefilter = 'NONE'; v = t.nodes.new('CompositorNodeViewer'); c = t.nodes.new('CompositorNodeComposite'); t.links.new(i.outputs[0], d.inputs[0]); t.links.new(d.outputs[0], v.inputs[0]); t.links.new(d.outputs[0], c.inputs[0]); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.render.filepath = WORK + f'dn_{k}.exr'; bpy.ops.render.render(write_still=True); r = bpy.data.images.load(WORK + f'dn_{k}.exr'); r.colorspace_settings.name = 'Non-Color'; q = np.empty(W * H * 4, np.float32); r.pixels.foreach_get(q); q = q.reshape(H, W, 4)[..., :3]; out[k] = q if a.ndim == 3 else q[..., 0]; print('-- clean', k, a.mean(), q.mean(), flush=True)
np.savez(WORK + 'clean.npz', **out)
