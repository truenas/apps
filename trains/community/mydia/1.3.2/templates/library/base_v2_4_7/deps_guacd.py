from typing import TYPE_CHECKING, NotRequired

if TYPE_CHECKING:
    from .render import Render


from .deps_container import DepConfig, DepContainer


class GuacdConfig(DepConfig):
    image_selector: NotRequired[str]
    port: NotRequired[int]


SUPPORTED_REPOS = ["guacamole/guacd"]


class GuacdContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: GuacdConfig):
        image = config.get("image_selector") or "guacd_image"
        super().__init__(render_instance, "guacd", name, image, SUPPORTED_REPOS, config)
        self._config = config

        self.set_user(*self._get_run_as())
        self.environment.add_env("HOME", "/tmp")
        self.healthcheck.set_test("netcat", {"port": self.get_port()})
        self.set_command(["-l", str(self.get_port())])

    def get_port(self):
        return self._config.get("port") or 4822
