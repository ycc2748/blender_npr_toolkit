import bpy
from bpy.types import Panel
# from .operators import NPR_OT_apply_effect, NPR_OT_add_generator
from .operators import NPR_OT_add_generator
from .operators import NPR_OT_add_test_cube
from .operators import NPR_OT_add_texture
from .light_link import NPR_OT_update_light_dir
from . import node_assets


def draw_modifier_inputs(layout, mod):
    """Draw each Group Input socket of the node group as a property field"""
    ng = mod.node_group
    for item in ng.interface.items_tree:
        if item.item_type != 'SOCKET' or item.in_out != 'INPUT':
            continue
        if item.socket_type == 'NodeSocketGeometry':
            continue

        prop = node_assets.get_modifier_input(mod, item.identifier)
        if prop is None:
            layout.label(text=f"(Cannot display: {item.name})")
            continue
        layout.prop(prop, "value", text=item.name)


class NPR_PT_generators_panel(Panel):
    """Procedural nature asset generators: bush / cloud / grass / rock..."""
    bl_idname = "NPR_PT_generators_panel"
    bl_label = "Nature Generators"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "NPR"

    def draw(self, context):
        layout = self.layout
        obj = context.active_object

        col = layout.column(align=True)
        for key, info in node_assets.GENERATORS.items():
            row = col.row()
            if info.get("requires_selected_mesh"):
                row.enabled = (
                    obj is not None and obj.type == 'MESH' and obj.select_get()
                )
            op = row.operator(NPR_OT_add_generator.bl_idname, text=f"Add {key}", icon='ADD')
            op.generator_key = key

        if obj is None:
            return

        layout.separator()
        layout.prop(obj, "npr_light_collection")
        layout.operator(NPR_OT_update_light_dir.bl_idname, icon='LIGHT_SUN')
        layout.separator()
        
        for key, info in node_assets.GENERATORS.items():
            mod = node_assets.find_modifier(obj, info["node_group"])
            if mod is None:
                continue

            box = layout.box()
            box.label(text=f"{key} Settings", icon='GEOMETRY_NODES')
            draw_modifier_inputs(box, mod)

class NPR_PT_test_panel(Panel):
    bl_idname = "NPR_PT_test_panel"
    bl_label = "Test"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "NPR"

    def draw(self, context):
        layout = self.layout
        layout.operator(NPR_OT_add_test_cube.bl_idname, icon="MESH_CUBE")

class NPR_PT_texture_panel(Panel):
    bl_idname = "NPR_PT_texture_panel"
    bl_label = "Texture"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "NPR"

    def draw(self, context):
        layout = self.layout
        obj = context.active_object

        col = layout.column(align=True)
        for key, info in node_assets.TEXTURE_ASSETS.items():
            row = col.row()
            if info.get("requires_selected_mesh"):
                row.enabled = (
                    obj is not None and obj.type == 'MESH' and obj.select_get()
                )
            op = row.operator(NPR_OT_add_texture.bl_idname, text=f"Add {key}", icon='ADD')
            op.texture_key = key

        if obj is None:
            return

        layout.separator()

        for key, info in node_assets.TEXTURE_ASSETS.items():
            mod = node_assets.find_modifier(obj, info["node_group"])
            if mod is None:
                continue

            box = layout.box()
            box.label(text=f"{key} Settings", icon='GEOMETRY_NODES')
            draw_modifier_inputs(box, mod)

classes = (NPR_PT_generators_panel, NPR_PT_test_panel, NPR_PT_texture_panel)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)