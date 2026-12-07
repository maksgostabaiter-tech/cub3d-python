from dataclasses import replace
from math import hypot, pi

import pytest

from cub3d.errors import RaycastError
from cub3d.model import CAMERA_SCALE, PLAYER_RADIUS, Player
from cub3d.projection import texture_x, wall_strip
from cub3d.raycast import camera_x, cast_ray, ray_direction
from cub3d.scene import Direction, Facing, Point, Scene


@pytest.fixture
def room() -> Scene:
    return Scene(
        ("11111", "10001", "10001", "10001", "11111"), {}, (0, 0, 0), (0, 0, 0), (2, 2), "N"
    )


@pytest.mark.parametrize(
    ("start", "direction"), [("N", (0, -1)), ("S", (0, 1)), ("W", (-1, 0)), ("E", (1, 0))]
)
def test_start_vectors(room: Scene, start: Direction, direction: Point) -> None:
    player = Player.from_scene(replace(room, direction=start))
    assert (player.x, player.y) == (2.5, 2.5)
    assert player.direction == direction
    assert hypot(*player.plane) == pytest.approx(CAMERA_SCALE)
    dx, dy = player.direction
    px, py = player.plane
    assert dx * px + dy * py == pytest.approx(0)
    assert dx * py - dy * px == pytest.approx(CAMERA_SCALE)


@pytest.mark.parametrize(("angle", "expected"), [(pi / 2, (1, 0)), (2 * pi, (0, -1))])
def test_rotate_plane_and_direction(room: Scene, angle: float, expected: Point) -> None:
    player = Player.from_scene(room)
    player.rotate(angle)
    assert player.direction == pytest.approx(expected)
    assert player.plane == pytest.approx((-expected[1] * CAMERA_SCALE, expected[0] * CAMERA_SCALE))


def test_strafe_and_forward_follow_camera(room: Scene) -> None:
    player = Player.from_scene(room)
    player.move(room, 1, 0, 0.2, 2)
    assert (player.x, player.y) == pytest.approx((2.5, 2.1))
    player.move(room, 0, 1, 0.2, 2)
    assert (player.x, player.y) == pytest.approx((2.9, 2.1))


def test_movement_distance_is_independent_of_dt(room: Scene) -> None:
    slow = Player.from_scene(room)
    fast = Player.from_scene(room)
    for _ in range(3):
        slow.move(room, 1, 1, 0.1, 2)
    for _ in range(60):
        fast.move(room, 1, 1, 0.005, 2)
    assert (slow.x, slow.y) == pytest.approx((fast.x, fast.y))


def test_wall_stops_movement_and_allows_sliding(room: Scene) -> None:
    player = Player.from_scene(room)
    player.y = 1.21
    player.move(room, 1, 1, 0.2, 3)
    assert player.y >= 1 + PLAYER_RADIUS
    assert player.x > 2.9


def test_long_frame_cannot_cross_wall(room: Scene) -> None:
    scene = replace(
        room, grid=("1111111", "1010001", "1010001", "1010001", "1111111"), spawn=(1, 2)
    )
    player = Player.from_scene(scene)
    player.move(scene, 0, 1, 2, 3)
    assert player.x <= 2 - PLAYER_RADIUS


@pytest.mark.parametrize(
    ("ray", "side", "facing", "cell"),
    [
        ((0, -1), 1, "NO", (2, 0)),
        ((0, 1), 1, "SO", (2, 4)),
        ((-1, 0), 0, "WE", (0, 2)),
        ((1, 0), 0, "EA", (4, 2)),
    ],
)
def test_rays_along_axes(room: Scene, ray: Point, side: int, facing: Facing, cell: Point) -> None:
    result = cast_ray(room, (2.5, 2.5), ray)
    assert result.distance == pytest.approx(1.5)
    assert (result.side, result.facing, result.cell) == (side, facing, cell)
    assert result.wall_x == pytest.approx(0.5)


def test_oblique_ray_projection(room: Scene) -> None:
    result = cast_ray(room, (2.5, 2.5), (0.25, -1))
    assert result.distance == pytest.approx(1.5)
    assert result.facing == "NO"
    assert result.wall_x == pytest.approx(0.875)


def test_straight_wall_has_constant_height_across_screen(room: Scene) -> None:
    player = Player.from_scene(room)
    assert camera_x(0, 960) == -1
    assert camera_x(480, 960) == 0
    heights = []
    for column in (0, 120, 480, 840, 959):
        ray = ray_direction(player, camera_x(column, 960))
        hit = cast_ray(room, (player.x, player.y), ray)
        heights.append(wall_strip(hit.distance, 600).height)
    assert heights == [400] * 5


def test_dda_terminates_on_open_map(room: Scene) -> None:
    scene = replace(room, grid=("11011", *room.grid[1:]))
    with pytest.raises(RaycastError, match="не встретив стену"):
        cast_ray(scene, (2.5, 2.5), (0, -1))


def test_dda_horizontal_ray_at_integer_y(room: Scene) -> None:
    assert cast_ray(room, (2.5, 2.0), (1, 0)).distance == pytest.approx(1.5)


@pytest.mark.parametrize(("facing", "expected"), [("NO", 16), ("SO", 47), ("WE", 47), ("EA", 16)])
def test_texture_column_mirroring(facing: Facing, expected: int) -> None:
    assert texture_x(0.25, 64, facing) == expected


def test_wall_strip_clipping() -> None:
    assert wall_strip(0.5, 600) == (1200, -300, 0, 600)
    assert wall_strip(2.0, 600) == (300, 150, 150, 450)
