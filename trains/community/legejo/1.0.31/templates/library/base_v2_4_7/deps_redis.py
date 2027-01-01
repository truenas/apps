from typing import TYPE_CHECKING, NotRequired
import urllib.parse

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage

from .deps_container import DepConfig, DepContainer, require_keys
from .deps_perms import PermsContainer
from .error import RenderError
from .literals import RedisUrlVariant
from .validations import valid_port_or_raise, valid_redis_password_or_raise


class RedisConfig(DepConfig):
    image_selector: NotRequired[str]
    password: str
    port: NotRequired[int]
    # Defaults to a temporary volume
    data: NotRequired["IxStorage"]
    append_only: NotRequired[bool]
    """
    Saves every write to disk, a crash loses about 1 second of data instead of minutes.
    Can't be enabled in apps that already store data. The server would ignore it and start empty.
    """


SUPPORTED_REPOS = ["valkey/valkey", "ghcr.io/valkey-io/valkey"]


class RedisContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: RedisConfig, perms_instance: PermsContainer):
        require_keys("redis", config, ("password",))
        valid_redis_password_or_raise(config["password"])
        image = config.get("image_selector") or "redis_image"
        super().__init__(render_instance, "redis", name, image, SUPPORTED_REPOS, config)
        self._config = config

        port = valid_port_or_raise(self.get_port())
        data: IxStorage = config.get("data") or {
            "type": "temporary",
            "volume_config": {"volume_name": "redis-data"},
        }
        append_only = config.get("append_only", False)
        if append_only and data["type"] == "temporary":
            raise RenderError("Expected [data] to not be temporary when [append_only] is set for redis")

        user, group = self._get_run_as()
        self.set_user(user, group)
        self.healthcheck.set_test("redis", {"port": port, "password": config["password"]})

        self.environment.add_env("REDIS_PASSWORD", config["password"])
        # The config goes to the server on stdin, so the password is in no process arguments.
        # The image's entrypoint (tini) keeps its arguments, which every user on the host can read.
        # The image's entrypoint execs a command that is not an option as is.
        # The shell expands $REDIS_PASSWORD, its value is single quoted for the server's config parser.
        config_lines = [
            f"port {port}",
            "requirepass '$REDIS_PASSWORD'",
        ]
        if append_only:
            config_lines.append("appendonly yes")
        server_config = "\n".join(config_lines)
        self.set_command(["sh", "-c", f"exec valkey-server - <<EOF\n{server_config}\nEOF"])

        self.add_storage("/data", data)
        perms_instance.add_or_skip_action(
            f"{self._name}_redis_data", data, {"uid": user, "gid": group, "mode": "check"}
        )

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
