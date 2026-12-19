# Shamli house: Blender setup
# ---------------------------------------------------------------------------------------------------------------
# 1. In Blender: File > Import > glTF 2.0 (.glb/.gltf) > pick "shamli-house.glb" (the default import settings are fine).
# 2. Open the Scripting tab, click Open, pick this file, then press Run Script (Alt+P, or Option+P on a Mac).
#
# What it does: puts the house's parts in collections, sets up Cycles (GPU if there is one) with the real sun and sky
# for Shamli on the date and time below, makes real glass let sunlight through, rounds every edge a little and adds
# faint surface variation, adds 12 cameras (straight verticals) bound to frames 1-12, and the house's own light
# points (from its electrical plan) for night shots.
# Render one shot: pick it in the timeline (frames 1-12) and press F12. Render them all: Render > Render Animation;
# the pictures go to the "Shamli renders" folder in your home folder.
# Change any setting below and run the script again: it replaces what it made before.
# Units are metres; north is +Y and east is +X. Made for Blender 4.x and 5.x (3.6 should work too).
# ---------------------------------------------------------------------------------------------------------------

import bpy, math, os, datetime
from mathutils import Vector

# ---------------- settings ----------------
DATE = (2026, 12, 18)        # year, month, day
TIME = (10, 30)              # local time in Shamli (IST), 24-hour clock
NIGHT = False                # True: night sky, the house's lights on
EXPOSURE_OUTSIDE = 0.0       # in stops: raise to brighten the street shots, lower to darken
EXPOSURE_INSIDE = 1.5        # rooms get less light than the street
EXPOSURE_NIGHT = 1.0
SKY_STRENGTH = 0.15          # Blender's physical sky is very bright; this keeps exposures near 0
SAMPLES = 256                # 128 for quick tests, 512 or more for finals
RESOLUTION = (1920, 1080)    # (3840, 2160) for 4K
BEVEL_MM = 3                 # rounds every edge slightly at render time; 0 switches it off
SURFACE_VARIATION = True     # faint colour and roughness variation so surfaces don't look computer-perfect
OUTPUT = os.path.join(os.path.expanduser('~'), 'Shamli renders', 'shot_')

LAT, LON, TZ = 29.4499, 77.3197, 5.5
TAG = 'shamli_setup'

# ---------------- from the model ----------------
ROOTS = ['Site and street', 'Neighbours', 'Ground floor', 'First floor', 'Terrace and mumty', 'Ground floor furniture', 'First floor furniture']
CAMERAS = [{'name': 'Street corner', 'at': [7.315, 14.021, 1.676], 'look': [-2.438, 5.486, 4.267], 'mm': 24, 'inside': False},
 {'name': 'Lane and gate', 'at': [-3.353, 12.131, 1.707], 'look': [-7.315, 7.62, 2.896], 'mm': 18, 'inside': False},
 {'name': 'Shops from the road', 'at': [6.706, 3.048, 1.676], 'look': [0, 3.658, 2.591], 'mm': 24, 'inside': False},
 {'name': 'Entry court and scooters', 'at': [-6.645, 7.376, 1.92], 'look': [-8.169, 4.737, 1.92], 'mm': 18, 'inside': True},
 {'name': 'Baithak and Buddha niche', 'at': [-8.9, 5.182, 2.012], 'look': [-11.4, 2.56, 1.585], 'mm': 18, 'inside': True},
 {'name': 'Living and dining', 'at': [-6.096, 5.639, 5.858], 'look': [-6.096, 2.591, 5.858], 'mm': 18, 'inside': True},
 {'name': 'Kitchen', 'at': [-3.2, 1.524, 5.858], 'look': [-0.152, 1.524, 5.858], 'mm': 18, 'inside': True},
 {'name': 'Master bedroom', 'at': [-8.839, 5.486, 5.858], 'look': [-10.994, 7.642, 5.858], 'mm': 18, 'inside': True},
 {'name': 'Bedroom 1', 'at': [-7.62, -0.61, 5.858], 'look': [-9.775, -2.765, 5.858], 'mm': 18, 'inside': True},
 {'name': 'Terrace', 'at': [-1.524, 4.572, 9.796], 'look': [-4.572, 4.572, 9.796], 'mm': 18, 'inside': True},
 {'name': 'Terrace garden', 'at': [-8.352, 4.755, 10.314], 'look': [-10.546, 6.279, 8.943], 'mm': 24, 'inside': False},
 {'name': 'Sitting room on the terrace', 'at': [-8.23, -0.61, 9.796], 'look': [-11.278, -0.61, 9.796], 'mm': 18, 'inside': True}]
