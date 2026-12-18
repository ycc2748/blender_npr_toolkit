import bpy
import bmesh
import mathutils
from bpy.types import Operator
from . import node_assets


class NPR_OT_add_generator(Operator):
    """Load the given Geometry Nodes generator from assets/npr_assets.blend and apply it to the selected object"""
    bl_idname = "npr.add_generator"
    bl_label = "Add NPR Generator"
    bl_description = "Add a procedural NPR nature asset generator"
    bl_options = {"REGISTER", "UNDO"}

    generator_key: bpy.props.StringProperty()

    @classmethod
    def poll(cls, context):
        # return context.active_object is not None and context.active_object.type == 'MESH'
        return True

    def execute(self, context):
        info = node_assets.GENERATORS.get(self.generator_key)
        if info is None:
            self.report({"ERROR"}, f"Unknown generator: {self.generator_key}")
            return {"CANCELLED"}

        ground_obj = None  # Only used by generators with base_plane

        if "base_obj" in info:
            # Grass / Grass Ground style generators: do not depend on the user's
            # selection; create a new object directly at the 3D cursor
            cursor_loc = context.scene.cursor.location

            if info.get("base_obj_type") == "CURVE":
                obj = node_assets.create_curve_object(info["base_obj"], cursor_loc)
            else:
                obj = node_assets.create_single_vert_object(info["base_obj"], cursor_loc)



            if "base_plane" in info:
                ground_obj = node_assets.create_ground_plane_object(
                    info["base_plane"],
                    cursor_loc,
                    vertex_group_name=info.get("vertex_group_name", "Group"),
                )
                # The vert is the child, the plane is the parent.
                # Don't use ground_obj.matrix_world here (for a freshly created
                # object, matrix_world may not be updated by the depsgraph yet;
                # reading an identity matrix makes the offset apply twice and
                # produces a long tail). Build the Translation matrix by hand,
                # since ground_obj only has location, no rotation or scale.
                obj.parent = ground_obj
                obj.matrix_parent_inverse = mathutils.Matrix.Translation(-ground_obj.location)
        else:
            # Bush / Cloud style generators: applied to the user's currently selected mesh object
            obj = context.active_object
            if obj is None or obj.type != 'MESH':
                self.report({"ERROR"}, "Please select a Mesh object first")
                return {"CANCELLED"}

        try:
            ng = node_assets.ensure_node_group(info["node_group"])
        except Exception as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}

        if node_assets.find_modifier(obj, ng.name):
            self.report({"WARNING"}, f"{obj.name} already has {info['node_group']}")
            return {"CANCELLED"}

        mod = obj.modifiers.new(name=info["modifier_name"], type='NODES')
        mod.node_group = ng
        # Fill in Material / Object / Collection / Image defaults from the node group
        node_assets.apply_id_defaults(mod)
        obj.visible_shadow = False

        # Handle the Subdivision modifier
        levels = info.get("subsurf_levels")
        if levels:
            subsurf = obj.modifiers.new(name="Subdivision", type='SUBSURF')
            subsurf.subdivision_type = info.get("subsurf_type", "CATMULL_CLARK")
            subsurf.levels = levels
            subsurf.render_levels = levels
            subsurf.use_limit_surface = True

        if ground_obj is not None:
            input_name = info.get("ground_object_input")
            if input_name:
                found = node_assets.set_modifier_object_input(mod, ng, input_name, ground_obj)
                if not found:
                    self.report(
                        {"WARNING"},
                        f"No Object input named '{input_name}' found in '{ng.name}'. "
                        f"Please drag {ground_obj.name} into the matching field manually",
                    )

            self.report(
                {"WARNING"},
                f"Created Vertex Group '{info.get('vertex_group_name')}' on {ground_obj.name} "
                f"(all weights default to 1). Enter Weight Paint mode and paint "
                f"areas without grass as 0",
            )

        return {"FINISHED"}

class NPR_OT_add_test_cube(Operator):
    bl_idname = "npr.add_test_cube"
    bl_label = "Add Test Cube"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        bpy.ops.mesh.primitive_cube_add(size=1)
        obj = context.active_object

        bm = bmesh.new()
        bm.from_mesh(obj.data)

        bmesh.ops.pointmerge(bm, verts=bm.verts, merge_co=(0, 0, 0))

        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

        return {"FINISHED"}



class NPR_OT_add_texture(Operator):
    """Load the given Geometry Nodes texture asset from assets/npr_assets.blend and apply it to the selected object"""
    bl_idname = "npr.add_texture"
    bl_label = "Add NPR Texture"
    bl_description = "Add a procedural NPR texture"
    bl_options = {"REGISTER", "UNDO"}

    texture_key: bpy.props.StringProperty()

    @classmethod
    def poll(cls, context):
        # return context.active_object is not None and context.active_object.type == 'MESH'
        return True

    def execute(self, context):
        info = node_assets.TEXTURE_ASSETS.get(self.texture_key)
        if info is None:
            self.report({"ERROR"}, f"Unknown texture asset: {self.texture_key}")
            return {"CANCELLED"}

        ground_obj = None  # Only used by assets with base_plane


        obj = context.active_object
        if obj is None or obj.type != 'MESH':
            self.report({"ERROR"}, "Please select a Mesh object first")
            return {"CANCELLED"}

        try:
            ng = node_assets.ensure_node_group(info["node_group"])
        except Exception as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}

        if node_assets.find_modifier(obj, ng.name):
            self.report({"WARNING"}, f"{obj.name} already has {info['node_group']}")
            return {"CANCELLED"}

        mod = obj.modifiers.new(name=info["modifier_name"], type='NODES')
        mod.node_group = ng
        # Fill in Material / Object / Collection / Image defaults from the node group
        node_assets.apply_id_defaults(mod)
        obj.visible_shadow = False

        # Handle the Subdivision modifier
        levels = info.get("subsurf_levels")
        if levels:
            subsurf = obj.modifiers.new(name="Subdivision", type='SUBSURF')
            subsurf.subdivision_type = info.get("subsurf_type", "CATMULL_CLARK")
            subsurf.levels = levels
            subsurf.render_levels = levels
            subsurf.use_limit_surface = True

        if ground_obj is not None:
            input_name = info.get("ground_object_input")
            if input_name:
                found = node_assets.set_modifier_object_input(mod, ng, input_name, ground_obj)
                if not found:
                    self.report(
                        {"WARNING"},
                        f"No Object input named '{input_name}' found in '{ng.name}'. "
                        f"Please drag {ground_obj.name} into the matching field manually",
                    )

            self.report(
                {"WARNING"},
                f"Created Vertex Group '{info.get('vertex_group_name')}' on {ground_obj.name} "
                f"(all weights default to 1). Enter Weight Paint mode and paint "
                f"areas without grass as 0",
            )

        return {"FINISHED"}

classes = (NPR_OT_add_generator, NPR_OT_add_test_cube, NPR_OT_add_texture)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)