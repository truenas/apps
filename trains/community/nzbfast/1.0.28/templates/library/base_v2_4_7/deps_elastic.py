from typing import TYPE_CHECKING, NotRequired

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage


from .deps_container import DepConfig, DepContainer, require_keys
from .deps_perms import PermsContainer


class ElasticConfig(DepConfig):
    image_selector: NotRequired[str]
    password: str
    node_name: str
    port: NotRequired[int]
    data: "IxStorage"


SUPPORTED_REPOS = ["elasticsearch"]
DATA_DIR = "/usr/share/elasticsearch/data"


class ElasticSearchContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: ElasticConfig, perms_instance: PermsContainer):
        require_keys("elasticsearch", config, ("password", "node_name", "data"))
        image = config.get("image_selector") or "elastic_search_image"
        super().__init__(render_instance, "elasticsearch", name, image, SUPPORTED_REPOS, config)
        self._config = config

        self.set_user(1000, 1000)
        basic_auth_header = self._render_instance.funcs["basic_auth_header"]("elastic", config["password"])
        self.healthcheck.set_test(
            "curl",
            {
                "port": self.get_port(),
                "path": "/_cluster/health?local=true",
                "headers": [("Authorization", basic_auth_header)],
            },
        )
        self.add_storage(DATA_DIR, config["data"])

        self.environment.add_env("ELASTIC_PASSWORD", config["password"])
        self.environment.add_env("http.port", self.get_port())
        self.environment.add_env("path.data", DATA_DIR)
        self.environment.add_env("path.repo", self.get_snapshots_dir())
        self.environment.add_env("node.name", config["node_name"])
        self.environment.add_env("discovery.type", "single-node")
        self.environment.add_env("xpack.security.enabled", True)
        self.environment.add_env("xpack.security.transport.ssl.enabled", False)

        perms_instance.add_or_skip_action(
            f"{self._name}_elastic_data", config["data"], {"uid": 1000, "gid": 1000, "mode": "check"}
        )

    def get_port(self):
        return self._config.get("port") or 9200

    def get_url(self):
        return f"http://{self._name}:{self.get_port()}"

    def get_snapshots_dir(self):
        return f"{DATA_DIR}/snapshots"