LIGHTS = [{'kind': 'lt', 'room': 'Aangan', 'face': 'ceil', 'n': 1, 'at': [-6.401, 6.888, 4.42]},
 {'kind': 'lt', 'room': 'Aangan', 'face': 'ceil', 'n': 1, 'at': [-4.999, 4.877, 4.42]},
 {'kind': 'lt', 'room': 'Aangan', 'face': 'ceil', 'n': 1, 'at': [-7.01, 4.45, 4.42]},
 {'kind': 'lt', 'room': 'Aangan', 'face': 'ceil', 'n': 1, 'at': [-8.961, 6.858, 4.42]},
 {'kind': 'ol', 'room': 'Aangan', 'face': 3.035958703490264, 'n': 1, 'at': [-6.035, 7.982, 3.78]},
 {'kind': 'lt', 'room': 'Hall', 'face': 'ceil', 'n': 1, 'at': [-7.498, 1.402, 4.42]},
 {'kind': 'wl', 'room': 'Hall', 'face': 'e', 'n': 1, 'at': [-11.737, 0.718, 3.729]},
 {'kind': 'wl', 'room': 'Hall', 'face': 'e', 'n': 1, 'at': [-11.737, 2.463, 4.445]},
 {'kind': 'lt', 'room': 'Guest lounge', 'face': 'ceil', 'n': 1, 'at': [-11.201, 2.484, 2.784]},
 {'kind': 'lt', 'room': 'Guest lounge', 'face': 'ceil', 'n': 1, 'at': [-9.022, 4.877, 4.42]},
 {'kind': 'lt', 'room': 'Guest bedroom', 'face': 'ceil', 'n': 1, 'at': [-9.235, -1.463, 4.42]},
 {'kind': 'lt', 'room': 'Toilet', 'face': 'ceil', 'n': 1, 'at': [-10.823, 7.603, 4.42]},
 {'kind': 'lt', 'room': 'Toilet', 'face': 'ceil', 'n': 1, 'at': [-10.823, 5.82, 4.42]},
 {'kind': 'lt', 'room': 'Kitchenette', 'face': 'ceil', 'n': 1, 'at': [-5.182, 1.036, 4.42]},
 {'kind': 'led', 'room': 'Kitchenette', 'face': 'ceil', 'n': 1, 'at': [-5.121, 0.502, 2.091]},
 {'kind': 'lt', 'room': 'Shop 1', 'face': 'ceil', 'n': 1, 'at': [-1.951, 1.768, 4.42]},
 {'kind': 'lt', 'room': 'Shop 2', 'face': 'ceil', 'n': 1, 'at': [-1.951, 5.304, 4.42]},
 {'kind': 'wl', 'room': 'Stair', 'face': 'e', 'n': 1, 'at': [-11.737, 0.718, 7.667]},
 {'kind': 'wl', 'room': 'Stair', 'face': 'e', 'n': 1, 'at': [-11.737, 2.463, 8.383]},
 {'kind': 'lt', 'room': 'Living + dining', 'face': 'ceil', 'n': 1, 'at': [-6.096, 4.267, 8.358]},
 {'kind': 'lt', 'room': 'Living + dining', 'face': 'ceil', 'n': 1, 'at': [-4.785, 6.888, 8.358]},
 {'kind': 'wl', 'room': 'Living + dining', 'face': 3.035958703490264, 'n': 1, 'at': [-4.801, 7.851, 7.169]},
 {'kind': 'lt', 'room': 'Living + dining', 'face': 'ceil', 'n': 1, 'at': [-6.096, 1.524, 8.358]},
 {'kind': 'lt', 'room': 'Kitchen', 'face': 'ceil', 'n': 1, 'at': [-1.524, 1.585, 8.358]},
 {'kind': 'led', 'room': 'Kitchen', 'face': 'ceil', 'n': 1, 'at': [-1.798, 0.502, 6.029]},
 {'kind': 'led', 'room': 'Kitchen', 'face': 'ceil', 'n': 1, 'at': [-2.865, 2.698, 6.029]},
 {'kind': 'lt', 'room': 'Bedroom 1', 'face': 'ceil', 'n': 1, 'at': [-9.235, -1.463, 8.358]},
 {'kind': 'lt', 'room': 'Bedroom 2 (master)', 'face': 'ceil', 'n': 1, 'at': [-10.058, 7.01, 8.358]},
 {'kind': 'wl', 'room': 'Bedroom 2 (master)', 'face': 'e', 'n': 1, 'at': [-8.181, 8.624, 7.169]},
 {'kind': 'lt', 'room': 'Toilet (attached)', 'face': 'ceil', 'n': 1, 'at': [-10.058, 4.023, 8.358]},
 {'kind': 'lt', 'room': 'Toilet 2', 'face': 'ceil', 'n': 1, 'at': [-6.888, 6.949, 8.358]},
 {'kind': 'lt', 'room': 'Bedroom 3', 'face': 'ceil', 'n': 1, 'at': [-2.073, 5.182, 8.358]},
 {'kind': 'wl', 'room': 'Bedroom 3', 'face': 'e', 'n': 1, 'at': [0, 5.206, 7.169]},
 {'kind': 'lt', 'room': 'Sitting + exercise', 'face': 'ceil', 'n': 1, 'at': [-9.235, -1.524, 10.948]},
 {'kind': 'lt', 'room': 'Sitting + exercise', 'face': 'ceil', 'n': 1, 'at': [-7.986, 1.524, 10.948]},
 {'kind': 'pd', 'room': 'Sitting + exercise', 'face': 'ceil', 'n': 5, 'at': [-10.455, 1.585, 10.948]},
 {'kind': 'ol', 'room': 'Terrace', 'face': 'ceil', 'n': 1, 'at': [-6.656, 2.469, 11.015]},
 {'kind': 'ol', 'room': 'Terrace', 'face': 'e', 'n': 1, 'at': [-6.96, -0.914, 10.619]}]


