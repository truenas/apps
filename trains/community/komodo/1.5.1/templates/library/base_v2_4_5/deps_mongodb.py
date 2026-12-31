from collections.abc import Mapping
import hashlib
import re
from typing import TYPE_CHECKING, Any, NotRequired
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
    replica_set: NotRequired[bool]
    """Runs it as a replica set with a single member, for apps that need transactions or change streams"""


# Newest version the upgrade image can upgrade to
MAX_MONGODB_VERSION = 9
DATA_DIR = "/data/db"
SUPPORTED_REPOS = ["mongo"]

# Stored in the data, changing it breaks existing replica sets
REPLICA_SET_NAME = "rs0"
# By default it can grow to 5% of the free disk space. This is the minimum of that default,
# a bigger one is only useful to other members that need to catch up
OPLOG_SIZE_MB = 990
KEY_FILE = "/replica-set-key"

# Safe to run on every start
REPLICA_SET_INIT_SCRIPT = """
const NotYetInitialized = 94;
const { REPLICA_SET, MEMBER_HOST, MONGO_USER, MONGO_PASSWORD } = process.env;
const creds = `${encodeURIComponent(MONGO_USER)}:${encodeURIComponent(MONGO_PASSWORD)}`;
const uri = `mongodb://${creds}@${MEMBER_HOST}/admin?directConnection=true&serverSelectionTimeoutMS=2000`;

function waitForServer() {
  for (let tries = 1; ; tries++) {
    // Not returned directly: mongosh would not wait for it here, and the catch would miss the error
    try { const db = connect(uri); return db; }
    catch (e) { if (tries === 60) throw e; sleep(2000); }
  }
}

function getReplicaSetConfig(conn) {
  try { return conn.adminCommand({ replSetGetConfig: 1 }).config; }
  catch (e) { if (e.code === NotYetInitialized) return null; throw e; }
}

const conn = waitForServer();
const current = getReplicaSetConfig(conn);

if (!current) {
  print(`Initiating replica set [${REPLICA_SET}] with [${MEMBER_HOST}]`);
  conn.adminCommand({ replSetInitiate: { _id: REPLICA_SET, members: [{ _id: 0, host: MEMBER_HOST }] } });
} else if (current.members.length === 1 && current.members[0].host !== MEMBER_HOST) {
  // The container was renamed. Without a reachable member there is no primary, so it has to be forced
  print(`Changing the member from [${current.members[0].host}] to [${MEMBER_HOST}]`);
  current.members[0].host = MEMBER_HOST;
  current.version++;
  conn.adminCommand({ replSetReconfig: current, force: true });
} else { print(`Replica set [${REPLICA_SET}] is already set up`); }
""".lstrip()


def get_major_version(tag: str):
    # Handle digest pins by taking only the tag part before the @
    tag = tag.split("@")[0]
    # 8.3.18 or 8.3.18-noble
    if not re.match(r"^\d+\.\d+\.\d+(-\w+)?$", tag):
        raise RenderError(f"Could not determine major version from tag [{tag}] for mongodb")
    return int(tag.split(".")[0])


class MongoDBContainer(DepContainer):
    _replica_set_init: Container | None = None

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

        if config.get("replica_set"):
            self._setup_replica_set(upg)

    def _setup_replica_set(self, upgrade_container: Container):
        # With authentication enabled, a replica set only starts with a key file. Its members use it to
        # authenticate to each other. There is only one here, so it can change along with the password
        key = hashlib.sha256(f"replica-set-key:{self._config['password']}".encode()).hexdigest()
        # The server refuses a key that others can read
        self.configs.add(f"{self._name}-replica-set-key", key, KEY_FILE, "0400", owner=self._get_run_as())
        self.set_command(
            ["mongod", "--replSet", REPLICA_SET_NAME, "--keyFile", KEY_FILE, "--oplogSize", str(OPLOG_SIZE_MB)]
        )
        self.healthcheck.set_test(
            "mongodb", {"db": self._config["database"], "port": self.get_port(), "replica_set": REPLICA_SET_NAME}
        )

        upgrade_container.environment.add_env("REPLICA_SET", REPLICA_SET_NAME)
        # It has no network, but the server has to find itself with the address stored in the data
        upgrade_container.add_extra_host(self._name, "127.0.0.1")

        init = self._render_instance.add_container(f"{self._name}_init", self._config["image_selector"])
        init.setup_as_helper(disable_network=False)
        init.set_user(*self._get_run_as())
        init.configs.add("mongodb-replica-set-init.js", REPLICA_SET_INIT_SCRIPT, "/init.js")
        init.set_entrypoint(["mongosh", "--nodb", "--norc", "--quiet", "/init.js"])
        # The default is the data directory
        init.environment.add_env("HOME", "/tmp")
        init.environment.add_env("REPLICA_SET", REPLICA_SET_NAME)
        # The server gives this address to the clients, so it has to work from the other containers
        init.environment.add_env("MEMBER_HOST", f"{self._name}:{self.get_port()}")
        init.environment.add_env("MONGO_USER", self._config["user"])
        init.environment.add_env("MONGO_PASSWORD", self._config["password"])
        init.depends.add_dependency(self._name, "service_started")
        self._replica_set_init = init
        self._render_instance.init_containers[self._name] = init.name()

    def add_network(self, network: str, config: Mapping[str, Any] = {}):
        super().add_network(network, config)
        # Without the config, aliases and addresses are only for the server
        if self._replica_set_init:
            self._replica_set_init.add_network(network)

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
        opts = f"&replicaSet={REPLICA_SET_NAME}" if self._config.get("replica_set") else ""

        # The user is created as a root user, which lives in the admin database
        url = f"mongodb://{creds}@{addr}/{db}?authSource=admin{opts}"

        urls: dict[MongodbUrlVariant, str] = {
            "mongodb": url,
            # Node gives up on the IPv4 address after 250ms and tries IPv6, where the server does not listen.
            # That is easy to reach while an app is busy starting. Only the Node driver has this option
            "mongodb_node": f"{url}&autoSelectFamilyAttemptTimeout=5000",
            "host_port": addr,
        }

        if variant not in urls:
            raise RenderError(f"Expected [variant] to be one of [{', '.join(urls.keys())}], got [{variant}]")
        return urls[variant]
