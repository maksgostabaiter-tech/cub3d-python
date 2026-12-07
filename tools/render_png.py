import argparse
import sys
from math import tau
from pathlib import Path
from statistics import mean
from time import perf_counter

from cub3d.errors import CubError
from cub3d.model import Player
from cub3d.parser import parse_scene
from cub3d.render import DEFAULT_SIZE, Renderer, frame_surface, save_frame
from main import positive_int


def main() -> int:
    parser = argparse.ArgumentParser(description="Сохранить кадр cub3D и измерить время рендера")
    parser.add_argument("scene", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=positive_int, default=DEFAULT_SIZE[0])
    parser.add_argument("--height", type=positive_int, default=DEFAULT_SIZE[1])
    parser.add_argument("--frames", type=positive_int, default=1)
    args = parser.parse_args()

    try:
        scene = parse_scene(args.scene)
        renderer = Renderer(scene)
        frame = frame_surface((args.width, args.height))
        player = Player.from_scene(scene)
        renderer.draw(frame, player)
        save_frame(frame, args.output)
        if args.frames > 1:
            for _ in range(12):
                renderer.draw(frame, player)
            times = []
            for _ in range(args.frames):
                started = perf_counter()
                renderer.draw(frame, player)
                times.append(perf_counter() - started)
                player.rotate(tau / args.frames)
            average = mean(times)
            print(f"{args.frames} кадров, {average * 1000:.2f} мс/кадр, {1 / average:.1f} FPS")
    except (CubError, OSError) as exc:
        print(f"Error\n{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
