"""Build source/reel.blend from build/scene.json, which reel.py measures from
storyboard.html. Run it through `reel.py build`.

This file is the project's own copy: change it to give this reel motion the
storyboard cannot describe. Everything it makes is ordinary Blender data:

  Reel
    Camera            a rig that orbits slowly, and the camera that pushes in
    Backgrounds       one plane per beat
    1 hook, 2 ...     per beat: an empty per moving group, carrying its
                      location, scale, rotation and `opacity` keys, with the
                      text, boxes and images as children
  Timeline markers    one per beat
  Materials           one per brand token, shared by everything in that colour

Moves have two keys each. A CSS cubic-bezier is exactly one Blender Bezier
segment, so the curves stay few, exact and editable.
"""

import json
import math
from functools import cache
from pathlib import Path

import bpy
from bpy_extras import anim_utils
from mathutils import Vector

PROJECT = Path(__file__).resolve().parent.parent
SCENE = json.loads((PROJECT / "build/scene.json").read_text())
FPS, TOTAL, W, H = (SCENE[k] for k in ["fps", "total", "width", "height"])

# --- Motion: the numbers to play with ---------------------------------------------

OUT = (0.23, 1, 0.32, 1)  # fast start, long settle
IN = (0.5, 0, 0.75, 0)
IN_OUT = (0.45, 0, 0.55, 1)
LINEAR = (1 / 3, 1 / 3, 2 / 3, 2 / 3)

ENTER = 15  # frames
EXIT = SCENE["exit"]  # set in reel.py, which ends each beat's content this much early
SECTION_RISE = 20
SHOT_MOVE = FPS  # frames a push-in on an image takes
UNIT = min(W, H) / 1080  # 1 at 1080p (9:16, 4:5, 16:9), 2 at 4K
RISE, LIFT = round(40 * UNIT), round(6 * UNIT)  # px a group rises as it enters, and a word as it is spoken
UNSPOKEN = 0.3  # opacity of a word before it is spoken

# The camera is never closer than where the storyboard was measured, so a push
# cannot carry text out of the safe zone.
PUSH = 0.96  # it starts the first and last beat this much wider
YAW, PITCH = 1.0, 0.5  # degrees of orbit over the whole reel
DEPTHS = {"back": -40.0 * UNIT, "mid": -14.0 * UNIT, "front": 0.0}  # one unit is 100 px at z = 0
BACKGROUND_Z = -70.0 * UNIT

# --- Space -------------------------------------------------------------------------
# A deeper layer is scaled up by its distance, so that with the camera at rest
# everything lands on the pixel the browser put it.

LENS, SENSOR = 72, 36
DIST = W / 100 * LENS / SENSOR


def depth_scale(z):
    return (DIST - z) / DIST


def world(x, y, z):
    k = depth_scale(z)
    return Vector((k * (x - W / 2) / 100, k * (H / 2 - y) / 100, z))


# --- Keys --------------------------------------------------------------------------


def animate(data, path, keys, index=0):
    """Key `path` from [(frame, value, ease into it), ...]; one value sets it once."""
    moves = [keys[0]]
    for key in keys[1:]:
        if key[0] > moves[-1][0]:
            moves.append(key)
        else:  # two moves overlap: the later one takes over
            moves[-1] = (moves[-1][0], key[1], moves[-1][2])
    if not data.animation_data:
        data.animation_data_create()
    anim = data.animation_data
    if not anim.action:
        anim.action = bpy.data.actions.new(data.name)
        anim.action_slot = anim.action.slots.new(data.id_type, data.name)
    curve = anim_utils.action_ensure_channelbag_for_slot(anim.action, anim.action_slot).fcurves.new(path, index=index)
    curve.keyframe_points.add(len(moves))
    points = curve.keyframe_points
    for point, (frame, value, _) in zip(points, moves):
        point.co = frame, value
        point.interpolation = "BEZIER"
        point.handle_left_type = point.handle_right_type = "FREE"
        point.handle_left, point.handle_right = (frame - 1, value), (frame + 1, value)
    for a, b, (_, _, (x1, y1, x2, y2)) in zip(points, points[1:], moves[1:]):
        (fa, va), (fb, vb) = a.co, b.co
        a.handle_right = fa + x1 * (fb - fa), va + y1 * (vb - va)
        b.handle_left = fa + x2 * (fb - fa), va + y2 * (vb - va)
    curve.update()


