# SPDX-License-Identifier: GPL-3.0-or-later

from contextlib import contextmanager
from pathlib import Path
from shutil import copy2, copyfileobj
from sys import intern
from tempfile import NamedTemporaryFile
from uuid import uuid4

import bpy

from . import decals, filters, layers, masks, materials, painting, workspace


LIBRARY_NAME = "Maggioni Texture Studio Presets"
_LEGACY_LIBRARY_NAME = "Texture Studio Presets"
PRESET_KEY = "texture_studio_material_preset"
SCHEMA = 1
KIND_KEY = "texture_studio_preset_kind"
TITLE_KEY = "texture_studio_preset_title"
CATEGORY_KEY = "texture_studio_preset_category"
KINDS = (
    ('MATERIAL', "Material", "A Fill Layer with the material base values for its preview"),
    ('LAYER', "Layer", "An editable layer or layer collection"),
    ('MASK', "Mask", "The active layer's mask"),
)
FOLDERS = {'MATERIAL': "", 'LAYER': "layers", 'MASK': "masks"}
FACTORY_SOURCE = Path(__file__).with_name("factory_presets")
FACTORY_TAG = "Starter Collection"


def directory(*, create=False):
    return Path(bpy.utils.extension_path_user(__package__, path="presets", create=create))


def _factory_folder():
    return directory() / "factory"


def _factory_path(path):
    return path.is_relative_to(_factory_folder())


def _sync_factory_assets(kind):
    sources = list((FACTORY_SOURCE / FOLDERS[kind]).glob("*.blend"))
    if not sources:
        return
    folder = _factory_folder() / FOLDERS[kind]
    folder.mkdir(parents=True, exist_ok=True)
    for source in sources:
        destination = folder / source.name
        if destination.is_file():
            shipped, installed = source.stat(), destination.stat()
            if (shipped.st_size, shipped.st_mtime_ns) == (installed.st_size, installed.st_mtime_ns):
                continue
        with NamedTemporaryFile(prefix=".factory-", suffix=".tmp", dir=folder, delete=False) as file:
            temp = Path(file.name)
        try:
            copy2(source, temp)
            temp.replace(destination)
        finally:
            temp.unlink(missing_ok=True)


def _entries(kind='MATERIAL', *, include_factory=True):
    entries = list((directory() / FOLDERS[kind]).glob("*.blend"))
    if include_factory:
        _sync_factory_assets(kind)
        entries.extend((_factory_folder() / FOLDERS[kind]).glob("*.blend"))
    for path in sorted(entries, key=lambda entry: entry.name[34:].casefold()):
        key, separator, name = path.stem.partition("--")
        if separator and len(key) == 32 and all(char in "0123456789abcdef" for char in key):
            yield key, name, path


def _all_entries(*, include_factory=True):
    for kind in FOLDERS:
        for key, name, path in _entries(kind, include_factory=include_factory):
            yield key, name, path, kind


def _choices(operator, _context):
    return [(intern(key), intern(name), FACTORY_TAG if _factory_path(path) else "")
            for key, name, path in _entries(operator.kind)]


def _library_choices(operator, _context):
    personal_only = getattr(operator, "action", 'DELETE') in {'CATEGORY', 'DELETE'}
    return [(intern(key), intern(f"{kind.title()} - {name}"), FACTORY_TAG if _factory_path(path) else "")
            for key, name, path, kind in _all_entries(include_factory=not personal_only)]


def _find(key):
    return next(((name, path, kind) for entry, name, path, kind in _all_entries() if entry == key), None)


def selected_preset(context):
    asset = context.asset
    if (asset is None or asset.id_type != 'MATERIAL' or asset.local_id is not None
            or not any(item.full_path == asset.full_path for item in context.selected_assets)):
        return None
    path = Path(asset.full_library_path)
    return next((key for key, _, entry, _ in _all_entries() if entry == path), None)


def _datablocks():
    return set(bpy.data.materials) | set(bpy.data.node_groups) | set(bpy.data.images) | set(bpy.data.texts)


def _discard_unused(created):
    # Strip the fake user only on the temporary material created or appended here.
    for material in (item for item in created if isinstance(item, bpy.types.Material)):
        material.use_fake_user = False
    while unused := {item for item in created if item.users == 0}:
        bpy.data.batch_remove(ids=unused)
        created -= unused


