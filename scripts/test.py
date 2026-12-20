# SPDX-License-Identifier: GPL-3.0-or-later

"""Run Maggioni Texture Studio tests in Blender with temporary user profiles."""

import argparse
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import tomllib


def run_blender(blender, script, arguments, scratch, *, background, gpu_backend=None):
    scratch.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="texture-studio-test-", dir=scratch) as profile:
        resources = Path(profile)
        temporary = resources / "tmp"
        temporary.mkdir()
        env = {
            **os.environ,
            "BLENDER_USER_RESOURCES": profile,
            "BLENDER_USER_CONFIG": str(resources / "config"),
            "BLENDER_USER_EXTENSIONS": str(resources / "extensions"),
            "TMP": str(temporary),
            "TEMP": str(temporary),
            "TMPDIR": str(temporary),
        }
        command = [blender, "--offline-mode"]
        if gpu_backend:
            command.extend(["--gpu-backend", gpu_backend])
        if background:
            command.extend(["--background", "--factory-startup"])
        else:
            subprocess.run(
                [*command, "--background", "--factory-startup", "--python-exit-code", "1",
                 "--python-expr", "import bpy; bpy.context.preferences.view.show_splash = False; "
                 "assert bpy.ops.wm.save_userpref() == {'FINISHED'}"],
                env=env,
                check=True,
                timeout=30,
            )
            command.extend(["--window-maximized", "--enable-event-simulate"])
        subprocess.run(
            [*command, "--python-exit-code", "1", "--python", str(script), "--", *arguments],
            env=env,
            check=True,
            timeout=120,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default="blender", help="Blender executable")
    parser.add_argument("--zip", type=Path, help="Built extension ZIP")
    parser.add_argument("--screenshots", type=Path, help="Also run the graphical test and save screenshots")
    parser.add_argument("--gpu-backend", choices=("opengl", "vulkan"), help="Backend for the graphical test")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    source = root / "addon" / "texture_studio"
    manifest = tomllib.loads((source / "blender_manifest.toml").read_text(encoding="utf-8"))
    dist = root / "dist"
    scratch = dist / "artifacts"
    package = args.zip or dist / f"{manifest['id']}-{manifest['version']}.zip"
    if not package.is_file():
        parser.error(f"Extension ZIP not found: {package}. Run scripts/build.py first.")

    run_blender(
        args.blender, root / "tests" / "unit" / "test_lifecycle.py",
        [str(source.parent)], scratch, background=True,
    )
    integration = root / "tests" / "integration" / "verify_extension.py"
    run_blender(args.blender, integration, [str(package.resolve())], scratch, background=True)
    run_blender(
        args.blender, integration.with_name("verify_materials.py"),
        [str(package.resolve())], scratch, background=True,
    )
    run_blender(
        args.blender, integration.with_name("verify_layers.py"),
        [str(package.resolve())], scratch, background=True,
    )
    run_blender(
        args.blender, integration.with_name("verify_layer_groups.py"),
        [str(package.resolve())], scratch, background=True,
    )
    run_blender(
        args.blender, integration.with_name("verify_layer_merge.py"),
        [str(package.resolve())], scratch, background=True,
    )
    run_blender(
        args.blender, integration.with_name("verify_masks.py"),
        [str(package.resolve())], scratch, background=True,
    )
    run_blender(
        args.blender, integration.with_name("verify_blends.py"),
        [str(package.resolve())], scratch, background=True,
    )
    run_blender(
        args.blender, integration.with_name("verify_preview_performance.py"),
        [str(package.resolve())], scratch, background=True,
    )
    run_blender(
        args.blender, integration.with_name("verify_procedurals.py"),
        [str(package.resolve())], scratch, background=True,
    )
    path_tests = integration.with_name("verify_paths.py")
    run_blender(args.blender, path_tests, [str(package.resolve())], scratch, background=True)
    stack_cache_tests = integration.with_name("verify_stack_cache.py")
    run_blender(args.blender, stack_cache_tests, [str(package.resolve())], scratch, background=True)
    channel_tests = integration.with_name("verify_paint_channels.py")
    run_blender(args.blender, channel_tests, [str(package.resolve())], scratch, background=True)
    bucket_tests = integration.with_name("verify_bucket.py")
    run_blender(args.blender, bucket_tests, [str(package.resolve())], scratch, background=True)
    flood_tests = integration.with_name("verify_flood_fill.py")
    run_blender(args.blender, flood_tests, [str(package.resolve())], scratch, background=True)
    decal_tests = integration.with_name("verify_decals.py")
    run_blender(args.blender, decal_tests, [str(package.resolve())], scratch, background=True)
    text_tests = integration.with_name("verify_text.py")
    run_blender(args.blender, text_tests, [str(package.resolve())], scratch, background=True)
    filter_tests = integration.with_name("verify_filters.py")
    run_blender(args.blender, filter_tests, [str(package.resolve())], scratch, background=True)
    effect_tests = integration.with_name("verify_effect_masks.py")
    run_blender(args.blender, effect_tests, [str(package.resolve())], scratch, background=True)
    library_tests = integration.with_name("verify_library.py")
    run_blender(args.blender, library_tests, [str(package.resolve())], scratch, background=True)
    factory_tests = integration.with_name("verify_factory_presets.py")
    run_blender(args.blender, factory_tests, [str(package.resolve())], scratch, background=True)
    pbr_tests = integration.with_name("verify_pbr_import.py")
    run_blender(args.blender, pbr_tests, [str(package.resolve())], scratch, background=True)
    pbr_controls = integration.with_name("verify_pbr_controls.py")
    run_blender(args.blender, pbr_controls, [str(package.resolve())], scratch, background=True)
    run_blender(args.blender, integration.with_name("verify_pbr_bake.py"),
                [str(package.resolve())], scratch, background=True)
    bake_arguments = [str(package.resolve())]
    if args.screenshots:
        bake_arguments.append(str(args.screenshots.resolve() / "bake-fidelity"))
    run_blender(args.blender, integration.with_name("verify_triplanar.py"),
                bake_arguments, scratch, background=True)
    if args.screenshots:
        screenshots = args.screenshots.resolve()
        screenshots.mkdir(parents=True, exist_ok=True)
        run_blender(
            args.blender, pbr_controls, [str(package.resolve()), str(screenshots / "pbr-controls")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, pbr_tests, [str(package.resolve()), str(screenshots / "pbr-import")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, factory_tests, [str(package.resolve()), str(screenshots / "starter-presets")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, integration.with_name("verify_preset_drag.py"),
            [str(package.resolve()), str(screenshots / "preset-drag")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, library_tests, [str(package.resolve()), str(screenshots / "library")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, effect_tests, [str(package.resolve()), str(screenshots / "effect-masks")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, filter_tests, [str(package.resolve()), str(screenshots / "filters")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, text_tests, [str(package.resolve()), str(screenshots / "text")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, decal_tests, [str(package.resolve()), str(screenshots / "decals")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, integration, [str(package.resolve()), str(screenshots)],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, integration.with_name("verify_procedurals.py"),
            [str(package.resolve()), str(screenshots)],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, path_tests, [str(package.resolve()), str(screenshots / "path")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, stack_cache_tests, [str(package.resolve()), str(screenshots / "stack-cache")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        workspace_screens = screenshots / "workspace"
        workspace_screens.mkdir(exist_ok=True)
        run_blender(
            args.blender, integration.with_name("verify_workspace.py"),
            [str(package.resolve()), str(workspace_screens)],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, integration.with_name("verify_workspace_lab.py"),
            [str(package.resolve()), str(screenshots / "workspace-lab")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, integration.with_name("verify_painting.py"),
            [str(package.resolve()), str(screenshots / "painting")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, integration.with_name("verify_paint_masks.py"),
            [str(package.resolve()), str(screenshots / "paint-masks")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, channel_tests,
            [str(package.resolve()), str(screenshots / "paint-channels")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, bucket_tests,
            [str(package.resolve()), str(screenshots / "bucket")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )
        run_blender(
            args.blender, flood_tests,
            [str(package.resolve()), str(screenshots / "flood")],
            scratch, background=False, gpu_backend=args.gpu_backend,
        )


if __name__ == "__main__":
    main()