def opacity_driver(obj, group, base):
    """The object's alpha follows its group's opacity, times its own `lit` if it has one."""
    driver = obj.driver_add("color", 3).driver
    own = [("lit", obj)] if "lit" in obj else []
    for name, source in [("opacity", group), *own]:
        variable = driver.variables.new()
        variable.name = name
        variable.targets[0].id, variable.targets[0].data_path = source, f'["{name}"]'
    driver.expression = " * ".join(["opacity", *(name for name, _ in own), f"{base:.4f}"])


# --- Materials ---------------------------------------------------------------------
# Unlit. Colours stay sRGB values from here to the PNG (the Raw view transform),
# so brand colours are exact and transparency blends as it does in the browser.


def material(name):
    mat = bpy.data.materials.new(name)
    mat.surface_render_method = "BLENDED"
    mat.node_tree.nodes.clear()
    return mat, mat.node_tree.nodes.new, mat.node_tree.links.new


def emit(new, link, color, *alphas):
    """Emit `color`; its alpha is the object's own times each of `alphas`."""
    info, light, clear = new("ShaderNodeObjectInfo"), new("ShaderNodeEmission"), new("ShaderNodeBsdfTransparent")
    blend, out = new("ShaderNodeMixShader"), new("ShaderNodeOutputMaterial")
    alpha = info.outputs["Alpha"]
    for factor in alphas:
        product = new("ShaderNodeMath")
        product.operation = "MULTIPLY"
        link(alpha, product.inputs[0])
        link(factor, product.inputs[1])
        alpha = product.outputs[0]
    link(color, light.inputs["Color"])
    link(alpha, blend.inputs[0])
    link(clear.outputs[0], blend.inputs[1])
    link(light.outputs[0], blend.inputs[2])
    link(blend.outputs[0], out.inputs["Surface"])


def color_name(color):
    key = [round(c * 255) for c in color[:3]]
    token = next((name for name, value in SCENE["tokens"].items() if [round(c * 255) for c in value[:3]] == key), None)
    return token or "#" + "".join(f"{c:02x}" for c in key)


def flat(color):
    name = color_name(color)
    if name not in bpy.data.materials:
        mat, new, link = material(name)
        rgb = new("ShaderNodeRGB")
        rgb.name = rgb.label = "Colour"
        rgb.outputs[0].default_value = (*color[:3], 1)
        emit(new, link, rgb.outputs[0])
    return bpy.data.materials[name]


def shadow_material(color):
    """Fades over the bands set by the object's x0..x1 and y0..y1, in plane units from its centre."""
    name = f"{color_name(color)} shadow"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, new, link = material(name)
    rgb, coords, split = new("ShaderNodeRGB"), new("ShaderNodeTexCoord"), new("ShaderNodeSeparateXYZ")
    rgb.outputs[0].default_value = (*color[:3], 1)
    link(coords.outputs["UV"], split.inputs[0])
    fades = []
    for axis in "xy":
        centred, fade = new("ShaderNodeMath"), new("ShaderNodeMapRange")
        centred.operation, centred.inputs[1].default_value = "SUBTRACT", 0.5
        distance = new("ShaderNodeMath")
        distance.operation = "ABSOLUTE"
        fade.interpolation_type = "SMOOTHSTEP"
        link(split.outputs[axis.upper()], centred.inputs[0])
        link(centred.outputs[0], distance.inputs[0])
        link(distance.outputs[0], fade.inputs["Value"])
        for bound, socket in (("0", "From Min"), ("1", "From Max")):
            attribute = new("ShaderNodeAttribute")
            attribute.attribute_type, attribute.attribute_name = "OBJECT", axis + bound
            link(attribute.outputs["Fac"], fade.inputs[socket])
        fades.append(fade.outputs["Result"])
    emit(new, link, rgb.outputs[0], *fades)
    return mat