def _active_fill(material):
    shader, stack, conflict = layers.inspect(material)
    if conflict or stack is None:
        raise ValueError(conflict or "Select a Fill Layer to save.")
    layer = layers.active(material, stack.node_tree)
    if (layer is None or layers.is_group(layer) or filters.kind(layer)
            or painting.image_node(layer) or decals.image_node(layer)):
        raise ValueError("Select a Fill Layer to save.")
    return shader, layer


def _active_layer(material):
    shader, stack, conflict = layers.inspect(material)
    if conflict or stack is None:
        raise ValueError(conflict or "Select a layer first.")
    layer = layers.active(material, stack.node_tree)
    if layer is None:
        raise ValueError("Select a layer first.")
    return shader, layer


def _source_mask(layer):
    mask = masks.attached(layer, layer[layers.LAYER_ID])
    if not masks.owns_opacity(mask, layer.inputs["Opacity"]):
        raise ValueError("Select a layer with an intact Maggioni Texture Studio mask.")
    masks.validate_controls(mask)
    return mask


def _set_category(asset, category):
    previous = asset.get(CATEGORY_KEY, "")
    tags = asset.asset_data.tags
    if previous and (tag := tags.get(f"Category: {previous}")) is not None:
        tags.remove(tag)
    if category:
        tags.new(f"Category: {category}", skip_if_exists=True)
    asset[CATEGORY_KEY] = category


def _validate_title(title):
    if (not isinstance(title, str) or not title or title.endswith(".") or any(ord(char) < 32 or char in '<>:"/\\|?*' for char in title)
            or len(title.encode("utf-8")) > 120):
        raise ValueError("Enter a name without path characters or a final dot.")


def _validate_category(category):
    if (not isinstance(category, str) or len(category.encode("utf-8")) > 48
            or any(ord(char) < 32 for char in category)):
        raise ValueError("Enter a category of up to 48 bytes without control characters.")


def _snapshot(source, title, kind='MATERIAL', category=""):
    shader, layer = _active_fill(source) if kind == 'MATERIAL' else _active_layer(source)
    mask = _source_mask(layer) if kind == 'MASK' else None
    asset = materials.new_managed_material(title)
    target = materials.editable_group(asset)
    if kind == 'MASK':
        target.inputs["Base Color"].default_value = (0, 0, 0, 1)
        copy = layers.edit(asset, 'ADD')
        copy.inputs["Base Color"].default_value = (1, 1, 1, 1)
        masks.clone(mask, copy, copy[layers.LAYER_ID])
    else:
        for name, *_ in materials.CHANNELS:
            target.inputs[name].default_value = shader.inputs[name].default_value
        copy = layers.copy_to_material(source, asset)
    copy.label = title
    asset[PRESET_KEY] = SCHEMA
    asset[KIND_KEY] = kind
    asset[TITLE_KEY] = title
    asset.preview_render_type = 'SPHERE'
    asset.asset_mark()
    asset.asset_data.tags.new(kind.title())
    asset.asset_data.description = f"Maggioni Texture Studio {kind.lower()} preset. Apply it from the Library panel."
    _set_category(asset, category)
    return asset


def _validate_dependencies(asset):
    trees = [asset.node_tree]
    checked = set()
    if asset.animation_data and asset.animation_data.drivers:
        raise ValueError("Preset materials must contain no drivers.")
    while trees:
        tree = trees.pop()
        if tree is None or tree in checked:
            continue
        checked.add(tree)
        if tree.library or (tree.animation_data and tree.animation_data.drivers):
            raise ValueError("Preset node trees must be local and contain no drivers.")
        for node in tree.nodes:
            if node.type == 'SCRIPT':
                raise ValueError("Preset nodes must contain no scripts.")
            if node.type == 'GROUP':
                trees.append(node.node_tree)
            image = getattr(node, "image", None)
            if image and (image.library or not image.packed_file):
                raise ValueError("Pack all preset images in Blender before saving or importing.")


