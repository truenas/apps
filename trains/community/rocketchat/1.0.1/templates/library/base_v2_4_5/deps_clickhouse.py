from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, NotRequired
import urllib.parse
from xml.etree import ElementTree

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage


from .deps_container import DepConfig, DepContainer, require_keys
from .deps_perms import PermsContainer
from .error import RenderError
from .literals import ClickhouseUrlVariant


class ClickhouseConfig(DepConfig):
    image_selector: NotRequired[str]
    user: str
    password: str
    database: str
    port: NotRequired[int]
    native_port: NotRequired[int]
    server_settings: NotRequired[Mapping[str, Any]]
    """Settings of the whole server. They can be nested, and None removes a setting"""
    profile_settings: NotRequired[Mapping[str, Any]]
    """Settings of the queries, e.g. max_threads. The server ignores them in server_settings"""
    data: "IxStorage"


SUPPORTED_REPOS = ["clickhouse/clickhouse-server"]
DATA_DIR = "/var/lib/clickhouse"
CONFIG_DIR = "/etc/clickhouse-server"

# The library sets these (or the image, from the environment variables), an app cannot change them
MANAGED_SERVER_SETTINGS = [
    "http_port",
    "listen_host",
    "path",
    "tcp_port",
    "timezone",
    "user_directories",
    "users_config",
]

# Internal logs that are stored in tables. They grow forever and their merges need memory
DISABLED_LOG_TABLES = [
    "aggregated_zookeeper_log",
    "asynchronous_insert_log",
    "asynchronous_metric_log",
    "background_schedule_pool_log",
    "backup_log",
    "blob_storage_log",
    "delta_lake_metadata_log",
    "error_log",
    "iceberg_metadata_log",
    "latency_log",
    "metric_log",
    "opentelemetry_span_log",
    "part_log",
    "processors_profile_log",
    "query_metric_log",
    "query_thread_log",
    "query_views_log",
    "s3queue_log",
    "session_log",
    "text_log",
    "trace_log",
    "zookeeper_connection_log",
]


def _add_settings(parent: ElementTree.Element, settings: Mapping[str, Any]):
    for name, value in settings.items():
        # A list is the same setting multiple times
        for item in value if isinstance(value, list) else [value]:
            element = ElementTree.SubElement(parent, name)
            if item is None:
                element.set("remove", "1")
            elif isinstance(item, Mapping):
                _add_settings(element, item)
            else:
                element.text = str(int(item) if isinstance(item, bool) else item)


def _to_xml(settings: Mapping[str, Any]) -> str:
    root = ElementTree.Element("clickhouse")
    _add_settings(root, settings)
    ElementTree.indent(root)
    return ElementTree.tostring(root, encoding="unicode")


class ClickhouseContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: ClickhouseConfig, perms_instance: PermsContainer):
        require_keys("clickhouse", config, ("user", "password", "database", "data"))
        image = config.get("image_selector") or "clickhouse_image"
        super().__init__(render_instance, "clickhouse", name, image, SUPPORTED_REPOS, config)
        self._config = config
        self._validate_config()

        user, group = self._get_run_as()
        self.set_user(user, group)
        self.ulimits.add("nofile", 262144)
        self.healthcheck.set_test(
            "clickhouse", {"host": self._name, "port": self.get_native_port(), "db": config["database"]}
        )
        self.add_storage(DATA_DIR, config["data"])

        self.configs.add(
            f"{self._name}-server-settings",
            _to_xml(self._get_server_settings()),
            f"{CONFIG_DIR}/config.d/ix-server-settings.xml",
        )
        if profile_settings := config.get("profile_settings"):
            self.configs.add(
                f"{self._name}-profile-settings",
                _to_xml({"profiles": {"default": profile_settings}}),
                f"{CONFIG_DIR}/users.d/ix-profile-settings.xml",
            )

        self.environment.add_env("CLICKHOUSE_USER", config["user"])
        self.environment.add_env("CLICKHOUSE_PASSWORD", config["password"])
        self.environment.add_env("CLICKHOUSE_DB", config["database"])
        # By default the database is only created when the data directory is empty.
        # If the first start is interrupted, it would never be created
        self.environment.add_env("CLICKHOUSE_ALWAYS_RUN_INITDB_SCRIPTS", 1)
        # A user without a passwd entry gets "/" as home, which is not writable
        self.environment.add_env("HOME", "/tmp")

        perms_instance.add_or_skip_action(
            f"{self._name}_clickhouse_data", config["data"], {"uid": user, "gid": group, "mode": "check"}
        )

    def _validate_config(self):
        # The image uses the user as the name of an XML element, and the database in a query without quotes
        names = {"user": self._config["user"], "database": self._config["database"]}
        for key, value in names.items():
            if not (value.isascii() and value.isidentifier()):
                raise RenderError(
                    f"Clickhouse {key} [{value}] can only contain letters, numbers and underscores, "
                    "and cannot start with a number"
                )
        if not self._config["password"]:
            raise RenderError("Clickhouse password cannot be empty, other containers would not be able to connect")

    def _get_server_settings(self) -> dict[str, Any]:
        app_settings = self._config.get("server_settings") or {}
        for key in app_settings:
            if key in MANAGED_SERVER_SETTINGS:
                raise RenderError(f"Clickhouse server setting [{key}] is managed by the library")

        return {
            "http_port": self.get_port(),
            "tcp_port": self.get_native_port(),
            # Without it, the server uses the TZ environment variable. Apps expect UTC
            "timezone": "UTC",
            "logger": {"level": "warning", "console": True, "size": "10M", "count": 3},
            # The default is 5 GiB, upstream recommends 500 MB for systems with less than 16 GB of memory
            "mark_cache_size": 500 * 1024 * 1024,
            "query_log": {"ttl": "event_date + INTERVAL 30 DAY DELETE"},
            **{table: None for table in DISABLED_LOG_TABLES},
            **app_settings,
        }

    def get_port(self):
        return self._config.get("port") or 8123

    def get_native_port(self):
        return self._config.get("native_port") or 9000

    def get_url(self, variant: ClickhouseUrlVariant):
        user = urllib.parse.quote(self._config["user"], safe="")
        password = urllib.parse.quote(self._config["password"], safe="")
        http_addr = f"{self._name}:{self.get_port()}"

        urls: dict[ClickhouseUrlVariant, str] = {
            "http": f"http://{user}:{password}@{http_addr}/{self._config['database']}",
            "http_no_creds": f"http://{http_addr}",
            "clickhouse_no_creds": f"clickhouse://{self._name}:{self.get_native_port()}",
        }

        if variant not in urls:
            raise RenderError(f"Expected [variant] to be one of [{', '.join(urls.keys())}], got [{variant}]")
        return urls[variant]
