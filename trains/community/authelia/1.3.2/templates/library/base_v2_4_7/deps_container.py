from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, NotRequired, TypedDict

if TYPE_CHECKING:
    from .render import Render

from .container import Container
from .depends import Depends
from .error import RenderError
from .literals import DependCondition


class DepConfig(TypedDict):
    """The keys every dependency supports"""

    additional_envs: NotRequired[Sequence[Mapping[str, Any]]]


def require_keys(dep: str, config: Mapping[str, Any], keys: Sequence[str]):
    for key in keys:
        if key not in config:
            raise RenderError(f"Expected [{key}] to be set for {dep}")


class UpgradeDepends(Depends):
    """The upgrade container runs before the dependency, so it waits for everything the dependency waits for"""

    def __init__(self, render_instance: "Render", upgrade_container: Container):
        super().__init__(render_instance)
        self._upgrade_container = upgrade_container
        super().add_dependency(upgrade_container.name(), "service_completed_successfully")

    def add_dependency(self, name: str, condition: DependCondition):
        super().add_dependency(name, condition)
        self._upgrade_container.depends.add_dependency(name, condition)


class DepContainer(Container):
    """A container of a known dependency, it registers itself to the render instance"""

    def __init__(
        self,
        render_instance: "Render",
        dep: str,
        name: str,
        image: str,
        supported_repos: Sequence[str],
        config: DepConfig,
    ):
        super().__init__(render_instance, name.strip(), image)

        self._repo: str = render_instance.values["images"][image]["repository"]
        if self._repo not in supported_repos:
            raise RenderError(
                f"Unsupported repo [{self._repo}] for {dep}. Supported repos: {', '.join(supported_repos)}"
            )

        render_instance.register_container(self)

        self.remove_devices()
        self.set_grace_period(60)
        self.environment.add_user_envs(config.get("additional_envs") or [])

    def _get_run_as(self) -> tuple[int, int]:
        user, group = 568, 568
        run_as = self._render_instance.values.get("run_as")
        if run_as:
            user = run_as["user"] or user  # Avoids running as root
            group = run_as["group"] or group  # Avoids running as root
        return user, group