def sun_position(date, time, lat=LAT, lon=LON, tz=TZ):
    """Sun elevation and azimuth (radians; azimuth clockwise from north) for a local date and time."""
    y, mo, d = date
    h, mi = time
    doy = datetime.date(y, mo, d).timetuple().tm_yday
    hour = h + mi / 60.0
    g = 2 * math.pi / 365.0 * (doy - 1 + (hour - tz - 12) / 24.0)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    tst = hour * 60 + eqt + 4 * lon - 60 * tz
    ha = math.radians(tst / 4.0 - 180.0)
    phi = math.radians(lat)
    el = math.asin(max(-1.0, min(1.0, math.sin(phi) * math.sin(decl) + math.cos(phi) * math.cos(decl) * math.cos(ha))))
    az = math.atan2(math.sin(ha), math.cos(ha) * math.sin(phi) - math.tan(decl) * math.cos(phi)) + math.pi
    return el, az % (2 * math.pi)


def sock(node, *names):
    for n in names:
        s = node.inputs.get(n)
        if s is not None:
            return s
    return None


def principled(m):
    if m is None or not m.use_nodes or m.node_tree is None:
        return None
    return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)


def tagged_collection(name, parent=None):
    scn = bpy.context.scene
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    col[TAG] = True
    holder = parent.children if parent is not None else scn.collection.children
    if col.name not in holder:
        holder.link(col)
    return col


def clear_previous():
    for o in list(bpy.data.objects):
        if o.get(TAG):
            data = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if data is not None and data.users == 0:
                if isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)


def organise():
    """Each top part of the import (ground floor, first floor, site...) into its own collection under 'Shamli house'."""
    scn = bpy.context.scene
    top = tagged_collection('Shamli house')
    found = []
    for name in ROOTS:
        root = next((o for o in scn.objects if o.parent is None and (o.name == name or o.name.startswith(name + '.'))), None)
        if root is None:
            continue
        col = tagged_collection(name, top)
        for o in [root] + list(root.children_recursive):
            if o.name not in col.objects:
                col.objects.link(o)
            for c in list(o.users_collection):
                if c != col:
                    c.objects.unlink(o)
        found.append(col)
    return found


def use_gpu(scn):
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
    except Exception:
        return 'CPU'
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            prefs.compute_device_type = kind
        except Exception:
            continue
        try:
            if hasattr(prefs, 'refresh_devices'):
                prefs.refresh_devices()
            else:
                prefs.get_devices()
        except Exception:
            pass
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scn.cycles.device = 'GPU'
            return kind
    scn.cycles.device = 'CPU'
    return 'CPU'


