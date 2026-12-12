import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BAD_MAPS = sorted((ROOT / "maps/bad").glob("*.cub"))


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "main.py", *args],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8", "SDL_VIDEODRIVER": "dummy"},
        check=False,
        timeout=10,
    )


@pytest.mark.parametrize("args", [(), ("maps/simple.cub", "maps/maze.cub")])
def test_wrong_number_of_arguments(args: tuple[str, ...]) -> None:
    result = run_cli(*args)
    assert result.returncode == 2
    assert "usage:" in result.stderr


@pytest.mark.parametrize("bad_map", BAD_MAPS, ids=lambda path: path.stem)
def test_invalid_maps_exit_with_error(bad_map: Path) -> None:
    result = run_cli(str(bad_map))
    assert result.returncode == 1
    assert result.stderr.splitlines()[0] == "Error"
    assert len(result.stderr.splitlines()) == 2
    assert result.stdout == ""


def test_missing_map_exit_with_error(tmp_path: Path) -> None:
    result = run_cli(str(tmp_path / "absent.cub"))
    assert result.returncode == 1
    assert result.stderr.splitlines()[0] == "Error"
    assert "absent.cub" in result.stderr.splitlines()[1]
