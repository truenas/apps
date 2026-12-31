import re
from typing import TYPE_CHECKING, NotRequired
import urllib.parse

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage


from .deps_container import DepConfig, DepContainer, require_keys
from .deps_perms import PermsContainer
from .error import RenderError
from .literals import RabbitmqUrlVariant
from .validations import valid_port_or_raise


class RabbitmqConfig(DepConfig):
    image_selector: NotRequired[str]
    user: str
    password: str
    port: NotRequired[int]
    data: "IxStorage"


SUPPORTED_REPOS = ["rabbitmq"]
# The server upgrades its data on start, but only from some versions.
# Before adding one here, check that all the others can upgrade to it: https://www.rabbitmq.com/docs/upgrade
SUPPORTED_VERSIONS = ["4.4"]
DATA_DIR = "/var/lib/rabbitmq"
# The data is stored in a directory with this name, changing it makes existing installs start empty
HOSTNAME = "rabbitmq"


def get_version(tag: str):
    # Handle digest pins by taking only the tag part before the @
    tag = tag.split("@")[0]
    # 4.4.2 or 4.4.2-management
    match = re.match(r"^(\d+\.\d+)\.\d+(-\w+)?$", tag)
    if not match:
        raise RenderError(f"Could not determine version from tag [{tag}] for rabbitmq")
    return match.group(1)


class RabbitmqContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: RabbitmqConfig, perms_instance: PermsContainer):
        require_keys("rabbitmq", config, ("user", "password", "data"))
        image = config.get("image_selector") or "rabbitmq_image"
        super().__init__(render_instance, "rabbitmq", name, image, SUPPORTED_REPOS, config)
        self._config = config
        self._validate_config(image)

        user, group = self._get_run_as()
        self.set_user(user, group)
        self.set_hostname(HOSTNAME)
        # Every connection and queue needs open files, this is the minimum upstream recommends
        self.ulimits.add("nofile", 65536)
        # The port only opens at the end of the startup. The server's own checks start an Erlang VM each time
        self.healthcheck.set_test("tcp", {"port": self.get_port()})
        self.add_storage(DATA_DIR, config["data"])

        server_config = [
            # RABBITMQ_NODE_PORT also moves the clustering port to 20000 above it, which can be out of range
            f"listeners.tcp.default = {valid_port_or_raise(self.get_port())}",
            # It slows down the senders at 60% of the memory, but it sees the memory of the host and not the limit
            f"total_memory_available_override_value = {self.deploy.resources.get_memory_bytes()}",
        ]
        self.configs.add(f"{self._name}-config", "\n".join(server_config) + "\n", "/etc/rabbitmq/conf.d/90-ix.conf")

        self.environment.add_env("RABBITMQ_DEFAULT_USER", config["user"])
        self.environment.add_env("RABBITMQ_DEFAULT_PASS", config["password"])

        perms_instance.add_or_skip_action(
            f"{self._name}_rabbitmq_data", config["data"], {"uid": user, "gid": group, "mode": "check"}
        )

        self._setup_feature_flags(image)

    def _validate_config(self, image: str):
        for key in ("user", "password"):
            if not self._config[key]:
                raise RenderError(f"RabbitMQ {key} cannot be empty")

        version = get_version(str(self._render_instance.values["images"][image]["tag"]))
        if version not in SUPPORTED_VERSIONS:
            raise RenderError(
                f"RabbitMQ version [{version}] is not supported. Supported versions: {', '.join(SUPPORTED_VERSIONS)}"
            )

    def _setup_feature_flags(self, image: str):
        # An upgrade leaves the new feature flags disabled, and a later version can refuse to start without them
        init = self._render_instance.add_container(f"{self._name}_init", image)
        init.setup_as_helper(disable_network=False)
        init.set_user(*self._get_run_as())
        # Also shares the hostname, which is part of the server's address
        init.set_network_mode(f"service:{self._name}")
        # The server only accepts commands that have the cookie stored in its data
        init.add_storage(DATA_DIR, self._config["data"])
        init.set_entrypoint(["rabbitmqctl", "--node", f"rabbit@{HOSTNAME}", "enable_feature_flag", "all"])
        # Not before it is healthy, both would create the cookie if it is missing
        init.depends.add_dependency(self._name, "service_healthy")
        self._render_instance.init_containers[self._name] = init

    def get_port(self):
        return self._config.get("port") or 5672

    def get_url(self, variant: RabbitmqUrlVariant):
        user = urllib.parse.quote(self._config["user"], safe="")
        password = urllib.parse.quote(self._config["password"], safe="")

        urls: dict[RabbitmqUrlVariant, str] = {
            # The default virtual host is named "/". Clients don't agree on what a URL without it means
            "amqp": f"amqp://{user}:{password}@{self._name}:{self.get_port()}/%2F",
        }

        if variant not in urls:
            raise RenderError(f"Expected [variant] to be one of [{', '.join(urls.keys())}], got [{variant}]")
        return urls[variant]
