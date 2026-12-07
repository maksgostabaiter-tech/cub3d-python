class CubError(Exception):
    """Ошибка, которую можно показать пользователю."""


class SceneFormatError(CubError):
    """Содержимое сцены не соответствует формату .cub."""


class RaycastError(CubError):
    """Луч не встретил стену в пределах карты."""
