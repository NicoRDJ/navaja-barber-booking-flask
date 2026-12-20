# Navaja (fictional barber shop): razor, scissors, comb and shaving brush.  blender -b -P render.py -- <test|all> <outdir>
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import *
from mathutils import Vector, Matrix
MODE, OUT = args()[:2]
random.seed(7)

steel = mat('steel', '#b9bdc4', 1, .22)
dark_steel = mat('dark-steel', '#6d7075', 1, .28)
brass = mat('brass', '#d3a04a', 1, .24)

def grain(name, a, b, scale, stretch, rough, coat=.5):
    """Two-tone streaks: horn, wood or tortoiseshell."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; I = nt.nodes['Principled BSDF'].inputs
    I['Roughness'].default_value = rough; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .1
    pos = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6; nz.inputs['Distortion'].default_value = 1.2
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .42; ramp.color_ramp.elements[0].color = srgb(a)
    ramp.color_ramp.elements[1].position = .62; ramp.color_ramp.elements[1].color = srgb(b)
    nt.links.new(pos.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], I['Base Color'])
    return m

wood = grain('wood', '#2a140b', '#6b3419', 1.6, (1, 7, 7), .3)
shell = grain('tortoise', '#160a05', '#a4581c', 1.5, (1, 2.2, 2), .16, .8)
horn = grain('horn', '#120d0b', '#3a2a20', 1.2, (1, 6, 6), .18, .8)

def loft(name, xs, section, material, parent=None, **kw):
    """Cross-sections along X. section(t) -> list of (y, z), same length each time."""
    rows = [section(i / (len(xs) - 1)) for i in range(len(xs))]
    n = len(rows[0])
    verts = [(x, y, z) for x, row in zip(xs, rows) for y, z in row]
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(xs) - 1) for j in range(n)]
    faces += [tuple(range(n))[::-1], tuple(range((len(xs) - 1) * n, len(xs) * n))]
    return mesh(name, verts, faces, material, parent, **kw)

def bezier(p0, p1, p2, p3, k=40):
    p0, p1, p2, p3 = map(Vector, (p0, p1, p2, p3))
    return [p0 * (1 - t) ** 3 + p1 * 3 * t * (1 - t) ** 2 + p2 * 3 * t * t * (1 - t) + p3 * t ** 3 for t in (i / k for i in range(k + 1))]

def razor():
    g = empty('razor'); blade = empty('razor-blade', g)
    xs = [i / 60 * 5.2 for i in range(61)]
    def section(t):
        nose = max(0, (t - .9) / .1)
        top = .5 - .25 * nose ** 2 + .04 * math.sin(math.pi * t)
        low = -.62 + .9 * nose ** 2.2 - .06 * math.sin(math.pi * t)
        mid = (top + low) / 2
        # thick spine, hollow ground face, keen edge
        return [(top, .02), (top - .07, .085), (top - .24, .06), (mid - .08, .022), (low + .1, .018), (low, .001),
                (low + .1, -.018), (mid - .08, -.022), (top - .24, -.06), (top - .07, -.085), (top, -.02)]
    loft('blade', xs, section, steel, blade)
    etch = mat('etch', '#4a4d52', 1, .45)
    text('NAVAJA', .3, etch, blade, (2.5, .06, .048), .002, spacing=1.35)
    text('MEDELLIN', .12, etch, blade, (2.5, -.17, .03), .002, spacing=1.6)
    sweep('tang', bezier((.15, -.05, 0), (-.7, -.08, 0), (-1.3, .05, 0), (-1.9, .62, 0)), lambda t: (.2 - .11 * t, .07, 2.5), steel, blade, csec=24, up=(0, 0, 1))
    blade.location = (0, 0, .14); blade.rotation_euler.x = math.radians(9)
    handle = empty('razor-handle', g)
    path = bezier((-.55, -.1, 0), (.9, -.55, 0), (3.6, -.6, 0), (5.45, .06, 0), 60)
    for z in (.02, .24):
        sweep('scale', [p + Vector((0, 0, z)) for p in path], lambda t: (.085, .2 + .14 * math.sin(math.pi * t) + .1 * t, 3), wood, handle, csec=28, up=(0, 0, 1))
    for p in (path[1], path[30], path[-3]):
        cyl('pin', .085, .42, (p.x, p.y, .13), brass, handle, 'z', .03)
    handle.location = (.0, -.62, 0); handle.rotation_euler.z = math.radians(-7)
    return g

def scissors():
    g = empty('scissors')
    for side in (1, -1):
        leg = empty(f'leg{side}', g)
        xs = [i / 40 * 4.1 for i in range(41)]
        def section(t, s=side):
            w = .48 * (1 - t) ** .7 + .02
            return [(0, .05 * (1 - t * .7)), (s * w * .6, .045 * (1 - t * .7)), (s * w, .004), (s * w * .6, -.04), (0, -.05 * (1 - t * .7))]
        loft('blade', xs, section, steel, leg)
        neck = bezier((.2, side * .12, 0), (-.7, side * .08, 0), (-1.4, -side * .12, 0), (-2.25, -side * .5, 0))
        sweep('shank', neck, lambda t: (.16 - .05 * t, .065, 2.2), steel, leg, csec=20, up=(0, 0, 1))
        cx, cy = -2.95, -side * .82
        ring = [(cx + .72 * math.cos(a), cy + .55 * math.sin(a), 0) for a in (2 * math.pi * i / 72 for i in range(73))]
        sweep('ring', ring, lambda t: (.1, .085, 2), steel, leg, csec=20, up=(0, 0, 1))
        if side < 0:
            sweep('rest', bezier((cx - .6, cy + side * -.3, 0), (cx - 1.0, cy + .5, 0), (cx - 1.25, cy + .62, 0), (cx - 1.5, cy + .5, 0)), lambda t: (.085 - .05 * t, .06, 2), steel, leg, csec=14, up=(0, 0, 1))
        leg.rotation_euler.z = math.radians(side * 8.5); leg.location.z = .06 * side
    cyl('boss', .25, .24, (0, 0, 0), dark_steel, g, 'z', .06)
    cyl('screw', .14, .34, (0, 0, .02), brass, g, 'z', .05)
    cyl('slot', .025, .02, (0, 0, .195), dark_steel, g, 'z', .005).scale.x = 4.6
    return g

def comb():
    g = empty('comb')
    outline = [(-3.5, .2), (-3.35, .62), (-2.8, .74), (2.9, .7), (3.45, .55), (3.55, .2)]
    prism('spine', outline, .16, shell, g, z=-.08, bevel=.06, smooth=True)
    x = -3.42; fine = False
    while x < 3.45:
        fine = x > 0
        w = .055 if fine else .1
        prism('tooth', [(x - w / 2, .25), (x + w / 2, .25), (x + w * .28, -.62), (x, -.68), (x - w * .28, -.62)], .11, shell, g, z=-.055, bevel=.018, smooth=True)
        x += .11 if fine else .2
    for end in (-3.45, 3.47):
        prism('guard', [(end - .09, .3), (end + .09, .3), (end + .07, -.66), (end - .07, -.66)], .15, shell, g, z=-.075, bevel=.05, smooth=True)
    return g

def brush():
    g = empty('brush')
    lathe('handle', [(0, -2.2), (.72, -2.2), (.8, -2.05), (.78, -1.8), (.5, -1.35), (.46, -1.0), (.56, -.6), (.74, -.3), (.78, -.1), (0, -.1)], wood, g, seg=96)
    lathe('collar', [(0, -.16), (.8, -.16), (.82, -.05), (.82, .12), (.76, .2), (0, .2)], brass, g, seg=96)
    hair = [mat('hair-a', '#e8dcc2', 0, .55), mat('hair-b', '#8a6c4a', 0, .5), mat('hair-c', '#3a2a1c', 0, .5)]
    verts, faces = [[], [], []], [[], [], []]
    def strand(k, a, b, r):
        V, F = verts[k], faces[k]; base = len(V); d = (b - a).normalized()
        u = d.orthogonal().normalized(); v = d.cross(u)
        for p, rr in ((a, r), ((a + b) / 2, r * .8), (b, r * .2)):
            for j in range(3):
                ang = j * 2.094; V.append(p + (u * math.cos(ang) + v * math.sin(ang)) * rr)
        for i in range(2):
            for j in range(3):
                F.append((base + i * 3 + j, base + i * 3 + (j + 1) % 3, base + i * 3 + 3 + (j + 1) % 3, base + i * 3 + 3 + j))
    for _ in range(3200):
        ang, rad = random.random() * 2 * math.pi, math.sqrt(random.random())
        a = Vector((math.cos(ang) * rad * .62, math.sin(ang) * rad * .62, .1))
        spread = 1 + .75 * rad
        height = 2.35 - .75 * rad ** 2 + random.uniform(-.12, .08)
        b = Vector((a.x * spread + random.uniform(-.04, .04), a.y * spread + random.uniform(-.04, .04), height))
        mid = a.lerp(b, .42 + random.uniform(-.05, .05))
        strand(1 if rad > .5 else 2, a, mid, .017)
        strand(0 if random.random() < .82 else 1, mid, b, .016)
    for k in range(3):
        mesh(f'bristles{k}', verts[k], faces[k], hair[k], g, smooth=True)
    return g

floor = mesh('floor', [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], mat('floor', '#ffffff', 0, 1), smooth=False)
floor.is_shadow_catcher = True
world(.3, color='#8c6b5c')
area((-7, 6, 8), 1500, 4, color=(1, .93, .84)); area((8, 2, 5), 700, 7, color=(1, .86, .68)); area((1, -8, 9), 350, 9, color=(.8, .85, 1)); area((0, 3, 12), 500, 10)
setup(look_name='AgX - Medium High Contrast')

R, C, K, B = razor(), scissors(), comb(), brush()
B.location = (0, 0, 2.2)

def place(g, loc, rz=0, rx=0, scale=1):
    g.location = loc; g.rotation_euler = (math.radians(rx), 0, math.radians(rz)); g.scale = (scale,) * 3

def show(*groups):
    keep = {floor}
    for g in groups: keep |= {g, *g.children_recursive}
    for o in scene.collection.objects:
        if o.type not in ('LIGHT', 'CAMERA'): o.hide_render = o not in keep

def shoot(name, w, h, samples, target, span, elev=90, yaw=0, lens=100, ortho=True, dist=40, fstop=None):
    view(yaw, elev, dist, target, lens, fstop=fstop, ortho=span if ortho else None)
    render(OUT, name, w, h, samples)

SAMPLES = 24 if MODE == 'test' else 96
k = .45 if MODE == 'test' else 1
size = lambda w, h: (int(w * k), int(h * k))

# single tools for the service buttons
show(C); place(C, (0, 0, .25), 38); shoot('scissors', *size(900, 900), SAMPLES, (0, 0, 0), 7.4)
show(R); place(R, (-1.4, .4, .2), 36); shoot('razor', *size(900, 900), SAMPLES, (.4, 1.1, 0), 8.2)
show(B); place(B, (0, 0, 2.2)); shoot('brush', *size(900, 900), SAMPLES, (0, 0, 2.0), 6.2, elev=24, yaw=-18, ortho=True)
show(K); place(K, (0, 0, .1), 38); shoot('comb', *size(900, 900), SAMPLES, (0, 0, 0), 7.6)
# the hero still life
show(R, C, K, B)
place(B, (-2.9, 2.5, 2.2), 0, 0, 1.0)
place(C, (2.5, 2.4, .2), 116, 0, .95)
place(R, (-3.2, -1.2, .2), 14, 0, .98)
place(K, (.9, -3.5, .1), 4, 0, .95)
shoot('kit', *size(1500, 1600), SAMPLES, (0, -.3, .4), 11.6, elev=68, yaw=-6, ortho=False, lens=110, dist=38, fstop=4)
