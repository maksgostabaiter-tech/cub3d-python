from dataclasses import dataclass
from math import ceil, cos, floor, hypot, radians, sin, tan

from cub3d.scene import Direction, Point, Scene

FOV_DEGREES = 66.0
CAMERA_SCALE = tan(radians(FOV_DEGREES / 2))
PLAYER_RADIUS = 0.2
START_VECTORS: dict[Direction, Point] = {
    "N": (0.0, -1.0),
    "S": (0.0, 1.0),
    "W": (-1.0, 0.0),
    "E": (1.0, 0.0),
}


@dataclass(slots=True)
class Player:
    x: float
    y: float
    direction: Point
    plane: Point

    @classmethod
    def from_scene(cls, scene: Scene) -> "Player":
        dir_x, dir_y = START_VECTORS[scene.direction]
        x, y = scene.spawn
        return cls(x + 0.5, y + 0.5, (dir_x, dir_y), (-dir_y * CAMERA_SCALE, dir_x * CAMERA_SCALE))

    def rotate(self, angle: float) -> None:
        cosine, sine = cos(angle), sin(angle)
        dx, dy = self.direction
        px, py = self.plane
        self.direction = dx * cosine - dy * sine, dx * sine + dy * cosine
        self.plane = px * cosine - py * sine, px * sine + py * cosine

    def move(self, scene: Scene, forward: float, strafe: float, dt: float, speed: float) -> None:
        dir_x, dir_y = self.direction
        if (magnitude := hypot(forward, strafe)) == 0 or dt <= 0:
            return
        distance = speed * dt / max(1.0, magnitude)
        dx = (dir_x * forward - dir_y * strafe) * distance
        dy = (dir_y * forward + dir_x * strafe) * distance
        # Подшаги не дают перескочить стену при длинном кадре.
        steps = max(1, ceil(max(abs(dx), abs(dy)) / PLAYER_RADIUS))
        dx /= steps
        dy /= steps
        for _ in range(steps):
            if dx and _can_occupy(scene, self.x + dx, self.y):
                self.x += dx
            if dy and _can_occupy(scene, self.x, self.y + dy):
                self.y += dy


def _can_occupy(scene: Scene, x: float, y: float) -> bool:
    return all(
        scene.is_walkable(floor(edge_x), floor(edge_y))
        for edge_x in (x - PLAYER_RADIUS, x + PLAYER_RADIUS)
        for edge_y in (y - PLAYER_RADIUS, y + PLAYER_RADIUS)
    )