def setup_render(scn):
    scn.render.engine = 'CYCLES'
    gpu = use_gpu(scn)
    cy = scn.cycles
    for k, v in (('samples', SAMPLES), ('use_adaptive_sampling', True), ('adaptive_threshold', 0.01), ('use_denoising', True),
                 ('max_bounces', 12), ('diffuse_bounces', 6), ('glossy_bounces', 6), ('transmission_bounces', 12),
                 ('transparent_max_bounces', 32), ('sample_clamp_indirect', 10.0), ('blur_glossy', 0.5)):
        try:
            setattr(cy, k, v)
        except Exception:
            pass
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    scn.render.resolution_x, scn.render.resolution_y = RESOLUTION
    scn.render.resolution_percentage = 100
    for vt in ('AgX', 'Filmic'):
        try:
            scn.view_settings.view_transform = vt
            break
        except Exception:
            pass
    scn.render.filepath = OUTPUT
    try:
        scn.render.image_settings.file_format = 'PNG'
    except Exception:
        pass
    return gpu


def add_sun_lamp(col, el, az, strength=4.0):
    d = bpy.data.lights.new('Sun (Shamli)', 'SUN')
    d.energy = strength
    d.angle = math.radians(0.53)
    d.color = (1.0, 0.95, 0.88)
    o = bpy.data.objects.new('Sun (Shamli)', d)
    o[TAG] = True
    col.objects.link(o)
    v = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()


def setup_world(scn, col, el, az):
    w = bpy.data.worlds.get('Shamli sky') or bpy.data.worlds.new('Shamli sky')
    scn.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    if NIGHT:
        bg.inputs['Color'].default_value = (0.012, 0.018, 0.035, 1.0)
        bg.inputs['Strength'].default_value = 1.0
        return 'night sky'
    sky = nt.nodes.new('ShaderNodeTexSky')
    kind = None
    for t in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING'):
        try:
            sky.sky_type = t
            kind = t
            break
        except Exception:
            pass
    if kind and hasattr(sky, 'sun_elevation') and hasattr(sky, 'sun_rotation'):
        sky.sun_elevation = el
        sky.sun_rotation = (-az) % (2 * math.pi)   # Cycles puts rotation 0 at +Y (north) and turns toward -X (west)
        if hasattr(sky, 'sun_disc'):
            sky.sun_disc = True                     # the sky's own sun: direct light that matches the sky exactly
        for a in ('aerosol_density', 'dust_density'):
            if hasattr(sky, a):
                setattr(sky, a, 2.0)                # hazier air than the default, as most days in Shamli
                break
        nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
        bg.inputs['Strength'].default_value = SKY_STRENGTH
        return kind.replace('_', ' ').lower() + ' sky'
    nt.nodes.remove(sky)                            # no physical sky in this version: plain sky + sun lamp
    bg.inputs['Color'].default_value = (0.5, 0.65, 0.85, 1.0)
    bg.inputs['Strength'].default_value = 1.0
    add_sun_lamp(col, el, az)
    return 'plain sky + sun lamp'


def map_range(nt, src, a, b, c, d):
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = a
    mr.inputs['From Max'].default_value = b
    mr.inputs['To Min'].default_value = c
    mr.inputs['To Max'].default_value = d
    nt.links.new(src, mr.inputs['Value'])
    return mr


def glass_lets_sun_through(nt, p):
    """Window glass that shadow rays pass through, so sunlight reaches the rooms (the usual Cycles trick)."""
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) or \
        next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if out is None:
        return False
    lp = nt.nodes.new('ShaderNodeLightPath')
    tb = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs['Fac'])
    nt.links.new(p.outputs['BSDF'], mx.inputs[1])
    nt.links.new(tb.outputs['BSDF'], mx.inputs[2])
    nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    return True


