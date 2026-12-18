bl_info = {
    "name": "NPR Addon",
    "author": "Starch",
    "version": (0, 1, 0),
    "blender": (4, 5, 0),
    "location": "View3D > Sidebar > NPR",
    "description": "2D anime-style NPR nature asset generator (bush, cloud, grass, rock...)",
    "category": "Render",
}

#from . import properties
from . import node_assets  # noqa: F401  純工具函式,沒有 bpy.types class 要註冊
from . import operators
from . import ui

# modules = (properties, operators, ui)
modules = (operators, ui)

def register():
    for m in modules:
        m.register()


def unregister():
    for m in reversed(modules):
        m.unregister()


if __name__ == "__main__":
    register()
