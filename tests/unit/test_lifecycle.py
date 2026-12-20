# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise class registration and rollback against Blender's registry."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import bpy

sys.path.insert(0, str(Path(sys.argv[sys.argv.index("--") + 1])))
import texture_studio


class RegistrationTests(unittest.TestCase):
    def tearDown(self):
        texture_studio.unregister()

    def test_duplicate_registration_and_unregistration(self):
        texture_studio.register()
        previews = texture_studio.ui._section_icons
        texture_studio.register()
        self.assertIs(texture_studio.ui._section_icons, previews)
        self.assertEqual(set(previews), set(texture_studio.ui._SECTION_NAMES))
        classes = texture_studio.operators.OPERATORS + texture_studio.ui.CLASSES
        self.assertTrue(all(cls.is_registered for cls in classes))
        texture_studio.unregister()
        texture_studio.unregister()
        self.assertFalse(any(cls.is_registered for cls in classes))
        self.assertIsNone(texture_studio.ui._section_icons)

    def test_failed_registration_rolls_back(self):
        register_class = bpy.utils.register_class

        def fail_after_first(panel):
            if panel is texture_studio.ui.PANELS[1]:
                raise RuntimeError("Simulated registration failure")
            register_class(panel)

        with patch.object(bpy.utils, "register_class", side_effect=fail_after_first):
            with self.assertRaisesRegex(RuntimeError, "Simulated"):
                texture_studio.register()
        classes = texture_studio.operators.OPERATORS + texture_studio.ui.CLASSES
        self.assertFalse(any(cls.is_registered for cls in classes))
        self.assertIsNone(texture_studio.ui._section_icons)
        texture_studio.register()
        self.assertTrue(all(panel.is_registered for panel in texture_studio.ui.PANELS))

    def test_reload_preserves_activation(self):
        texture_studio.reload_ui()
        self.assertFalse(any(panel.is_registered for panel in texture_studio.ui.PANELS))
        texture_studio.register()
        previous_panels = texture_studio.ui.PANELS
        texture_studio.reload_ui()
        self.assertFalse(any(panel.is_registered for panel in previous_panels))
        self.assertTrue(all(panel.is_registered for panel in texture_studio.ui.PANELS))
        self.assertTrue(all(
            old is not new for old, new in zip(previous_panels, texture_studio.ui.PANELS, strict=True)
        ))


if __name__ == "__main__":
    result = unittest.main(argv=[__file__], exit=False)
    if not result.result.wasSuccessful():
        raise RuntimeError("Foundation unit tests failed")
