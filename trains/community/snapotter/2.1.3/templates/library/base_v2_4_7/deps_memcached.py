from typing import TYPE_CHECKING, NotRequired

if TYPE_CHECKING:
    from .render import Render


from .deps_container import DepConfig, DepContainer


class MemcachedConfig(DepConfig):
    image_selector: NotRequired[str]
    port: NotRequired[int]
    memory_mb: NotRequired[int]


SUPPORTED_REPOS = ["memcached"]


class MemcachedContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: MemcachedConfig):
        image = config.get("image_selector") or "memcached_image"
        super().__init__(render_instance, "memcached", name, image, SUPPORTED_REPOS, config)
        self._config = config

        self.set_user(*self._get_run_as())
        self.healthcheck.set_test("tcp", {"port": self.get_port()})

        mem = self._config.get("memory_mb") or 256
        self.set_command(["-p", str(self.get_port()), "-m", f"{mem}M"])

    def get_port(self):
        return self._config.get("port") or 11211

    def get_address(self):
        return f"{self._name}:{self.get_port()}"
