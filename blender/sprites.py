"""Renders single models on a transparent background for the website.

blender -b blender/trash.blend -P blender/sprites.py -- OUT_DIR Name Name ...
blender -b blender/actors.blend -P blender/sprites.py -- OUT_DIR Cat Val
"""
import sys, os, math
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
out, names = argv[0], argv[1:]
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'

for o in list(bpy.data.objects):
    if o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type = 'ORTHO'
for rot, e in (((50, 0, 35), 3.2), ((60, 0, -120), 1.1), ((-30, 0, 160), .6)):
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    s.data.energy = e
    s.rotation_euler = [math.radians(a) for a in rot]
    sc.collection.objects.link(s)
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (0.62, 0.58, 0.78, 1)
bg.inputs[1].default_value = 0.8

roots = {o.name[1:]: o for o in bpy.data.objects if o.name.startswith('_')}


def tree(o):
    yield o
    for c in o.children:
        yield from tree(c)


for name in names:
    root = roots[name]
    keep = set(tree(root))
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o not in keep
    bpy.context.view_layer.update()
    mn, mx = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in keep:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, p))
            mx = Vector(map(max, mx, p))
    c = (mn + mx) / 2
    size = (mx - mn).length
    t = math.radians(22)
    cam.data.ortho_scale = size * 1.05
    cam.location = c + Vector((0, -40 * math.cos(t), 40 * math.sin(t)))
    cam.rotation_euler = (math.radians(90) - t, 0, 0)
    sc.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('SPRITE', name, flush=True)