def image_material(item):
    """The picture, cropped as object-fit left it; its shots zoom the mapping, so the frame stays put."""
    mat, new, link = material(f"{item['name']} picture")
    coords, zoom, picture = new("ShaderNodeTexCoord"), new("ShaderNodeMapping"), new("ShaderNodeTexImage")
    zoom.name = zoom.label = "Zoom"
    picture.image = bpy.data.images.load(str(PROJECT / item["file"].lstrip("/")), check_existing=True)
    picture.image.colorspace_settings.name = "Non-Color"
    picture.extension = "EXTEND"
    link(coords.outputs["UV"], zoom.inputs["Vector"])
    link(zoom.outputs["Vector"], picture.inputs["Vector"])
    emit(new, link, picture.outputs["Color"], picture.outputs["Alpha"])

    crop = item["crop"]
    origin, size = (crop["x"], 1 - crop["y"] - crop["h"]), (crop["w"], crop["h"])

    def mapping(scale, focus):
        location = [o + s * f * (1 - 1 / scale) for o, s, f in zip(origin, size, focus)]
        return location, [s / scale for s in size]

    states = [(0, *mapping(1, (0.5, 0.5)))]
    for shot in item["shots"]:
        states.append((shot["start"], *mapping(shot["scale"], (shot["x"], 1 - shot["y"]))))
    for socket, part in ((1, 1), (3, 2)):  # the mapping's Location and Scale
        for axis in range(2):
            zoom.inputs[socket].default_value[axis] = states[0][part][axis]
            if len(states) > 1:
                keys = [(0, states[0][part][axis], LINEAR)]
                for before, after in zip(states, states[1:]):
                    keys += [(after[0], before[part][axis], LINEAR), (after[0] + SHOT_MOVE, after[part][axis], IN_OUT)]
                animate(mat.node_tree, f'nodes["Zoom"].inputs[{socket}].default_value', keys, axis)
    return mat


# --- Objects ---------------------------------------------------------------------------


