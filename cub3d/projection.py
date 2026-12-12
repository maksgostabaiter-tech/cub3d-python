from typing import NamedTuple

from cub3d.scene import Facing


class WallStrip(NamedTuple):
    height: int
    top: int
    first: int
    stop: int


def wall_strip(distance: float, screen_height: int) -> WallStrip:
    height = max(1, int(screen_height / max(distance, 1e-6)))
    top = (screen_height - height) // 2
    return WallStrip(height, top, max(0, top), min(screen_height, top + height))


def texture_x(wall_x: float, width: int, facing: Facing) -> int:
    column = min(width - 1, int(wall_x * width))
    return width - 1 - column if facing in ("SO", "WE") else column
