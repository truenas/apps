import re
from typing import TYPE_CHECKING
import urllib.parse

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage


from .container import Container
from .deps_container import DepConfig, DepContainer, UpgradeDepends, require_keys
from .deps_perms import PermsContainer
from .error import RenderError
from .literals import MongodbUrlVariant


class MongoDBConfig(DepConfig):
    image_selector: str
    user: str
    password: str
    database: str
    data: "IxStorage"


# Newest version the upgrade image can upgrade to
MAX_MONGODB_VERSION = 9
DATA_DIR = "/data/db"
SUPPORTED_REPOS = ["mongo"]


def get_major_version(tag: str):
    # Handle digest pins by taking only the tag part before the @
    tag = tag.split("@")[0]
    # 8.3.18 or 8.3.18-noble
    if not re.match(r"^\d+\.\d+\.\d+(-\w+)?$", tag):
        raise RenderError(f"Could not determine major version from tag [{tag}] for mongodb")
    return int(tag.split(".")[0])


class MongoDBContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: MongoDBConfig, perms_instance: PermsContainer):
        require_keys("mongodb", config, ("image_selector", "user", "password", "database", "data"))
        image = config["image_selector"]
        super().__init__(render_instance, "mongodb", name, image, SUPPORTED_REPOS, config)
        self._config = config

        target_major_version = self._get_target_version(image)
        self.healthcheck.set_test("mongodb", {"db": config["database"], "port": self.get_port()})

        upg = self._render_instance.add_container(f"{self._name}_upgrade", "mongo_upgrade_image")
        upg.set_entrypoint(["/bin/bash", "-c", "/upgrade.sh"])
        upg.setup_as_helper(profile="medium")
        upg.environment.add_env("TARGET_VERSION", target_major_version)
        self.depends = UpgradeDepends(self._render_instance, upg)

        user, group = self._get_run_as()
        containers: list[Container] = [self, upg]
        for container in containers:
            container.set_user(user, group)
            container.add_storage(DATA_DIR, config["data"])

        self.environment.add_env("MONGO_INITDB_ROOT_USERNAME", config["user"])
        self.environment.add_env("MONGO_INITDB_ROOT_PASSWORD", config["password"])
        self.environment.add_env("MONGO_INITDB_DATABASE", config["database"])

        perms_instance.add_or_skip_action(
            f"{self._name}_mongodb_data", config["data"], {"uid": user, "gid": group, "mode": "check"}
        )

    def _get_target_version(self, image: str):
        target_major_version = get_major_version(str(self._render_instance.values["images"][image]["tag"]))
        if target_major_version > MAX_MONGODB_VERSION:
            raise RenderError(f"MongoDB version [{target_major_version}] is not supported")
        return target_major_version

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