def _write(asset, title, *, target=None):
    _validate_dependencies(asset)
    if target is None:
        folder = directory(create=True) / FOLDERS[asset.get(KIND_KEY, 'MATERIAL')]
        folder.mkdir(exist_ok=True)
        target = folder / f"{uuid4().hex}--{title}.blend"
    with NamedTemporaryFile(prefix=".preset-", suffix=".tmp", dir=target.parent, delete=False) as file:
        temp = Path(file.name)
    try:
        bpy.data.libraries.write(str(temp), {asset}, path_remap='RELATIVE_ALL', fake_user=True, compress=True)
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def _load(path):
    before = _datablocks()
    try:
        with bpy.data.libraries.load(str(path), assets_only=True) as (source, target):
            if len(source.materials) != 1 or getattr(source, "libraries", ()):
                raise ValueError("Choose a self-contained Maggioni Texture Studio preset file.")
            title, = source.materials
            target.materials = source.materials
        asset = target.materials[0]
        if asset is None or asset.get(PRESET_KEY) != SCHEMA:
            raise ValueError("This Maggioni Texture Studio preset version is unsupported.")
        kind = asset.get(KIND_KEY, 'MATERIAL')
        if not isinstance(kind, str) or kind not in FOLDERS:
            raise ValueError("This Maggioni Texture Studio preset type is unsupported.")
        _, stack, conflict = layers.inspect(asset)
        if conflict or stack is None:
            raise ValueError(conflict or "The preset has no layer stack.")
        order = layers.ordered(stack.node_tree)
        active = order[-1] if order else None
        if active is None:
            raise ValueError("The preset has no layer.")
        if layers.has_merge_originals(active):
            if (kind == 'MASK' or len(order) < 3
                    or layers.merged_originals(stack.node_tree, active) != order[:-1]):
                raise ValueError("The merged preset has an invalid original layer range.")
        elif layers.is_group(active):
            if kind != 'LAYER' or any(layers.parent_id(node) != active[layers.LAYER_ID] for node in order[:-1]):
                raise ValueError("The preset has an invalid layer collection.")
        elif len(order) != 1 or layers.parent_id(active):
            raise ValueError("The preset must contain one layer or collection.")
        layers._select(asset, stack.node_tree, active)
        if kind == 'MATERIAL':
            _active_fill(asset)
        if kind == 'MASK':
            _source_mask(active)
        for node in order:
            layers._validate_snapshot_source(node)
        _validate_dependencies(asset)
        yield asset, active, kind, asset.get(TITLE_KEY, title)
    finally:
        _discard_unused(_datablocks() - before)


def _apply(material, key, kind='MATERIAL'):
    path = next((path for entry, _, path in _entries(kind) if entry == key), None)
    if path is None:
        raise ValueError("The selected preset is no longer available.")
    with _load(path) as (asset, source, saved_kind, _):
        if saved_kind != kind:
            raise ValueError("The preset does not match the selected type.")
        if kind != 'MASK':
            layers.copy_to_material(asset, material)
            return
        _, layer = _active_layer(material)
        if layers.is_merged(layer) or layers.merge_locked(layer):
            raise ValueError("Select an original layer or group for the mask preset.")
        opacity = layer.inputs["Opacity"]
        if opacity.is_linked or masks.attached(layer, layer[layers.LAYER_ID]):
            raise ValueError("Remove the current mask before applying a mask preset.")
        masks.clone(_source_mask(source), layer, layer[layers.LAYER_ID])


def _apply_to_object(obj, key):
    material = obj.active_material
    if not materials.is_managed(material):
        raise ValueError("Use a mesh with a Maggioni Texture Studio material in its active slot.")
    if material.is_editable:
        _apply(material, key)
        return

    # Older versions could natively link a preset over the managed slot. Recover
    # only when that slot still has one unambiguous, editable original.
    slot = obj.material_slots[obj.active_material_index]
    if (slot.link != 'OBJECT' or material.library is None or material.get(PRESET_KEY) != SCHEMA
            or Path(bpy.path.abspath(material.library.filepath)).parent not in {directory(), _factory_folder()}):
        raise ValueError("The active Maggioni Texture Studio material is read-only.")
    candidates = set()
    for name, record in obj.items():
        if name.startswith("texture_studio_slot_") and record.get("index") == slot.slot_index:
            original = record.get("managed")
            if materials.editable_group(original) is not None and materials._slot_key(original) == name:
                candidates.add(original)
    if len(candidates) != 1:
        raise ValueError("Could not identify the original Maggioni Texture Studio material for this slot.")
    original, = candidates
    _apply(original, key)
    slot.material = original


