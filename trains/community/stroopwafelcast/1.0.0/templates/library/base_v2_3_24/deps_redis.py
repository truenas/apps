from typing import TYPE_CHECKING, NotRequired, TypedDict
import urllib.parse

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage

from .deps_perms import PermsContainer
from .error import RenderError
from .literals import RedisUrlVariant
from .validations import valid_port_or_raise, valid_redis_password_or_raise


class RedisConfig(TypedDict):
    password: str
    port: NotRequired[int]
    volume: "IxStorage"


SUPPORTED_REPOS = ["valkey/valkey", "ghcr.io/valkey-io/valkey"]


class RedisContainer:
    def __init__(
        self,
        render_instance: "Render",
        name: str,
        image: str,
        config: RedisConfig,
        perms_instance: PermsContainer,
    ):
        self._render_instance = render_instance
        self._name = name
        self._config = config

        for key in ("password", "volume"):
            if key not in config:
                raise RenderError(f"Expected [{key}] to be set for redis")

        valid_redis_password_or_raise(config["password"])

        port = valid_port_or_raise(self.get_port())
        self._get_repo(image)

        user, group = 568, 568
        run_as = self._render_instance.values.get("run_as")
        if run_as:
            user = run_as["user"] or user  # Avoids running as root
            group = run_as["group"] or group  # Avoids running as root
        c = self._render_instance.add_container(name, image)
        c.set_user(user, group)
        c.remove_devices()
        c.set_grace_period(60)
        c.healthcheck.set_test("redis", {"port": port, "password": config["password"]})

        c.environment.add_env("REDIS_PASSWORD", config["password"])
        # The config goes to the server on stdin, so the password is in no process arguments.
        # The image's entrypoint (tini) keeps its arguments, which every user on the host can read.
        # The image's entrypoint execs a command that is not an option as is.
        # The shell expands $REDIS_PASSWORD, its value is single quoted for the server's config parser.
        config_lines = [
            f"port {port}",
            "requirepass '$REDIS_PASSWORD'",
        ]
        server_config = "\n".join(config_lines)
        c.set_command(["sh", "-c", f"exec valkey-server - <<EOF\n{server_config}\nEOF"])

        c.add_storage("/data", config["volume"])
        perms_instance.add_or_skip_action(
            f"{self._name}_redis_data",
            config["volume"],
            {"uid": user, "gid": group, "mode": "check"},
        )

        # Store container for further configuration
        # For example: c.depends.add_dependency("other_container", "service_started")
        self._container = c

    def _get_repo(self, image):
        images = self._render_instance.values["images"]
        if image not in images:
            raise RenderError(f"Image [{image}] not found in values. Available images: [{', '.join(images.keys())}]")
        repo = images[image].get("repository")
        if not repo:
            raise RenderError("Could not determine repo")
        if repo not in SUPPORTED_REPOS:
            raise RenderError(f"Unsupported repo [{repo}] for redis. Supported repos: {', '.join(SUPPORTED_REPOS)}")
        return repo

    def get_port(self):
        return self._config.get("port") or 6379

    def get_url(self, variant: RedisUrlVariant, db: int | None = None):
        """[db] selects the logical database, the server's default of 16 allows 0-15."""
        addr = f"{self._name}:{self.get_port()}"
        raw_password = self._config["password"]
        password = urllib.parse.quote(raw_password, safe="")

        if variant == "dotnet_redis" and "," in raw_password:
            # StackExchange.Redis splits its configuration string on commas
            raise RenderError("Password cannot contain [,] for Dotnet Redis Password")

        if db is not None and (not isinstance(db, int) or isinstance(db, bool) or not 0 <= db <= 15):
            raise RenderError(f"Expected [db] to be an integer between 0 and 15, got [{db}]")

        urls: dict[RedisUrlVariant, str] = {
            "redis": f"redis://default:{password}@{addr}" + (f"/{db}" if db is not None else ""),
            "dotnet_redis": f"{addr},password={raw_password},abortConnect=false"
            + (f",defaultDatabase={db}" if db is not None else ""),
        }

        if variant not in urls:
            raise RenderError(f"Expected [variant] to be one of [{', '.join(urls.keys())}], got [{variant}]")
        return urls[variant]

    @property
    def container(self):
        return self._container
