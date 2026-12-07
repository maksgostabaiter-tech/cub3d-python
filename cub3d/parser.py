import re
from pathlib import Path
from typing import cast

from cub3d.errors import SceneFormatError
from cub3d.scene import Color, Direction, Facing, Scene

TEXTURE_KEYS: tuple[Facing, ...] = ("NO", "SO", "WE", "EA")
REQUIRED_KEYS = (*TEXTURE_KEYS, "F", "C")
MAP_CHARS = frozenset("01NSEW ")
SPAWN_CHARS = frozenset("NSEW")


def parse_color(value: str, line: int | None = None) -> Color:
    parts = [part.strip() for part in value.split(",")]
    if len(parts) == 3 and all(re.fullmatch(r"[+-]?[0-9]+", part) for part in parts):
        try:
            red, green, blue = (int(part) for part in parts)
        except ValueError:
            pass
        else:
            if all(0 <= channel <= 255 for channel in (red, green, blue)):
                return red, green, blue
    prefix = f"строка {line}: " if line is not None else ""
    raise SceneFormatError(f"{prefix}цвет должен состоять из трёх целых чисел от 0 до 255")


def _texture_path(value: str, scene_dir: Path, line: int) -> Path:
    path = Path(value)
    if path.suffix.lower() != ".png":
        raise SceneFormatError(f"строка {line}: ожидается путь к текстуре PNG")
    for candidate in (path, scene_dir / path) if not path.is_absolute() else (path,):
        if candidate.is_file():
            return candidate.resolve()
    raise SceneFormatError(f"строка {line}: текстура не найдена: {value}")


def _scene_header(lines: list[str]) -> tuple[dict[str, tuple[str, int]], int]:
    values: dict[str, tuple[str, int]] = {}
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        fields = line.strip().split(maxsplit=1)
        key = fields[0]
        if key in REQUIRED_KEYS:
            if key in values:
                raise SceneFormatError(f"строка {index + 1}: элемент {key} задан повторно")
            if len(fields) != 2:
                raise SceneFormatError(f"строка {index + 1}: отсутствует значение {key}")
            values[key] = (fields[1], index + 1)
        elif len(values) == len(REQUIRED_KEYS):
            return values, index
        elif set(line) <= MAP_CHARS:
            missing = ", ".join(key for key in REQUIRED_KEYS if key not in values)
            raise SceneFormatError(f"строка {index + 1}: перед картой не хватает {missing}")
        else:
            raise SceneFormatError(f"строка {index + 1}: неизвестный элемент {key!r}")
    missing = ", ".join(key for key in REQUIRED_KEYS if key not in values)
    raise SceneFormatError(f"отсутствуют элементы: {missing}" if missing else "отсутствует карта")


def _parse_map(lines: list[str], start: int) -> tuple[tuple[str, ...], tuple[int, int], Direction]:
    end = len(lines)
    while end > start and not lines[end - 1].strip(" "):
        end -= 1
    rows = lines[start:end]
    width = max(map(len, rows))
    spawn: tuple[int, int] | None = None
    direction: Direction = "N"
    grid: list[str] = []
    for y, row in enumerate(rows):
        line = start + y + 1
        if not row:
            raise SceneFormatError(f"строка {line}: пустая строка внутри карты")
        for x, tile in enumerate(row):
            if tile not in MAP_CHARS:
                raise SceneFormatError(
                    f"строка {line}, колонка {x + 1}: недопустимый символ {tile!r}"
                )
            if tile in SPAWN_CHARS:
                if spawn is not None:
                    raise SceneFormatError(f"строка {line}, колонка {x + 1}: второй игрок")
                spawn = x, y
                direction = cast(Direction, tile)
                row = f"{row[:x]}0{row[x + 1 :]}"
        grid.append(row.ljust(width))
    if spawn is None:
        raise SceneFormatError("на карте отсутствует старт игрока")
    for y, row in enumerate(grid):
        for x, tile in enumerate(row):
            if tile == "0" and _touches_void(grid, x, y):
                raise SceneFormatError(
                    f"карта не замкнута: строка {start + y + 1}, колонка {x + 1}: "
                    "проходимая клетка граничит с пустотой"
                )
    return tuple(grid), spawn, direction


def _touches_void(grid: list[str], x: int, y: int) -> bool:
    if x == 0 or y == 0 or x == len(grid[0]) - 1 or y == len(grid) - 1:
        return True
    return any(" " in row[x - 1 : x + 2] for row in grid[y - 1 : y + 2])


def parse_scene(filename: str | Path) -> Scene:
    path = Path(filename)
    if path.suffix.lower() != ".cub":
        raise SceneFormatError("ожидается файл с расширением .cub")
    try:
        lines = path.read_text(encoding="utf-8-sig").split("\n")
    except UnicodeError as exc:
        raise SceneFormatError("файл сцены должен быть в кодировке UTF-8") from exc

    values, start = _scene_header(lines)
    textures: dict[Facing, Path] = {}
    for key in TEXTURE_KEYS:
        value, line = values[key]
        textures[key] = _texture_path(value, path.parent, line)
    floor = parse_color(*values["F"])
    ceiling = parse_color(*values["C"])
    grid, spawn, direction = _parse_map(lines, start)
    return Scene(grid, textures, floor, ceiling, spawn, direction)
