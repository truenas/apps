from typing import TYPE_CHECKING, NotRequired

if TYPE_CHECKING:
    from .render import Render


from .deps_container import DepConfig, DepContainer


class TikaConfig(DepConfig):
    image_selector: NotRequired[str]
    port: NotRequired[int]


SUPPORTED_REPOS = ["apache/tika"]


class TikaContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: TikaConfig):
        image = config.get("image_selector") or "tika_image"
        super().__init__(render_instance, "tika", name, image, SUPPORTED_REPOS, config)
        self._config = config

        self.set_user(*self._get_run_as())
        self.healthcheck.set_test("wget", {"port": self.get_port(), "path": "/tika", "spider": False})
        self.set_command(["--port", str(self.get_port())])

    def get_port(self):
        return self._config.get("port") or 9998

    def get_url(self):
        return f"http://{self._name}:{self.get_port()}"
