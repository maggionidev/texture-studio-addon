# SPDX-License-Identifier: GPL-3.0-or-later

"""Build and validate the Maggioni Texture Studio Blender extension."""

import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import tomllib


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default="blender", help="Blender executable")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    source = root / "addon" / "texture_studio"
    manifest = tomllib.loads((source / "blender_manifest.toml").read_text(encoding="utf-8"))
    output = root / "dist" / f"{manifest['id']}-{manifest['version']}.zip"
    scratch = output.parent / "artifacts"
    scratch.mkdir(parents=True, exist_ok=True)

    command = [args.blender, "--factory-startup", "--command", "extension"]
    subprocess.run([*command, "validate", str(source)], check=True)
    with TemporaryDirectory(prefix="texture-studio-build-", dir=scratch) as staging:
        staged_package = Path(staging) / output.name
        subprocess.run(
            [*command, "build", "--source-dir", str(source), "--output-filepath", str(staged_package)],
            check=True,
        )
        subprocess.run([*command, "validate", str(staged_package)], check=True)
        staged_package.replace(output)
    print(output)


if __name__ == "__main__":
    main()
