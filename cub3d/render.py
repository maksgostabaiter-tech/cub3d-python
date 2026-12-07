import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from cub3d.errors import CubError
from cub3d.model import Player
from cub3d.projection import texture_x, wall_strip
from cub3d.raycast import camera_x, cast_ray, ray_direction
from cub3d.scene import Facing, Scene

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

DEFAULT_SIZE = (960, 600)
MOVE_SPEED = 3.0
ROTATION_SPEED = 2.0
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@dataclass(frozen=True, slots=True)
class Texture:
    columns: tuple[tuple[bytes, ...], ...]
    height: int


def _load_texture(path: Path) -> Texture:
    try:
        with path.open("rb") as source:
            if source.read(len(PNG_SIGNATURE)) != PNG_SIGNATURE:
                raise CubError(f"текстура {path}: ожидается изображение PNG")
            source.seek(0)
            image = pygame.image.load(source, "texture.png")
    except (OSError, pygame.error) as exc:
        raise CubError(f"не удалось загрузить текстуру {path}: {exc}") from exc

    width, height = image.get_size()
    if width == 0 or height != width:
        raise CubError(f"текстура {path} должна быть квадратной")
    columns = tuple(tuple(bytes(image.get_at((x, y))) for y in range(height)) for x in range(width))
    return Texture(columns, height)


@lru_cache(maxsize=512)
def _visible_runs(
    height: int, offset: int, visible: int, tex_height: int
) -> tuple[tuple[int, int], ...]:
    """Группы экранных строк, соответствующие одному пикселю текстуры."""
    end = offset + visible
    if height < tex_height:
        return tuple((y * tex_height // height, 1) for y in range(offset, end))
    first = offset * tex_height // height
    last = (end - 1) * tex_height // height
    runs = []
    for source_y in range(first, last + 1):
        start = (source_y * height + tex_height - 1) // tex_height
        stop = ((source_y + 1) * height + tex_height - 1) // tex_height
        runs.append((source_y, min(end, stop) - max(offset, start)))
    return tuple(runs)


class Renderer:
    def __init__(self, scene: Scene) -> None:
        self.scene = scene
        self.textures: dict[Facing, Texture] = {
            facing: _load_texture(path) for facing, path in scene.textures.items()
        }

    def draw(self, target: pygame.Surface, player: Player, column_width: int = 1) -> None:
        width, height = target.get_size()
        horizon = height // 2
        target.fill(self.scene.ceiling, (0, 0, width, horizon))
        target.fill(self.scene.floor, (0, horizon, width, height - horizon))
        position = (player.x, player.y)

        for x in range(0, width, column_width):
            ray = ray_direction(player, camera_x(x, width))
            hit = cast_ray(self.scene, position, ray)
            texture = self.textures[hit.facing]
            source_x = texture_x(hit.wall_x, len(texture.columns), hit.facing)
            strip = wall_strip(hit.distance, height)
            drawn_width = min(column_width, width - x)
            visible_height = strip.stop - strip.first

            runs = _visible_runs(
                strip.height, strip.first - strip.top, visible_height, texture.height
            )
            colors = texture.columns[source_x]
            pixels = b"".join(colors[source_y] * (rows * drawn_width) for source_y, rows in runs)
            wall = pygame.image.frombuffer(pixels, (drawn_width, visible_height), "RGBX")
            target.blit(wall, (x, strip.first))


def frame_surface(size: tuple[int, int] = DEFAULT_SIZE) -> pygame.Surface:
    return pygame.Surface(size, depth=32)


def save_frame(frame: pygame.Surface, output: Path) -> None:
    try:
        pygame.image.save(frame, output)
    except pygame.error as exc:
        raise CubError(f"не удалось сохранить кадр: {exc}") from exc


def run_window(scene: Scene, size: tuple[int, int], column_width: int) -> None:
    try:
        pygame.display.init()
        target = pygame.display.set_mode(size)
        pygame.display.set_caption("cub3D")
        renderer = Renderer(scene)
        player = Player.from_scene(scene)
        clock = pygame.time.Clock()
        caption_elapsed = 0.0

        while True:
            dt = clock.tick(144) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                ):
                    return

            keys = pygame.key.get_pressed()
            turn = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
            if turn:
                player.rotate(turn * ROTATION_SPEED * dt)
            player.move(
                scene,
                keys[pygame.K_w] - keys[pygame.K_s],
                keys[pygame.K_d] - keys[pygame.K_a],
                dt,
                MOVE_SPEED,
            )
            renderer.draw(target, player, column_width)
            pygame.display.flip()
            caption_elapsed += dt
            if caption_elapsed >= 0.5:
                pygame.display.set_caption(f"cub3D | {clock.get_fps():.0f} FPS")
                caption_elapsed = 0.0
    except pygame.error as exc:
        raise CubError(f"ошибка графической библиотеки: {exc}") from exc
    finally:
        pygame.display.quit()
