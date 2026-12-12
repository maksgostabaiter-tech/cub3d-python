import argparse
import sys
from pathlib import Path

from cub3d.errors import CubError
from cub3d.parser import parse_scene


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("ожидается положительное целое число") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("ожидается положительное целое число")
    return number


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python main.py", description="Лабиринт cub3D")
    parser.add_argument("scene", metavar="файл.cub", type=Path)
    parser.add_argument("--width", type=positive_int, default=960, help="ширина окна")
    parser.add_argument("--height", type=positive_int, default=600, help="высота окна")
    parser.add_argument("--column-width", type=int, choices=(1, 2), default=1, help="ширина полосы")
    args = parser.parse_args(argv)

    try:
        scene = parse_scene(args.scene)
        from cub3d.render import run_window

        run_window(scene, (args.width, args.height), args.column_width)
    except (CubError, OSError, ImportError) as exc:
        print(f"Error\n{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
