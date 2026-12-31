from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .render import Render

from .error import RenderError
from .literals import DependCondition
from .validations import valid_depend_condition_or_raise


class Depends:
    def __init__(self, render_instance: "Render"):
        self._render_instance = render_instance
        self._dependencies: dict[str, DependCondition] = {}

    def add_dependency(self, name: str, condition: DependCondition):
        condition = valid_depend_condition_or_raise(condition)
        if name in self._dependencies:
            raise RenderError(f"Dependency [{name}] already added")
        if name not in self._render_instance.container_names():
            raise RenderError(
                f"Dependency [{name}] not found in defined containers. "
                f"Available containers: [{', '.join(self._render_instance.container_names())}]"
            )
        self._dependencies[name] = condition

    def has_dependencies(self):
        return len(self._dependencies) > 0

    def render(self):
        dependencies = dict(self._dependencies)
        for name, condition in self._dependencies.items():
            # An upgrade container runs before its server, so the server waits for it.
            # An init container needs the server running, so the server can't wait for it.
            # Whatever waits for the server has to do it instead
            init = self._render_instance.init_containers.get(name)
            # The init container also depends on the server, it must not wait for itself
            if init and init.depends is not self and condition == "service_healthy":
                dependencies[init.name()] = "service_completed_successfully"
        return {d: {"condition": c} for d, c in dependencies.items()}
