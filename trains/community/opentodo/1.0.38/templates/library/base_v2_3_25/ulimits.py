from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .render import Render

from .error import RenderError
from .literals import UlimitName
from .validations import valid_ulimit_or_raise


class Ulimits:
    def __init__(self, render_instance: "Render"):
        self._render_instance = render_instance
        self._ulimits: dict[UlimitName, dict[str, int]] = {}

    def add(self, name: UlimitName, soft: int, hard: int | None = None):
        """Sets the soft and hard limit of [name]. With no hard limit, the hard limit equals the soft one.
        -1 means unlimited."""
        hard = soft if hard is None else hard
        name = valid_ulimit_or_raise(name, soft, hard)
        if name in self._ulimits:
            raise RenderError(f"Ulimit [{name}] already added")
        self._ulimits[name] = {"soft": soft, "hard": hard}

    def has_ulimits(self):
        return bool(self._ulimits)

    def render(self):
        return dict(sorted(self._ulimits.items()))
