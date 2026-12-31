from typing import TYPE_CHECKING, NotRequired
import urllib.parse

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage

from .deps_container import DepConfig, DepContainer, require_keys
from .deps_perms import PermsContainer
from .error import RenderError
from .literals import MariadbUrlVariant
from .validations import valid_port_or_raise


class MariadbConfig(DepConfig):
    image_selector: NotRequired[str]
    user: str
    password: str
    database: str
    root_password: NotRequired[str]
    port: NotRequired[int]
    auto_upgrade: NotRequired[bool]
    data: "IxStorage"


SUPPORTED_REPOS = ["mariadb"]


class MariadbContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: MariadbConfig, perms_instance: PermsContainer):
        require_keys("mariadb", config, ("user", "password", "database", "data"))
        image = config.get("image_selector") or "mariadb_image"
        super().__init__(render_instance, "mariadb", name, image, SUPPORTED_REPOS, config)
        self._config = config

        port = valid_port_or_raise(self.get_port())
        root_password = config.get("root_password") or config["password"]
        auto_upgrade = config.get("auto_upgrade", True)

        self.set_user(999, 999)
        self.healthcheck.set_test("mariadb", {"password": root_password, "port": port})

        self.add_storage("/var/lib/mysql", config["data"])
        perms_instance.add_or_skip_action(
            f"{self._name}_mariadb_data", config["data"], {"uid": 999, "gid": 999, "mode": "check"}
        )

        self.environment.add_env("MARIADB_USER", config["user"])
        self.environment.add_env("MARIADB_PASSWORD", config["password"])
        self.environment.add_env("MARIADB_ROOT_PASSWORD", root_password)
        self.environment.add_env("MARIADB_DATABASE", config["database"])
        self.environment.add_env("MARIADB_AUTO_UPGRADE", str(auto_upgrade).lower())
        self.set_command(["--port", str(port)])

    def get_url(self, variant: MariadbUrlVariant):
        user = urllib.parse.quote(self._config["user"], safe="")
        password = urllib.parse.quote(self._config["password"], safe="")
        addr = f"{self._name}:{self.get_port()}"
        db = self._config["database"]
        urls: dict[MariadbUrlVariant, str] = {
            "mysql": f"mysql://{user}:{password}@{addr}/{db}",
            "jdbc": f"jdbc:mariadb://{addr}/{db}",
        }

        if variant not in urls:
            raise RenderError(f"Expected [variant] to be one of [{', '.join(urls.keys())}], got [{variant}]")
        return urls[variant]

    def get_port(self):
        return self._config.get("port") or 3306
