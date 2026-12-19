import bpy
from mathutils import Vector
from . import node_assets

LIGHT_DIR_NAME = "Light dir"


def find_input_id(mod, name):
    """Find the modifier input identifier (e.g. 'Socket_3') by socket name."""
    ng = mod.node_group
    if ng is None:
        return None
    for item in ng.interface.items_tree:
        if item.item_type == 'SOCKET' and item.in_out == 'INPUT' and item.name == name:
            return item.identifier
    return None


def light_contribution(light_obj, target_pos):
    """Return (unit vector pointing toward the light, weight)."""
    data = light_obj.data
    if data.type == 'SUN':
        # A sun shines along its local -Z, so "toward the light" is local +Z
        d = light_obj.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))
        return d.normalized(), data.energy
    offset = light_obj.matrix_world.translation - target_pos
    dist2 = max(offset.length_squared, 1e-4)
    return offset.normalized(), data.energy / dist2


def compute_light_dir(obj, lights):
    """Weighted sum of all light directions, returned in the object's local space."""
    pos = obj.matrix_world.translation
    total = Vector((0.0, 0.0, 0.0))
    for l in lights:
        if l.type != 'LIGHT' or l.hide_render:
            continue
        d, w = light_contribution(l, pos)
        total += d * w
    if total.length < 1e-6:
        return None
    # GN works in object local space: convert so rotated objects stay correct
    local = obj.matrix_world.inverted().to_3x3() @ total
    return local.normalized()


def apply_light_dir(obj):
    """Write the computed direction into every 'Light dir' input on the object."""
    coll = obj.npr_light_collection
    if coll is None:
        return False
    new_dir = compute_light_dir(obj, coll.all_objects)
    if new_dir is None:
        return False
    changed = False
    for mod in obj.modifiers:
        if mod.type != 'NODES':
            continue
        sid = find_input_id(mod, LIGHT_DIR_NAME)
        if sid is None:
            continue
        prop = node_assets.get_modifier_input(mod, sid)
        if prop is None:
            continue
        if (Vector(prop.value) - new_dir).length > 1e-4:  # avoid useless writes
            prop.value = new_dir
            changed = True
    if changed:
        obj.update_tag()
    return changed


class NPR_OT_update_light_dir(bpy.types.Operator):
    """Compute Light dir from each object's Light Group and write it into its modifiers"""
    bl_idname = "npr.update_light_dir"
    bl_label = "Update Light Dir"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        count = sum(apply_light_dir(o) for o in context.scene.objects
                    if o.npr_light_collection)
        self.report({'INFO'}, f"Updated {count} objects")
        return {'FINISHED'}


classes = (NPR_OT_update_light_dir,)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)