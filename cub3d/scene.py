from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Color = tuple[int, int, int]
Point = tuple[float, float]
Cell = tuple[int, int]
Facing = Literal["NO", "SO", "WE", "EA"]
Direction = Literal["N", "S", "W", "E"]


@dataclass(frozen=True, slots=True)
class Scene:
    grid: tuple[str, ...]
    textures: dict[Facing, Path]
    floor: Color
    ceiling: Color
    spawn: Cell
    direction: Direction

    @property
    def width(self) -> int:
        return len(self.grid[0])

    @property
    def height(self) -> int:
        return len(self.grid)

    def is_walkable(self, x: int, y: int) -> bool:
        return 0 <= y < self.height and 0 <= x < self.width and self.grid[y][x] == "0"
