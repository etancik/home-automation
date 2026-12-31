"""Run the house checks locally and in GitHub Actions."""

import shutil
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE_IMAGE = "ghcr.io/home-assistant/home-assistant:2026.10.1"
CONFIG_DIRS = {"custom_templates", "dashboards", "packages", "themes"}


def prepare_config(config):
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT, encoding="utf-8"
    )
    for name in filter(None, tracked.split("\0")):
        path = Path(name)
        if path.name.lower() == "secrets.yaml":
            continue
        if path.parts[0] not in CONFIG_DIRS and not (
            len(path.parts) == 1 and path.suffix == ".yaml"
        ):
            continue
        source = ROOT / path
        if not source.is_file():
            continue
        target = config / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

    (config / "themes").mkdir(exist_ok=True)
    (config / "secrets.yaml").write_text(
        "house_latitude: 50\nhouse_longitude: 14\nhouse_elevation: 200\n", encoding="utf-8"
    )


def main():
    with tempfile.TemporaryDirectory(prefix="house-validation-") as directory:
        temp = Path(directory)
        config = temp / "config"
        config.mkdir()
        prepare_config(config)

        print("Testing shutter behavior", flush=True)
        environment = temp / "venv"
        venv.EnvBuilder(with_pip=True).create(environment)
        python = environment / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        subprocess.run(
            [python, "-m", "pip", "install", "PyYAML==6.0.5", "Jinja2==3.1.6"],
            cwd=config,
            check=True,
        )
        subprocess.run([python, ROOT / "tests/check_shading.py"], cwd=config, check=True)

        print(f"Checking house configuration with {CORE_IMAGE}", flush=True)
        subprocess.run(
            [
                "docker", "run", "--rm", "--entrypoint", "python",
                "--mount", f"type=bind,source={config},target=/config",
                CORE_IMAGE, "-m", "homeassistant", "--script", "check_config",
                "--config", "/config",
            ],
            cwd=ROOT,
            check=True,
        )


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
