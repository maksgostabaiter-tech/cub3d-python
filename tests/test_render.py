from dataclasses import replace
from pathlib import Path

import pytest

from cub3d.errors import CubError
from cub3d.model import Player
from cub3d.parser import parse_scene
from cub3d.projection import wall_strip
from cub3d.render import Renderer, frame_surface

SIMPLE = Path(__file__).resolve().parents[1] / "maps/simple.cub"


def test_headless_frame_has_expected_wall_height_and_background() -> None:
    scene = parse_scene(SIMPLE)
    scene = replace(scene, grid=("1111111", *("1000001",) * 5, "1111111"), spawn=(3, 3))
    player = Player.from_scene(scene)
    renderer = Renderer(scene)
    frame = frame_surface((80, 60))
    renderer.draw(frame, player)
    assert tuple(frame.get_at((40, 17)))[:3] == scene.ceiling
    assert tuple(frame.get_at((40, 42)))[:3] == scene.floor
    assert bytes(frame.get_at((40, 18))) == renderer.textures["NO"].columns[32][0]
    assert bytes(frame.get_at((40, 30))) == renderer.textures["NO"].columns[32][32]
    assert tuple(frame.get_at((40, 41)))[:3] != scene.floor


def test_close_wall_uses_the_middle_of_the_texture() -> None:
    scene = parse_scene(SIMPLE)
    player = Player.from_scene(scene)
    player.y = 1.2
    renderer = Renderer(scene)
    frame = frame_surface((80, 60))
    renderer.draw(frame, player)
    texture = renderer.textures["NO"]
    strip = wall_strip(player.y - 1, 60)
    for y in (0, 30, 59):
        source_y = (y - strip.top) * texture.height // strip.height
        assert bytes(frame.get_at((40, y))) == texture.columns[32][source_y]


def test_corrupt_png_has_a_readable_error(tmp_path: Path) -> None:
    scene = parse_scene(SIMPLE)
    texture = tmp_path / "broken.png"
    texture.write_bytes(b"not a PNG")
    with pytest.raises(CubError, match=r"broken\.png.*PNG"):
        Renderer(replace(scene, textures={**scene.textures, "NO": texture}))