def tweak_materials(objs):
    mats = {s.material for o in objs if o.type == 'MESH' for s in o.material_slots if s.material is not None}
    stats = {'materials': len(mats), 'glass': 0, 'rounded': 0, 'varied': 0}
    for m in mats:
        p = principled(m)
        if p is None:
            continue
        nt = m.node_tree
        es = sock(p, 'Emission Strength')            # lamps, LED strips, indicators: off by day, on at night
        if es is not None and not es.is_linked:
            if 'shamli_emit' not in m:
                m['shamli_emit'] = float(es.default_value)
            es.default_value = float(m['shamli_emit']) if NIGHT else 0.0
        if not m.get('shamli_done'):
            m['shamli_done'] = True
            tr = sock(p, 'Transmission Weight', 'Transmission')
            if tr is not None and not tr.is_linked and tr.default_value > 0.5:
                m['shamli_glass'] = glass_lets_sun_through(nt, p)
            else:
                nrm = sock(p, 'Normal')
                if BEVEL_MM > 0 and nrm is not None and not nrm.is_linked:
                    bev = nt.nodes.new('ShaderNodeBevel')
                    bev.inputs['Radius'].default_value = BEVEL_MM / 1000.0
                    try:
                        bev.samples = 6
                    except Exception:
                        pass
                    nt.links.new(bev.outputs['Normal'], nrm)
                    m['shamli_round'] = True
                if SURFACE_VARIATION:
                    tc = nt.nodes.new('ShaderNodeTexCoord')
                    nz = nt.nodes.new('ShaderNodeTexNoise')
                    nz.inputs['Scale'].default_value = 2.5
                    nz.inputs['Detail'].default_value = 6.0
                    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
                    rs = sock(p, 'Roughness')
                    if rs is not None and not rs.is_linked:
                        r0 = float(rs.default_value)
                        nt.links.new(map_range(nt, nz.outputs['Fac'], 0.3, 0.7, max(0.0, r0 - 0.07), min(1.0, r0 + 0.07)).outputs['Result'], rs)
                    bc = sock(p, 'Base Color')
                    if bc is not None and not bc.is_linked:
                        hs = nt.nodes.new('ShaderNodeHueSaturation')
                        hs.inputs['Color'].default_value = bc.default_value
                        nt.links.new(map_range(nt, nz.outputs['Fac'], 0.3, 0.7, 0.94, 1.06).outputs['Result'], hs.inputs['Value'])
                        nt.links.new(hs.outputs['Color'], bc)
                    m['shamli_vary'] = True
        stats['glass'] += 1 if m.get('shamli_glass') else 0
        stats['rounded'] += 1 if m.get('shamli_round') else 0
        stats['varied'] += 1 if m.get('shamli_vary') else 0
    return stats


FACE = {'n': (0, 1, 0), 's': (0, -1, 0), 'e': (1, 0, 0), 'w': (-1, 0, 0), 'ceil': (0, 0, -1)}
POWER = {'lt': 30.0, 'wl': 15.0, 'ol': 20.0, 'pd': 12.0, 'led': 8.0}


def add_night_lights(col):
    for L in LIGHTS:
        off = Vector(FACE.get(L['face'], (0, 0, -1))) * (0.08 if L['face'] == 'ceil' else 0.12)
        d = bpy.data.lights.new('%s light' % L['room'], 'POINT')
        d.energy = POWER.get(L['kind'], 15.0) * max(1, int(L.get('n') or 1))
        d.shadow_soft_size = 0.06
        d.color = (1.0, 0.84, 0.66)                  # warm white, about 3000 K
        o = bpy.data.objects.new(d.name, d)
        o.location = Vector(L['at']) + off
        o[TAG] = True
        col.objects.link(o)
    col.hide_render = not NIGHT
    col.hide_viewport = not NIGHT
    return len(LIGHTS)


def add_cameras(col):
    made = []
    for c in CAMERAS:
        d = bpy.data.cameras.new(c['name'])
        d.lens = c['mm']
        d.sensor_width = 36.0
        d.clip_start = 0.03
        d.clip_end = 1500.0
        o = bpy.data.objects.new(c['name'], d)
        o[TAG] = True
        col.objects.link(o)
        loc, look = Vector(c['at']), Vector(c['look'])
        o.location = loc
        v = look - loc
        flat = Vector((v.x, v.y, 0.0))
        if flat.length < 1e-6:
            flat = Vector((0.0, 1.0, 0.0))
        o.rotation_euler = flat.to_track_quat('-Z', 'Y').to_euler()    # level camera: verticals stay vertical
        pitch = math.atan2(v.z, flat.length)
        d.shift_y = max(-0.6, min(0.6, math.tan(pitch) * d.lens / d.sensor_width))   # aim up or down with lens shift
        o['exposure'] = EXPOSURE_NIGHT if NIGHT else (EXPOSURE_INSIDE if c['inside'] else EXPOSURE_OUTSIDE)
        made.append(o)
    return made


def add_shots(cams):
    """Frame i shows camera i at its exposure, so Render Animation renders every shot."""
    scn = bpy.context.scene
    for mk in list(scn.timeline_markers):
        if mk.name.startswith('shot: '):
            scn.timeline_markers.remove(mk)
    edit = bpy.context.preferences.edit
    old = edit.keyframe_new_interpolation_type
    try:
        edit.keyframe_new_interpolation_type = 'CONSTANT'
        for i, o in enumerate(cams, start=1):
            mk = scn.timeline_markers.new('shot: ' + o.name, frame=i)
            mk.camera = o
            scn.view_settings.exposure = o['exposure']
            scn.view_settings.keyframe_insert('exposure', frame=i)
    finally:
        edit.keyframe_new_interpolation_type = old
    scn.frame_start, scn.frame_end = 1, len(cams)
    scn.frame_set(1)
    scn.camera = cams[0]


