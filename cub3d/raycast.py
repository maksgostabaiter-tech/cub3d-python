from math import floor, inf, isfinite
from typing import Literal, NamedTuple

from cub3d.errors import RaycastError
from cub3d.model import Player
from cub3d.scene import Cell, Facing, Point, Scene

Side = Literal[0, 1]


class RayHit(NamedTuple):
    distance: float
    side: Side
    facing: Facing
    wall_x: float
    cell: Cell


def camera_x(column: int, width: int) -> float:
    return 2.0 * column / width - 1.0


def ray_direction(player: Player, cam_x: float) -> Point:
    dx, dy = player.direction
    px, py = player.plane
    return dx + px * cam_x, dy + py * cam_x


def wall_facing(side: Side, ray_x: float, ray_y: float) -> Facing:
    if side == 0:
        return "EA" if ray_x > 0 else "WE"
    return "SO" if ray_y > 0 else "NO"


def _axis(position: float, cell: int, ray: float) -> tuple[int, float, float]:
    if ray == 0.0:
        return 0, inf, inf
    delta = abs(1.0 / ray)
    if ray < 0:
        return -1, (position - cell) * delta, delta
    return 1, (cell + 1 - position) * delta, delta


def cast_ray(scene: Scene, position: Point, ray: Point) -> RayHit:
    pos_x, pos_y = position
    ray_x, ray_y = ray
    if ray == (0.0, 0.0) or not all(map(isfinite, (*position, *ray))):
        raise RaycastError("недопустимые координаты или направление луча")
    x, y = floor(pos_x), floor(pos_y)
    grid, width, height = scene.grid, scene.width, scene.height
    if not (0 <= x < width and 0 <= y < height and grid[y][x] == "0"):
        raise RaycastError("луч должен начинаться в проходимой клетке")

    step_x, side_x, delta_x = _axis(pos_x, x, ray_x)
    step_y, side_y, delta_y = _axis(pos_y, y, ray_y)
    for _ in range(2 * (width + height)):
        side: Side
        if side_x < side_y:
            distance, side = side_x, 0
            side_x += delta_x
            x += step_x
        else:
            distance, side = side_y, 1
            side_y += delta_y
            y += step_y

        if not (0 <= x < width and 0 <= y < height):
            break
        tile = grid[y][x]
        if tile == "1":
            hit = pos_y + distance * ray_y if side == 0 else pos_x + distance * ray_x
            return RayHit(distance, side, wall_facing(side, ray_x, ray_y), hit - floor(hit), (x, y))
        if tile != "0":
            break
    raise RaycastError("луч вышел из карты, не встретив стену")
