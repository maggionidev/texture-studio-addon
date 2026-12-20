# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path

import bpy
from bpy.app.handlers import persistent


NAME = "Maggioni Texture Studio"
MARKER = "texture_studio_workspace"
EXPERIMENTAL_NAME = "Maggioni Texture Studio Lab"
EXPERIMENTAL_MARKER = "texture_studio_workspace_lab"


def is_experimental(workspace):
    return is_texture_studio(workspace) and bool(workspace.get(EXPERIMENTAL_MARKER))


def is_texture_studio(workspace):
    return workspace is not None and bool(workspace.get(MARKER))


@persistent
def rename_default_workspaces(_filepath=None):
    for entry in bpy.data.workspaces:
        if not entry.is_editable or not is_texture_studio(entry):
            continue
        legacy_name, current_name = (
            ("Texture Studio Lab", EXPERIMENTAL_NAME) if is_experimental(entry)
            else ("Texture Studio", NAME)
        )
        if entry.name == legacy_name:
            entry.name = current_name
        else:
            base, _, suffix = entry.name.rpartition(".")
            if base == legacy_name and suffix.isascii() and suffix.isdecimal():
                entry.name = f"{current_name}.{suffix}"


class TEXTURE_STUDIO_OT_open_workspace(bpy.types.Operator):
    bl_idname = "texture_studio.open_workspace"
    bl_label = "Open Maggioni Texture Studio Workspace"
    bl_description = "Open the Maggioni Texture Studio layout in this window"

    experimental: bpy.props.BoolProperty(
        name="Experimental Layout",
        description="Open Maggioni Texture Studio Lab with an additional Image Editor.", options={'SKIP_SAVE'},
    )

    @classmethod
    def poll(cls, context):
        return context.window is not None and not bpy.app.background

    def execute(self, context):
        window = context.window
        def matches(entry):
            return is_texture_studio(entry) and is_experimental(entry) == self.experimental

        if matches(window.workspace):
            return {'FINISHED'}
        target = next((entry for entry in bpy.data.workspaces if matches(entry)), None)
        if target is not None:
            window.workspace = target
            return {'FINISHED'}

        name = EXPERIMENTAL_NAME if self.experimental else NAME
        filename = "workspace_lab.blend" if self.experimental else "workspace.blend"
        path = Path(__file__).parent / "assets" / filename
        if not path.is_file():
            self.report({'ERROR'}, "The Maggioni Texture Studio workspace template is missing.")
            return {'CANCELLED'}
        try:
            return bpy.ops.workspace.append_activate(idname=name, filepath=str(path))
        except RuntimeError as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
