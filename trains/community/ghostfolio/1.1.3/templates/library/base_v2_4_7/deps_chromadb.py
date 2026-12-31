from typing import TYPE_CHECKING, NotRequired

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage


from .deps_container import DepConfig, DepContainer, require_keys
from .deps_perms import PermsContainer


class ChromaConfig(DepConfig):
    image_selector: NotRequired[str]
    port: NotRequired[int]
    data: "IxStorage"


SUPPORTED_REPOS = ["ghcr.io/chroma-core/chroma"]
DATA_DIR = "/data"


class ChromaContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: ChromaConfig, perms_instance: PermsContainer):
        require_keys("chromadb", config, ("data",))
        image = config.get("image_selector") or "chromadb_image"
        super().__init__(render_instance, "chromadb", name, image, SUPPORTED_REPOS, config)
        self._config = config

        user, group = self._get_run_as()
        self.set_user(user, group)
        self.healthcheck.set_test("http", {"port": self.get_port(), "path": "/api/v2/healthcheck"})
        self.add_storage(DATA_DIR, config["data"])

        self.environment.add_env("CHROMA_PERSIST_PATH", DATA_DIR)
        self.environment.add_env("CHROMA_LISTEN_ADDRESS", "0.0.0.0")
        self.environment.add_env("CHROMA_PORT", self.get_port())

        perms_instance.add_or_skip_action(
            f"{self._name}_chromadb_data", config["data"], {"uid": user, "gid": group, "mode": "check"}
        )

    def get_port(self):
        return self._config.get("port") or 8000