def retexture(finish, color_image, size_m=1.0, roughness_image=None, normal_image=None, strength=1.0):
    """Put a scanned texture (for example from polyhaven.com) on one of the house's finishes, at its real size.
    finish: the material's name in Blender (e.g. 'wallLiving'); size_m: how many metres one tile of the picture covers."""
    m = bpy.data.materials.get(finish) or next((x for x in bpy.data.materials if x.name.lower().startswith(finish.lower())), None)
    p = principled(m)
    if p is None:
        print('Shamli setup: no finish called', finish)
        return
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.label == 'shamli texture']:
        nt.nodes.remove(n)
    def node(kind):
        n = nt.nodes.new(kind)
        n.label = 'shamli texture'
        return n
    tc, mp = node('ShaderNodeTexCoord'), node('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0 / size_m, 1.0 / size_m, 1.0 / size_m)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def image(path, colour):
        t = node('ShaderNodeTexImage')
        t.image = bpy.data.images.load(path, check_existing=True)
        t.projection = 'BOX'
        t.projection_blend = 0.2
        if not colour:
            t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    nt.links.new(image(color_image, True).outputs['Color'], sock(p, 'Base Color'))
    if roughness_image:
        nt.links.new(image(roughness_image, False).outputs['Color'], sock(p, 'Roughness'))
    if normal_image:
        nm = node('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = strength
        nt.links.new(image(normal_image, False).outputs['Color'], nm.inputs['Color'])
        bev = next((n for n in nt.nodes if n.type == 'BEVEL'), None)
        nt.links.new(nm.outputs['Normal'], bev.inputs['Normal'] if bev else sock(p, 'Normal'))


def main():
    scn = bpy.context.scene
    clear_previous()
    parts = organise()
    if not parts:
        raise RuntimeError('Import "shamli-house.glb" first (File > Import > glTF 2.0), then run this script again.')
    gpu = setup_render(scn)
    el, az = sun_position(DATE, TIME)
    rig = tagged_collection('Shamli cameras and sun')
    sky = setup_world(scn, rig, el, az)
    stats = tweak_materials([o for c in parts for o in c.objects])
    night = tagged_collection('Night lights', rig)
    n_lights = add_night_lights(night)
    cams = add_cameras(rig)
    add_shots(cams)
    compass = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW'][int((math.degrees(az) + 11.25) % 360 // 22.5)]
    lines = [
        'Rendering on: ' + ('GPU (%s)' % gpu if gpu != 'CPU' else 'CPU (no supported GPU found)'),
        'Sky: %s, sun %.0f deg up in the %s, %04d-%02d-%02d %02d:%02d' % (sky, math.degrees(el), compass, DATE[0], DATE[1], DATE[2], TIME[0], TIME[1]),
        'Materials: %d (%d glass let sun through, %d rounded edges, %d with surface variation)' % (stats['materials'], stats['glass'], stats['rounded'], stats['varied']),
        'Cameras: %d on frames 1-%d. F12 renders the current frame; Render > Render Animation renders them all' % (len(cams), len(cams)),
        'Night lights: %d from the electrical plan (%s)' % (n_lights, 'on' if NIGHT else 'off: set NIGHT = True'),
        'Pictures go to: ' + os.path.dirname(OUTPUT),
    ]
    if el < 0 and not NIGHT:
        lines.append('The sun is below the horizon at that time: set NIGHT = True or pick a daytime TIME.')
    report(lines)


def report(lines):
    print('Shamli setup: ' + ' | '.join(lines))
    try:
        def draw(self, context):
            for ln in lines:
                self.layout.label(text=ln)
        bpy.context.window_manager.popup_menu(draw, title='Shamli house is set up', icon='INFO')
    except Exception:
        pass

main()

# Scanned textures: add lines like these here and run the script again (names are the materials in Blender;
# size_m is how many metres one tile of the picture covers):
# retexture('wallLiving', '/Users/you/Textures/plaster_diff_2k.jpg', size_m=2.0,
#           roughness_image='/Users/you/Textures/plaster_rough_2k.jpg', normal_image='/Users/you/Textures/plaster_nor_gl_2k.jpg')
