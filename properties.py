import bpy
from bpy.types import PropertyGroup
from bpy.props import FloatProperty, BoolProperty, PointerProperty, EnumProperty


class NPR_Properties(PropertyGroup):
    """Global NPR style settings (outline, shading mode); the apply_effect operator will read these later"""

    outline_thickness: FloatProperty(
        name="Outline Thickness",
        description="Outline width",
        default=0.01,
        min=0.0,
        max=1.0,
    )
    enable_outline: BoolProperty(
        name="Enable Outline",
        description="Whether to enable the outline",
        default=True,
    )
    shading_mode: EnumProperty(
        name="Shading Mode",
        items=[
            ("CEL", "Cel Shading", "Stepped cel shading"),
            ("HATCH", "Hatching", "Hatched line shading"),
            ("FLAT", "Flat", "Flat color fill"),
        ],
        default="CEL",
    )


classes = (NPR_Properties,)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.npr_props = PointerProperty(type=NPR_Properties)
    bpy.types.Object.npr_light_collection = PointerProperty(
        name="Light Group", type=bpy.types.Collection)


def unregister():
    del bpy.types.Scene.npr_props
    del bpy.types.Object.npr_light_collection
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)