def _browser_areas(context):
    return [area for area in context.screen.areas
            if area.type == 'FILE_BROWSER' and area.ui_type == 'ASSETS'
            and area.spaces.active.params is not None]


def _uses_preset_library(context, reference):
    return any(item.name == reference and not item.use_remote_url and Path(item.path) == directory()
               for item in context.preferences.filepaths.asset_libraries)


def _open_library(context):
    folder = directory(create=True)
    for kind in FOLDERS:
        _sync_factory_assets(kind)
    libraries = context.preferences.filepaths.asset_libraries
    entry = next((item for item in libraries if not item.use_remote_url and Path(item.path) == folder), None)
    if entry is None:
        entry = libraries.new(name=LIBRARY_NAME, directory=str(folder))
    elif entry.name == _LEGACY_LIBRARY_NAME:
        legacy_browsers = []
        for screen in bpy.data.screens:
            for browser in screen.areas:
                if browser.type == 'FILE_BROWSER' and browser.ui_type == 'ASSETS':
                    params = browser.spaces.active.params
                    if params is not None and params.asset_library_reference == entry.name:
                        legacy_browsers.append(params)
        entry.name = LIBRARY_NAME
        for params in legacy_browsers:
            params.asset_library_reference = entry.name
    area = min(_browser_areas(context), key=lambda browser: browser.y)
    if area.spaces.active.params.asset_library_reference != entry.name:
        area.spaces.active.params.asset_library_reference = entry.name
    window_id, area_id = context.window.as_pointer(), area.as_pointer()
    library_name = entry.name

    def refresh():
        window = next((item for item in bpy.context.window_manager.windows
                       if item.as_pointer() == window_id), None)
        if window is None:
            return
        with bpy.context.temp_override(window=window):
            browser = next((item for item in _browser_areas(bpy.context)
                            if item.as_pointer() == area_id), None)
            if browser is None or browser.spaces.active.params.asset_library_reference != library_name:
                return
            region = next(item for item in browser.regions if item.type == 'WINDOW')
            with bpy.context.temp_override(area=browser, region=region):
                bpy.ops.asset.library_refresh()
            browser.tag_redraw()

    # Refresh after Blender has finished the save operator and its UI notifications.
    bpy.app.timers.register(refresh, first_interval=.1)


def _refresh_preset_browsers():
    folder = directory()
    names = {entry.name for entry in bpy.context.preferences.filepaths.asset_libraries
             if not entry.use_remote_url and Path(entry.path) == folder}
    for window in bpy.context.window_manager.windows:
        with bpy.context.temp_override(window=window):
            for area in _browser_areas(bpy.context):
                if area.spaces.active.params.asset_library_reference not in names | {'ALL'}:
                    continue
                region = next(item for item in area.regions if item.type == 'WINDOW')
                with bpy.context.temp_override(area=area, region=region):
                    bpy.ops.asset.library_refresh()
                area.tag_redraw()


class TEXTURE_STUDIO_OT_delete_preset(bpy.types.Operator):
    bl_idname = "texture_studio.delete_preset"
    bl_label = "Delete Preset"
    bl_description = "Permanently remove a saved preset from the local Maggioni Texture Studio library"

    key: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    preset: bpy.props.EnumProperty(
        name="Preset",
        description="Select a saved preset from the local Maggioni Texture Studio library.", items=_library_choices, options={'SKIP_SAVE'},
    )

    def draw(self, _context):
        self.layout.prop(self, "preset")
        self.layout.label(text="This permanently deletes the preset file.", icon='ERROR')

    def invoke(self, context, event):
        if self.key:
            entry = _find(self.key)
            if entry is None or _factory_path(entry[1]):
                return {'CANCELLED'}
            return context.window_manager.invoke_confirm(
                self, event, message=f'Permanently delete "{entry[0]}" from the preset library?')
        if not _library_choices(self, context):
            self.report({'WARNING'}, "No saved presets.")
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, _context):
        entry = _find(self.key or self.preset)
        if entry is None:
            self.report({'WARNING'}, "The selected preset is no longer available.")
            return {'CANCELLED'}
        _, path, _ = entry
        if _factory_path(path):
            self.report({'WARNING'}, "Starter presets are built in. Duplicate one to make a personal copy.")
            return {'CANCELLED'}
        if _is_linked(path):
            self.report({'WARNING'}, "This preset is linked into the current file.")
            return {'CANCELLED'}
        try:
            path.unlink()
        except OSError as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        _schedule_refresh()
        return {'FINISHED'}


