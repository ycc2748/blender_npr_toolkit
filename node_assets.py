import bpy
import os

ASSET_BLEND_FILENAME = "npr_assets.blend"

# ---------------------------------------------------------------------------
# Every time a new generator is finished (cloud / grass / rock...), just add
# one entry in this format. The UI and Operator will automatically show the
# matching button and settings panel; no other files need to change.
#
# The "node_group" string must exactly match the name shown at the top left
# of the Group node in the Geometry Nodes Editor (case and spaces included).
# ---------------------------------------------------------------------------
GENERATORS = {
    "Bush": {
        "node_group": "Bush generator",
        "modifier_name": "Bush Generator",
        "requires_selected_mesh": True
    },
    "Cloud": {
        "node_group": "Cloud generator",
        "modifier_name": "Cloud Generator",
        "requires_selected_mesh": True
    },
    "Grass": {
        "node_group": "Grass generator",
        "modifier_name": "Grass Generator",
        # Flag: this generator is not applied to the user's selected object;
        # instead, a new vertex-only object is created first
        "base_obj": "Grass_vert",
    },
    "Grass Ground (with vertex group weight paint)": {
        "node_group": "Grass ground generator",
        "modifier_name": "Grass Ground Generator",
        # Flag: this generator is not applied to the user's selected object;
        # instead, a new vertex-only object is created first
        "base_obj": "Grass_ground_vert",
        "base_plane": "Grass_ground_plane",
        # Display name of the Object-type input in the node group
        # (case-insensitive match), used to automatically put the newly
        # created ground plane into this field
        "ground_object_input": "Grass ground object",
        # Name of the vertex group to create on the new ground plane
        "vertex_group_name": "Group",
    },
    "Rock": {
        "node_group": "Rock generator",
        "modifier_name": "Rock Generator",
        "base_obj": "Rock_vert",
        "subsurf_levels": 2,
    },
    "Rock Scatter": {
        "node_group": "Rock scatter generator",
        "modifier_name": "Rock ScatterGenerator",
        "base_obj": "Rock_scatter_curve",
        "base_obj_type": "CURVE",
    },
    "Vine": {
        "node_group": "Vine generator",
        "modifier_name": "Vine Generator",
        # Flag: this generator is not applied to the user's selected object;
        # instead, a new object is created first. The type is set to CURVE
        # so the user can later enter Edit Mode and reshape the curve
        # to guide the vine's growth path
        "base_obj": "Vine_curve",
        "base_obj_type": "CURVE",
    },
}

TEXTURE_ASSETS = {
    "General texture": {
        "node_group": "custom_data",
        "modifier_name": "Custom Data",
        "requires_selected_mesh": True
    },
}

# Socket types whose Default (an ID reference) is not reliably copied into
# the modifier when the node group is assigned from Python
ID_SOCKET_TYPES = {
    'NodeSocketMaterial',
    'NodeSocketObject',
    'NodeSocketCollection',
    'NodeSocketImage',
}


def get_asset_path():
    """node_assets.py sits next to the assets/ folder, so compute the path from this file's own location"""
    addon_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(addon_dir, "assets", ASSET_BLEND_FILENAME)


def ensure_node_group(name):
    """
    If the current file already has a node group with this name, reuse it;
    only append it from assets/npr_assets.blend when it does not exist.
    This avoids duplicate .001 .002 data every time the button is pressed.
    """
    ng = bpy.data.node_groups.get(name)
    if ng:
        return ng

    path = get_asset_path()
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Asset file not found: {path}\n"
            f"Please save the .blend containing the node groups to this path/filename"
        )

    with bpy.data.libraries.load(path, link=False) as (data_from, data_to):
        if name not in data_from.node_groups:
            raise RuntimeError(
                f"Node group '{name}' does not exist in {path}. "
                f"Please check the node group name for typos"
            )
        data_to.node_groups = [name]

    ng = bpy.data.node_groups.get(name)
    ng.use_fake_user = True  # Prevent it from being purged on save when no object uses it yet
    return ng


def find_modifier(obj, node_group_name):
    """Check whether the object already has a Geometry Nodes modifier using this node group"""
    for m in obj.modifiers:
        if m.type == 'NODES' and m.node_group and m.node_group.name == node_group_name:
            return m
    return None


