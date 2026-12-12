from pathlib import Path

import pytest

from cub3d.errors import SceneFormatError
from cub3d.parser import parse_color, parse_scene

ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT / "maps"


def test_simple_scene() -> None:
    scene = parse_scene(MAPS / "simple.cub")
    assert (scene.width, scene.height) == (10, 8)
    assert scene.spawn == (4, 3)
    assert scene.direction == "N"
    assert scene.grid[3][4] == "0"
    assert scene.floor == (60, 60, 70)
    assert scene.ceiling == (150, 190, 230)
    assert scene.textures == {
        "NO": ROOT / "textures/north.png",
        "SO": ROOT / "textures/south.png",
        "WE": ROOT / "textures/west.png",
        "EA": ROOT / "textures/east.png",
    }


def test_irregular_map_is_padded() -> None:
    scene = parse_scene(MAPS / "irregular.cub")
    assert scene.width == 8
    assert scene.grid[0] == "111111  "
    assert scene.grid[1] == "100001  "


def test_element_order_blank_lines_and_bom(tmp_path: Path) -> None:
    header = f"""C 150, 190, 230

WE {ROOT / "textures/west.png"}
F 60,60,70
EA {ROOT / "textures/east.png"}

SO {ROOT / "textures/south.png"}
NO {ROOT / "textures/north.png"}

11111
1E001
11111

"""
    path = tmp_path / "scene.cub"
    path.write_text(header, encoding="utf-8-sig")
    scene = parse_scene(path)
    assert scene.ceiling == (150, 190, 230)
    assert scene.direction == "E"
    assert scene.grid == ("11111", "10001", "11111")


def test_texture_resolution_prefers_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    scene_dir = tmp_path / "scene"
    scene_dir.mkdir()
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    (scene_dir / "wall.png").touch()
    (cwd / "wall.png").touch()
    scene_file = scene_dir / "map.cub"
    scene_file.write_text(
        "NO wall.png\nSO wall.png\nWE wall.png\nEA wall.png\nF 0,0,0\nC 0,0,0\n111\n1N1\n111\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(cwd)
    assert parse_scene(scene_file).textures["NO"] == cwd / "wall.png"
    (cwd / "wall.png").unlink()
    assert parse_scene(scene_file).textures["NO"] == scene_dir / "wall.png"


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("open_edge", "строка 11, колонка 5"),
        ("open_space", "строка 10, колонка 2"),
        ("no_player", "отсутствует старт игрока"),
        ("two_players", "строка 10, колонка 3: второй игрок"),
        ("bad_color", "строка 6: цвет"),
        ("duplicate_element", "строка 7: элемент F задан повторно"),
        ("missing_element", "строка 8: перед картой не хватает C"),
        ("missing_texture", "строка 1: текстура не найдена"),
        ("bad_symbol", "строка 10, колонка 3: недопустимый символ '2'"),
        ("empty_row", "строка 11: пустая строка внутри карты"),
    ],
)
def test_bad_maps(name: str, reason: str) -> None:
    with pytest.raises(SceneFormatError, match=reason):
        parse_scene(MAPS / "bad" / f"{name}.cub")


@pytest.mark.parametrize(
    ("text", "expected"), [("0,255,1", (0, 255, 1)), (" +001 , 31, 00255 ", (1, 31, 255))]
)
def test_valid_colors(text: str, expected: tuple[int, int, int]) -> None:
    assert parse_color(text) == expected


@pytest.mark.parametrize("text", ["", "31,42", "1,2,3,4", "-1,2,3", "256,2,3", "1,2.1,3", "1,,3"])
def test_invalid_colors(text: str) -> None:
    with pytest.raises(SceneFormatError, match="строка 6: цвет"):
        parse_color(text, 6)


def test_missing_scene_keeps_oserror(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        parse_scene(tmp_path / "missing.cub")


def test_invalid_encoding(tmp_path: Path) -> None:
    path = tmp_path / "map.cub"
    path.write_bytes(b"\xff")
    with pytest.raises(SceneFormatError, match="UTF-8"):
        parse_scene(path)