def draw_preset_context_menu(self, context):
    key = selected_preset(context)
    entry = _find(key) if key is not None else None
    if entry is not None:
        self.layout.separator()
        row = self.layout.row()
        row.operator_context = 'INVOKE_DEFAULT'
        row.operator("texture_studio.preset_manage", text="Duplicate Preset", icon='DUPLICATE').key = key
        row.operator("texture_studio.preset_transfer", text="Export Preset", icon='EXPORT').key = key
        if not _factory_path(entry[1]):
            category = row.operator("texture_studio.preset_manage", text="Set Preset Category", icon='BOOKMARKS')
            category.key = key
            category.action = 'CATEGORY'
            row.operator("texture_studio.delete_preset", icon='TRASH').key = key


class TEXTURE_STUDIO_OT_show_presets(bpy.types.Operator):
    bl_idname = "texture_studio.show_presets"
    bl_label = "Show Local Presets"
    bl_description = "Show the local Maggioni Texture Studio library in this workspace's Asset Browser"

    @classmethod
    def poll(cls, context):
        return workspace.is_texture_studio(context.workspace) and bool(_browser_areas(context))

    def execute(self, context):
        try:
            _open_library(context)
        except (ValueError, RuntimeError, OSError, TypeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_save_preset(bpy.types.Operator):
    bl_idname = "texture_studio.save_preset"
    bl_label = "Save Material Preset"
    bl_description = "Save the selected Fill Layer with a sphere preview in the local library"

    kind: bpy.props.EnumProperty(name="Type", items=KINDS, options={'HIDDEN', 'SKIP_SAVE'})
    title: bpy.props.StringProperty(name="Name", description="Enter the name displayed for this item.", maxlen=120)
    category: bpy.props.StringProperty(
        name="Category",
        description="Enter the local library category used to organize this preset.", maxlen=48, options={'SKIP_SAVE'},
    )

    @classmethod
    def description(cls, _context, properties):
        return next(description for key, _, description in KINDS if key == properties.kind)

    @classmethod
    def poll(cls, context):
        return materials.can_edit(context.object) and materials.is_managed(context.object.active_material)

    def invoke(self, context, event):
        try:
            material = context.object.active_material
            _, layer = _active_fill(material) if self.kind == 'MATERIAL' else _active_layer(material)
            self.title = _source_mask(layer).label if self.kind == 'MASK' else layer.label
        except ValueError as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(
            self, title=f"Save {self.kind.title()} Preset")

    def execute(self, context):
        title = self.title.strip()
        before = _datablocks()
        try:
            category = self.category.strip()
            _validate_title(title)
            _validate_category(category)
            self._asset = _snapshot(context.object.active_material, title, self.kind, category)
        except (ValueError, RuntimeError) as error:
            _discard_unused(_datablocks() - before)
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        self._created = _datablocks() - before
        if bpy.app.background:
            return self._finish(context, title)
        try:
            self._asset.asset_generate_preview()
            self._timer = context.window_manager.event_timer_add(.2, window=context.window)
            context.window_manager.modal_handler_add(self)
        except RuntimeError as error:
            _discard_unused(self._created)
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type != 'TIMER':
            return {'PASS_THROUGH'}
        if bpy.app.is_job_running('RENDER_PREVIEW'):
            return {'RUNNING_MODAL'}
        context.window_manager.event_timer_remove(self._timer)
        return self._finish(context, self.title.strip())

    def _finish(self, context, title):
        try:
            if not bpy.app.background and (self._asset.preview is None
                                           or not all(self._asset.preview.image_size)):
                raise ValueError("Blender could not generate the material preview. Try saving again.")
            _write(self._asset, title)
        except (ValueError, RuntimeError, OSError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        finally:
            _discard_unused(self._created)
        if workspace.is_texture_studio(context.workspace) and _browser_areas(context):
            try:
                _open_library(context)
            except (ValueError, RuntimeError, OSError, TypeError) as error:
                self.report({'WARNING'}, f"Preset saved. Asset Browser: {error}")
                return {'FINISHED'}
        _schedule_refresh()
        self.report({'INFO'}, f"Saved {self.kind.lower()} preset: {title}")
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_apply_preset(bpy.types.Operator):
    bl_idname = "texture_studio.apply_preset"
    bl_label = "Apply Preset"
    bl_description = "Apply the selected material, layer, or mask preset."
    bl_options = {'REGISTER', 'UNDO'}
    bl_property = "preset"

    kind: bpy.props.EnumProperty(name="Type", items=KINDS, options={'HIDDEN', 'SKIP_SAVE'})
    preset: bpy.props.EnumProperty(
        name="Preset",
        description="Select a saved preset from the local Maggioni Texture Studio library.", items=_choices,
    )

    @classmethod
    def description(cls, _context, properties):
        return {
            'MATERIAL': "Add the material preset as a new editable Fill Layer",
            'LAYER': "Add a copy of the saved layer or collection above the stack",
            'MASK': "Apply a copy of the saved mask to the active layer",
        }[properties.kind]

    @classmethod
    def poll(cls, context):
        return materials.can_edit(context.object) and materials.is_managed(context.object.active_material)

    def invoke(self, context, event):
        if not _choices(self, context):
            self.report({'WARNING'}, f"Save a {self.kind.lower()} preset first.")
            return {'CANCELLED'}
        context.window_manager.invoke_search_popup(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        try:
            if self.kind == 'MATERIAL':
                _apply_to_object(context.object, self.preset)
            else:
                _apply(context.object.active_material, self.preset, self.kind)
        except (ValueError, RuntimeError, OSError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}



def _schedule_refresh():
    if not bpy.app.background and not bpy.app.timers.is_registered(_refresh_preset_browsers):
        bpy.app.timers.register(_refresh_preset_browsers, first_interval=.1)


def _is_linked(path):
    target = path.resolve()
    matching = {item for item in bpy.data.libraries
                if Path(bpy.path.abspath(item.filepath)).resolve() == target}
    return bool(matching) and any(block.library in matching for block in _datablocks())


class TEXTURE_STUDIO_OT_preset_manage(bpy.types.Operator):
    bl_idname = "texture_studio.preset_manage"
    bl_label = "Manage Preset"
    bl_description = "Duplicate a preset or change its local library category."

    ACTION_ITEMS = (
        ('DUPLICATE', "Duplicate", "Save an independent copy of the selected preset."),
        ('CATEGORY', "Set Category", "Change the category used to organize this local preset."),
    )

    action: bpy.props.EnumProperty(items=ACTION_ITEMS, options={'HIDDEN', 'SKIP_SAVE'})
    key: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    preset: bpy.props.EnumProperty(
        name="Preset",
        description="Select a saved preset from the local Maggioni Texture Studio library.", items=_library_choices, options={'SKIP_SAVE'},
    )
    title: bpy.props.StringProperty(
        name="New Name",
        description="Enter the display name for the duplicated preset.", maxlen=120, options={'SKIP_SAVE'},
    )
    category: bpy.props.StringProperty(
        name="Category",
        description="Enter the local library category used to organize this preset.", maxlen=48, options={'SKIP_SAVE'},
    )

    @classmethod
    def description(cls, context, properties):
        return next(help_text for key, _, help_text in cls.ACTION_ITEMS if key == properties.action)

    def invoke(self, context, _event):
        if not _library_choices(self, context):
            self.report({'WARNING'}, "No saved presets.")
            return {'CANCELLED'}
        title = "Duplicate Preset" if self.action == 'DUPLICATE' else "Set Preset Category"
        return context.window_manager.invoke_props_dialog(self, title=title)

    def draw(self, _context):
        if not self.key:
            self.layout.prop(self, "preset")
        if self.action == 'DUPLICATE':
            self.layout.prop(self, "title")
        else:
            self.layout.prop(self, "category")
            self.layout.label(text="Leave blank to clear the category.")

    def execute(self, _context):
        entry = _find(self.key or self.preset)
        if entry is None:
            self.report({'WARNING'}, "The selected preset is no longer available.")
            return {'CANCELLED'}
        name, path, _ = entry
        try:
            if self.action == 'CATEGORY':
                if _factory_path(path):
                    raise ValueError("Duplicate a starter preset to change its category.")
                if _is_linked(path):
                    raise ValueError("This preset is linked into the current file.")
            with _load(path) as (asset, layer, kind, _):
                if self.action == 'DUPLICATE':
                    title = self.title.strip() or f"{name} Copy"
                    _validate_title(title)
                    asset.name = title
                    asset[TITLE_KEY] = title
                    if tag := asset.asset_data.tags.get(FACTORY_TAG):
                        asset.asset_data.tags.remove(tag)
                    if kind != 'MASK':
                        layer.label = title
                    _write(asset, title)
                else:
                    category = self.category.strip()
                    _validate_category(category)
                    _set_category(asset, category)
                    _write(asset, name, target=path)
        except (ValueError, RuntimeError, OSError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        _schedule_refresh()
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_preset_transfer(bpy.types.Operator):
    bl_idname = "texture_studio.preset_transfer"
    bl_label = "Transfer Preset"
    bl_description = "Import or export a local Maggioni Texture Studio preset."

    ACTION_ITEMS = (
        ('EXPORT', "Export", "Save a standalone copy of the preset as a Blender file."),
        ('IMPORT', "Import", "Add a standalone preset from a local Blender file."),
    )

    action: bpy.props.EnumProperty(items=ACTION_ITEMS, options={'HIDDEN', 'SKIP_SAVE'})
    key: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    preset: bpy.props.EnumProperty(
        name="Preset",
        description="Select a saved preset from the local Maggioni Texture Studio library.", items=_library_choices, options={'SKIP_SAVE'},
    )
    filepath: bpy.props.StringProperty(subtype='FILE_PATH', options={'SKIP_SAVE'})
    filter_glob: bpy.props.StringProperty(default="*.blend", options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        return next(help_text for key, _, help_text in cls.ACTION_ITEMS if key == properties.action)

    def invoke(self, context, _event):
        if self.action == 'EXPORT':
            if not _library_choices(self, context):
                self.report({'WARNING'}, "No saved presets.")
                return {'CANCELLED'}
            entry = _find(self.key)
            if entry is not None:
                self.filepath = f"{entry[0]}.blend"
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def draw(self, _context):
        if self.action == 'EXPORT' and not self.key:
            self.layout.prop(self, "preset")

    def execute(self, _context):
        if not self.filepath:
            return {'CANCELLED'}
        path = Path(bpy.path.abspath(self.filepath))
        try:
            if self.action == 'IMPORT':
                if path.suffix.lower() != ".blend" or not path.is_file():
                    raise ValueError("Choose a Maggioni Texture Studio preset .blend file.")
                with _load(path) as (asset, _, _, title):
                    _validate_title(title)
                    _validate_category(asset.get(CATEGORY_KEY, ""))
                    asset.name = title
                    asset[TITLE_KEY] = title
                    if tag := asset.asset_data.tags.get(FACTORY_TAG):
                        asset.asset_data.tags.remove(tag)
                    _write(asset, title)
                _schedule_refresh()
            else:
                entry = _find(self.key or self.preset)
                if entry is None:
                    raise ValueError("The selected preset is no longer available.")
                if path.suffix.lower() != ".blend":
                    path = path.with_suffix(".blend")
                if path.resolve().is_relative_to(directory().resolve()):
                    raise ValueError("Export to a folder outside the local preset library.")
                with entry[1].open("rb") as source, path.open("xb") as destination:
                    try:
                        copyfileobj(source, destination)
                        destination.flush()
                    except OSError:
                        destination.close()
                        path.unlink()
                        raise
        except (ValueError, RuntimeError, OSError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


OPERATORS = (
    TEXTURE_STUDIO_OT_show_presets,
    TEXTURE_STUDIO_OT_save_preset,
    TEXTURE_STUDIO_OT_apply_preset,
    TEXTURE_STUDIO_OT_delete_preset,
    TEXTURE_STUDIO_OT_preset_manage,
    TEXTURE_STUDIO_OT_preset_transfer,
)
