from typing import TYPE_CHECKING, NotRequired

if TYPE_CHECKING:
    from .render import Render


from .deps_container import DepConfig, DepContainer


class GotenbergConfig(DepConfig):
    image_selector: NotRequired[str]
    port: NotRequired[int]


SUPPORTED_REPOS = ["gotenberg/gotenberg"]


class GotenbergContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: GotenbergConfig):
        image = config.get("image_selector") or "gotenberg_image"
        super().__init__(render_instance, "gotenberg", name, image, SUPPORTED_REPOS, config)
        self._config = config

        self.set_user(*self._get_run_as())
        # A user without a passwd entry gets "/" as home, which is not writable
        self.environment.add_env("HOME", "/tmp")
        self.environment.add_env("API_PORT", self.get_port())
        self.healthcheck.set_test("curl", {"port": self.get_port(), "path": "/health"})

    def get_port(self):
        return self._config.get("port") or 3000

    def get_url(self):
        return f"http://{self._name}:{self.get_port()}"