def get_modifier_input(mod, identifier):
    """
    Return the modifier's input property for a Group Input socket.
    Blender 5.2+ stores Geometry Nodes modifier inputs as real RNA properties
    under mod.properties.inputs instead of custom ID properties (mod["..."]).
    Returns None if the input is not exposed on the modifier.
    """
    return getattr(mod.properties.inputs, identifier, None)


def set_modifier_input(mod, identifier, value):
    """Set a modifier input value by socket identifier. Returns True on success."""
    prop = get_modifier_input(mod, identifier)
    if prop is None:
        return False
    prop.value = value
    return True


def apply_id_defaults(mod):
    """
    Copy the Default value of every ID-type Group Input socket
    (Material / Object / Collection / Image) into the modifier.
    Assigning mod.node_group from Python does not reliably fill these in,
    so without this the modifier fields stay empty.
    Call this right after mod.node_group = ng.
    """
    ng = mod.node_group
    if ng is None:
        return
    for item in ng.interface.items_tree:
        if item.item_type != 'SOCKET' or item.in_out != 'INPUT':
            continue
        if item.socket_type not in ID_SOCKET_TYPES:
            continue
        default = getattr(item, "default_value", None)
        if default is None:
            continue
        try:
            if not set_modifier_input(mod, item.identifier, default):
                print(f"[npr_addon] skip '{item.name}': not exposed on modifier")
        except (TypeError, AttributeError) as e:
            print(
                f"[npr_addon] cannot set '{item.name}' "
                f"({item.socket_type}, value={default!r}): {e}"
            )


def set_modifier_object_input(mod, ng, input_name, target_obj):
    """
    Find the Object-type socket by its Group Input display name
    (case-insensitive match) and set this modifier input to target_obj.
    Returns False if not found instead of raising, so the caller can decide
    whether to report a warning.
    """
    for item in ng.interface.items_tree:
        if item.item_type != 'SOCKET' or item.in_out != 'INPUT':
            continue
        if item.name.strip().lower() == input_name.strip().lower():
            return set_modifier_input(mod, item.identifier, target_obj)
    return False

def create_single_vert_object(name, location):
    """
    Create a new mesh object with a single vertex at the given location
    (usually the 3D cursor), link it to the active collection, and make it
    selected + active.
    Used by generators with base_mesh == "SINGLE_VERT" (e.g. Grass).
    """
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(0.0, 0.0, 0.0)], [], [])
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location

    context = bpy.context
    context.collection.objects.link(obj)

    for o in context.selected_objects:
        o.select_set(False)
    obj.select_set(True)
    context.view_layer.objects.active = obj

    return obj

def create_ground_plane_object(name, location, vertex_group_name="Group", size=2.0):
    """
    Create a Plane object at the given location with a vertex group attached.
    All vertex weights default to 1 (grass grows everywhere); the user can
    later use Weight Paint to paint areas without grass as 0.
    """
    half = size / 2.0
    verts = [
        (-half, -half, 0.0),
        (half, -half, 0.0),
        (half, half, 0.0),
        (-half, half, 0.0),
    ]
    faces = [(0, 1, 2, 3)]

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location

    bpy.context.collection.objects.link(obj)

    vg = obj.vertex_groups.new(name=vertex_group_name)
    vg.add(range(len(mesh.vertices)), 1.0, 'REPLACE')

    return obj


def create_curve_object(name, location, length=2.0):
    """
    Create a simple Bezier curve (two points, going up along Z) at the given
    location, link it to the active collection, and make it selected + active.
    The user can later enter Edit Mode and move the points to reshape it,
    so the Vine grows along this curve.
    Used by generators with base_obj_type == "CURVE" (e.g. Vine).
    """
    curve_data = bpy.data.curves.new(name, type='CURVE')
    curve_data.dimensions = '3D'

    spline = curve_data.splines.new('BEZIER')
    spline.bezier_points.add(1)  # new() already creates 1 point; add 1 more for 2 points

    p0 = spline.bezier_points[0]
    p0.co = (0.0, 0.0, 0.0)
    p0.handle_left_type = 'AUTO'
    p0.handle_right_type = 'AUTO'

    p1 = spline.bezier_points[1]
    p1.co = (0.0, 0.0, length)
    p1.handle_left_type = 'AUTO'
    p1.handle_right_type = 'AUTO'

    obj = bpy.data.objects.new(name, curve_data)
    obj.location = location

    context = bpy.context
    context.collection.objects.link(obj)

    for o in context.selected_objects:
        o.select_set(False)
    obj.select_set(True)
    context.view_layer.objects.active = obj

    return obj