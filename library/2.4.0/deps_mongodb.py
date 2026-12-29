from typing import TYPE_CHECKING, NotRequired, TypedDict
import urllib.parse

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage


from .deps_container import DepContainer, require_keys
from .deps_perms import PermsContainer
from .error import RenderError
from .literals import MongodbUrlVariant


class MongoDBConfig(TypedDict):
    image_selector: NotRequired[str]
    user: str
    password: str
    database: str
    data: "IxStorage"


SUPPORTED_REPOS = ["mongo"]


class MongoDBContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: MongoDBConfig, perms_instance: PermsContainer):
        require_keys("mongodb", config, ("user", "password", "database", "data"))
        image = config.get("image_selector") or "mongo_image"
        super().__init__(render_instance, "mongodb", name, image, SUPPORTED_REPOS)
        self._config = config

        user, group = self._get_run_as()
        self.set_user(user, group)
        self.healthcheck.set_test("mongodb", {"db": config["database"], "port": self.get_port()})
        self.add_storage("/data/db", config["data"])

        self.environment.add_env("MONGO_INITDB_ROOT_USERNAME", config["user"])
        self.environment.add_env("MONGO_INITDB_ROOT_PASSWORD", config["password"])
        self.environment.add_env("MONGO_INITDB_DATABASE", config["database"])

        perms_instance.add_or_skip_action(
            f"{self._name}_mongodb_data", config["data"], {"uid": user, "gid": group, "mode": "check"}
        )

    def get_port(self):
        # mongod is not given a port, so it always listens on its default
        return 27017

    def get_url(self, variant: MongodbUrlVariant):
        user = urllib.parse.quote(self._config["user"], safe="")
        password = urllib.parse.quote(self._config["password"], safe="")
        creds = f"{user}:{password}"
        addr = f"{self._name}:{self.get_port()}"
        db = self._config["database"]

        urls: dict[MongodbUrlVariant, str] = {
            # The user is created as a root user, which lives in the admin database
            "mongodb": f"mongodb://{creds}@{addr}/{db}?authSource=admin",
            "host_port": addr,
        }

        if variant not in urls:
            raise RenderError(f"Expected [variant] to be one of [{', '.join(urls.keys())}], got [{variant}]")
        return urls[variant]