def add(name, data, collection, parent=None, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.parent, obj.location = parent, location
    return obj


def outline(w, h, r, segments=10):
    """A rounded rectangle around the origin, in px."""
    corners = [(w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90), (r - w / 2, r - h / 2, 180), (w / 2 - r, r - h / 2, 270)]
    steps = range(segments + 1) if r else [0]
    return [
        (cx + r * math.cos(math.radians(a + 90 * s / segments)), cy + r * math.sin(math.radians(a + 90 * s / segments)))
        for cx, cy, a in corners
        for s in steps
    ]


def plane(name, item, centre, hole=0.0):
    """The item's box as a mesh around its group's centre, with UVs over its bounds.

    Blended surfaces are sorted by their origins. Sharing the group's origin
    leaves the order to z alone, also when the group is tilted."""
    w, h, r = item["w"], item["h"], item.get("radius", 0)
    points = outline(w, h, r)
    faces = [range(len(points))]
    if hole:
        n = len(points)
        points += outline(w - 2 * hole, h - 2 * hole, max(0, r - hole)) if r > hole or not r else [(x * (1 - 2 * hole / w), y * (1 - 2 * hole / h)) for x, y in points]
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    dx, dy = item["x"] + w / 2 - centre[0], centre[1] - item["y"] - h / 2
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([((x + dx) / 100, (y + dy) / 100, 0) for x, y in points], [], faces)
    uv = mesh.uv_layers.new()
    for loop in mesh.loops:
        x, y = points[loop.vertex_index]
        uv.data[loop.index].uv = (x / w + 0.5, y / h + 0.5)
    return mesh


def shadow(item, centre):
    """A blurred box. Each edge fades over two sigma either side of it; a box
    narrower than that never reaches full strength, so its peak is lower."""
    sigma, peak, bands = item["sigma"], 1.0, {}
    grown = {"x": item["x"] - 3 * sigma, "y": item["y"] - 3 * sigma, "w": item["w"] + 6 * sigma, "h": item["h"] + 6 * sigma}
    for axis, half, size in (("x", item["w"] / 2, grown["w"]), ("y", item["h"] / 2, grown["h"])):
        bands[axis + "0"], bands[axis + "1"] = (half + 2 * sigma) / size, (half - 2 * sigma) / size
        t = min(1.0, (half + 2 * sigma) / (4 * sigma))
        peak *= math.erf(half / (sigma * math.sqrt(2))) / (t * t * (3 - 2 * t))
    return plane("Shadow", grown, centre), bands, peak


class Type:
    """A font, measured. Blender sizes text by the font's bounding box, not the
    em, and ignores kerning pairs, so both come from the browser instead."""

    probe = None

    def __init__(self, spec):
        self.font = bpy.data.fonts.load(str(PROJECT / spec["file"]))
        self.em = max(v[1] for v in self.bounds("H")) / spec["cap"]
        self.bar = max(v[0] for v in self.bounds("|"))

    def bounds(self, body):
        Type.probe.data.font, Type.probe.data.body = self.font, body
        graph = bpy.context.evaluated_depsgraph_get()
        graph.update()
        return Type.probe.evaluated_get(graph).bound_box

    @cache
    def advance(self, char):
        return (max(v[0] for v in self.bounds(char + "|")) - self.bar) / self.em

    def text(self, name, run, size, centre):
        """Text on the browser's baseline, each letter kerned to the browser's position."""
        curve = bpy.data.curves.new(name, "FONT")
        curve.font, curve.body = self.font, run["text"]
        for letter, char, here, after in zip(curve.body_format, run["text"], run["at"], run["at"][1:]):
            # Blender stretches a letter's advance by kerning / 40.
            letter.kerning = 40 * ((after - here) / size / self.advance(char) - 1)
        scale = size / 100 / self.em
        curve.offset_x = (run["x"] - centre[0]) / 100 / scale
        curve.offset_y = (centre[1] - run["baseline"]) / 100 / scale
        return curve, scale


# --- Beats ---------------------------------------------------------------------------------


def group_keys(empty, group, beat, rest, scale):
    """The group's entrance, drift and exit."""
    start, end, last = group["start"], group["end"], beat is SCENE["frames"][-1]
    motion = group["motion"]
    travel = {"rise": (0, -RISE), "slide-left": (W, 0), "slide-right": (-W, 0)}.get(motion, (0, 0))
    enter = FPS if motion.startswith("slide") else ENTER
    leave = 0 if last or group.get("continues") else RISE / 2
    for axis in range(2):
        stay = rest[axis]
        keys = [(start, stay + travel[axis] * scale / 100, LINEAR), (start + enter, stay, OUT)]
        if axis and leave:
            keys += [(end, stay, LINEAR), (end + EXIT, stay + leave * scale / 100, IN)]
        if any(k[1] != stay for k in keys):
            animate(empty, "location", keys, axis)
    if motion == "pop":
        for axis in range(3):
            animate(empty, "scale", [(start, 0.9 * scale, LINEAR), (start + enter, scale, OUT)], axis)
    if group["tilt"]:
        tilt = math.radians(group["tilt"])
        for axis, (a, b) in enumerate([(tilt * 0.3, -tilt * 0.15), (-tilt, tilt * 0.6)]):
            animate(empty, "rotation_euler", [(start, a, LINEAR), (beat["end"], b, IN_OUT)], axis)

    if start == 0:
        keys = [(0, 1, LINEAR)]  # the first frame is the cover, so it is never empty
    elif group.get("continued"):
        keys = [(start, 0, LINEAR), (start + EXIT, 1, LINEAR)]
    elif motion == "none":
        keys = [(start, 0, LINEAR), (start + 1, 1, LINEAR)]
    else:
        keys = [(start, 0, LINEAR), (start + ENTER, 1, OUT)]
    if group.get("continues"):  # stays until its successor has faded in over it
        keys += [(end + EXIT, 1, LINEAR), (end + EXIT + 1, 0, LINEAR)]
    elif not last:
        keys += [(end, 1, LINEAR), (end + EXIT, 0, LINEAR)]
    animate(empty, '["opacity"]', keys)


def build_group(collection, number, beat, group, order, types):
    centre = group["x"] + group["w"] / 2, group["y"] + group["h"] / 2
    z = DEPTHS[group["depth"]] + 0.3 * order + 0.03 * number  # later is nearer
    scale = depth_scale(z)
    empty = add(f"{beat['id']} {group['name']}", None, collection, None, world(*centre, z))
    empty.scale = (scale,) * 3
    empty.empty_display_size = 0.5
    empty["opacity"] = 1.0
    group_keys(empty, group, beat, world(*centre, z), scale)

    def child(name, data, mat, opacity, **properties):
        obj = add(name, data, collection, empty, (0, 0, 0.002 * len(empty.children)))
        data.materials.append(mat)
        for key, value in properties.items():
            obj[key] = value
        opacity_driver(obj, empty, opacity)
        return obj

    for item in group["items"]:
        kind, opacity = item["type"], item["opacity"]
        if kind == "box":
            child("Box", plane("Box", item, centre), flat(item["color"]), opacity * item["color"][3])
        elif kind == "ring":
            child("Border", plane("Border", item, centre, item["border"]), flat(item["color"]), opacity * item["color"][3])
        elif kind == "shadow":
            mesh, bands, peak = shadow(item, centre)
            child("Shadow", mesh, shadow_material(item["color"]), opacity * item["color"][3] * peak, **bands)
        elif kind == "image":
            child(item["name"], plane(item["name"], item, centre), image_material(item), opacity)
        else:
            for run in item["runs"]:
                curve, size = types[item["font"]].text(run["text"], run, item["size"], centre)
                own = {"lit": 1.0} if "start" in run else {}
                obj = child(run["text"], curve, flat(item["color"]), opacity * item["color"][3], **own)
                obj.scale = (size,) * 3
                if own:
                    at = run["start"]
                    animate(obj, '["lit"]', [(at, UNSPOKEN, LINEAR), (at + 8, 1, OUT)])
                    animate(obj, "location", [(at, -LIFT / 100, LINEAR), (at + 8, 0, OUT)], 1)


def backgrounds(collection):
    """Each beat's colour, drawn over the last. Oversized, so camera moves never see past it."""
    margin = 0.3 * max(W, H)
    item = {"x": -margin, "y": -margin, "w": W + 2 * margin, "h": H + 2 * margin}
    for i, beat in enumerate(SCENE["frames"]):
        z = BACKGROUND_Z + i * UNIT  # far enough apart that the tilted camera keeps their order
        obj = add(f"{beat['id']} background", plane("Background", item, (W / 2, H / 2)), collection, None, (0, 0, z))
        obj.data.materials.append(flat(beat["background"]))
        obj.scale = (depth_scale(z),) * 3
        start = beat["start"]
        if not i:
            continue
        if beat["transition"] == "rise":
            hidden = -(H + margin + 100) / 100 * depth_scale(z)
            animate(obj, "location", [(start, hidden, LINEAR), (start + SECTION_RISE, 0, OUT)], 1)
        else:
            frames = 1 if beat["transition"] == "cut" else ENTER
            animate(obj, "color", [(start, 0, LINEAR), (start + frames, 1, LINEAR)], 3)


def camera(scene, collection):
    """Orbits the text layer, and settles in over the first and the last beat."""
    pivot = DEPTHS["mid"]
    rig = add("Camera rig", None, collection, None, (0, 0, pivot))
    for axis, angle in ((0, math.radians(PITCH)), (1, math.radians(YAW))):
        animate(rig, "rotation_euler", [(0, angle * (1 - 2 * axis) / 2, LINEAR), (TOTAL - 1, angle * (2 * axis - 1) / 2, IN_OUT)], axis)
    data = bpy.data.cameras.new("Camera")
    data.lens, data.sensor_width, data.sensor_fit = LENS, SENSOR, "HORIZONTAL"
    data.clip_start, data.clip_end = 1, max(500, round(DIST * 8))
    obj = add("Camera", data, collection, rig)
    rest, wide = DIST - pivot, (DIST - pivot) / PUSH
    first, last = SCENE["frames"][0], SCENE["frames"][-1]
    back = max(first["end"], last["start"] - EXIT)  # it steps back while the copy leaves
    animate(obj, "location", [(0, wide, LINEAR), (first["end"], rest, OUT), (back, rest, LINEAR), (last["start"], wide, IN_OUT), (TOTAL - 1, rest, OUT)], 2)
    scene.camera = obj


# --- Render settings --------------------------------------------------------------------------


def film_grain(scene, amount):
    """Monochrome grain. It also dithers flat colours, which compress into bands without it."""
    tree = bpy.data.node_groups.new("Film grain", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    new, link = tree.nodes.new, tree.links.new
    layers, coords, time = new("CompositorNodeRLayers"), new("CompositorNodeImageCoordinates"), new("CompositorNodeSceneTime")
    layers.scene = scene
    noise, seed, grain, mix = new("ShaderNodeTexNoise"), new("ShaderNodeMath"), new("ShaderNodeMath"), new("ShaderNodeMix")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 0.35 / UNIT, 0
    seed.operation, seed.inputs[1].default_value = "MULTIPLY", 1.618  # new grain every frame
    grain.name = grain.label = "Amount"
    grain.operation, grain.inputs[1].default_value, grain.inputs[2].default_value = "MULTIPLY_ADD", amount, -amount / 2
    mix.data_type, mix.blend_type, mix.inputs["Factor"].default_value = "RGBA", "ADD", 1
    a, b = [s for s in mix.inputs if s.type == "RGBA"]
    link(layers.outputs["Image"], coords.inputs["Image"])
    link(coords.outputs["Pixel"], noise.inputs["Vector"])
    link(time.outputs["Frame"], seed.inputs[0])
    link(seed.outputs[0], noise.inputs["W"])
    link(noise.outputs["Factor"], grain.inputs[0])
    link(layers.outputs["Image"], a)
    link(grain.outputs[0], b)
    link(next(s for s in mix.outputs if s.type == "RGBA"), new("NodeGroupOutput").inputs[0])
    scene.compositing_node_group = tree


def settings(scene):
    scene.frame_start, scene.frame_end = 0, TOTAL - 1
    render = scene.render
    render.engine = "BLENDER_EEVEE"
    render.fps, render.resolution_x, render.resolution_y, render.resolution_percentage = FPS, W, H, 100
    render.use_motion_blur, render.motion_blur_shutter = True, 0.5
    render.filter_size = 1.0
    render.dither_intensity = 0
    render.image_settings.file_format, render.image_settings.color_mode, render.image_settings.color_depth = "PNG", "RGB", "16"
    render.use_overwrite = False  # an interrupted render resumes; every build clears the frames
    render.use_sequencer = False  # the sequencer only holds the sound
    scene.eevee.taa_render_samples = 64
    scene.view_settings.view_transform, scene.view_settings.look = "Raw", "None"
    scene.world = bpy.data.worlds.new("Reel")
    scene.world.color = (0, 0, 0)
    render.use_compositing = SCENE["grain"] > 0
    if SCENE["grain"]:
        film_grain(scene, SCENE["grain"])


def ready_to_open(scene):
    """Opens on the rendered camera view, with the beats marked and the sound in sync."""
    for beat in SCENE["frames"]:
        scene.timeline_markers.new(beat["id"], frame=beat["start"])
    strips = scene.sequence_editor_create().strips
    strips.new_sound("Mix", str(PROJECT / "build/mix.wav"), channel=1, frame_start=0)
    scene.sync_mode = "AUDIO_SYNC"
    for screen in bpy.data.screens:
        for area in (a for a in screen.areas if a.type == "VIEW_3D"):
            area.spaces[0].shading.type = "RENDERED"
            area.spaces[0].region_3d.view_perspective = "CAMERA"
            area.spaces[0].overlay.show_overlays = False


def main():
    for data in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.collections, bpy.data.cameras, bpy.data.lights):
        for block in list(data):
            data.remove(block)
    scene = bpy.context.scene
    scene.name = "Reel"

    def collection(name):
        made = bpy.data.collections.new(name)
        scene.collection.children.link(made)
        return made

    Type.probe = add("Probe", bpy.data.curves.new("Probe", "FONT"), scene.collection)
    types = {key: Type(spec) for key, spec in SCENE["fonts"].items()}
    camera(scene, collection("Camera"))
    backgrounds(collection("Backgrounds"))
    for number, beat in enumerate(SCENE["frames"], 1):
        beat_collection = collection(f"{number} {beat['id']}")
        for order, group in enumerate(beat["groups"]):
            build_group(beat_collection, number, beat, group, order, types)
    bpy.data.objects.remove(Type.probe)
    settings(scene)
    ready_to_open(scene)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    target = str(PROJECT / "source/reel.blend")
    bpy.ops.wm.save_as_mainfile(filepath=target)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=target)


main()
