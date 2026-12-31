from typing import TYPE_CHECKING, NotRequired

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage


from .deps_container import DepConfig, DepContainer, require_keys
from .deps_perms import PermsContainer


class MeiliConfig(DepConfig):
    image_selector: NotRequired[str]
    master_key: str
    port: NotRequired[int]
    data: "IxStorage"


SUPPORTED_REPOS = ["getmeili/meilisearch"]


class MeilisearchContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: MeiliConfig, perms_instance: PermsContainer):
        require_keys("meilisearch", config, ("master_key", "data"))
        image = config.get("image_selector") or "meilisearch_image"
        super().__init__(render_instance, "meilisearch", name, image, SUPPORTED_REPOS, config)
        self._config = config

        user, group = self._get_run_as()
        self.set_user(user, group)
        self.healthcheck.set_test("curl", {"port": self.get_port(), "path": "/health"})
        self.add_storage("/meili_data", config["data"])

        self.environment.add_env("MEILI_HTTP_ADDR", f"0.0.0.0:{self.get_port()}")
        self.environment.add_env("MEILI_NO_ANALYTICS", True)
        self.environment.add_env("MEILI_UPGRADE_DB", True)
        self.environment.add_env("MEILI_MASTER_KEY", config["master_key"])

        perms_instance.add_or_skip_action(
            f"{self._name}_meili_data", config["data"], {"uid": user, "gid": group, "mode": "check"}
        )

    def get_port(self):
        return self._config.get("port") or 7700

    def get_url(self):
        return f"http://{self._name}:{self.get_port()}"
