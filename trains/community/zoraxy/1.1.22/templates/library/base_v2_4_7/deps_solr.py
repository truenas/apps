from typing import TYPE_CHECKING, NotRequired

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage


from .deps_container import DepConfig, DepContainer, require_keys
from .deps_perms import PermsContainer


class SolrConfig(DepConfig):
    image_selector: NotRequired[str]
    core: str
    modules: NotRequired[list[str]]
    port: NotRequired[int]
    data: "IxStorage"


SUPPORTED_REPOS = ["solr"]


class SolrContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: SolrConfig, perms_instance: PermsContainer):
        require_keys("solr", config, ("core", "data"))
        image = config.get("image_selector") or "solr_image"
        super().__init__(render_instance, "solr", name, image, SUPPORTED_REPOS, config)
        self._config = config

        user, group = self._get_run_as()
        self.set_user(user, group)
        self.healthcheck.set_test("curl", {"port": self.get_port(), "path": f"/solr/{config['core']}/admin/ping"})
        self.add_storage("/var/solr", config["data"])

        self.set_command(["solr-precreate", config["core"]])

        self.environment.add_env("SOLR_PORT", self.get_port())
        if modules := config.get("modules"):
            self.environment.add_env("SOLR_MODULES", ",".join(modules))

        perms_instance.add_or_skip_action(
            f"{self._name}_solr_data", config["data"], {"uid": user, "gid": group, "mode": "check"}
        )

    def get_port(self):
        return self._config.get("port") or 8983

    def get_url(self):
        return f"http://{self._name}:{self.get_port()}/solr/{self._config['core']}"
