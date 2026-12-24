import re
from typing import TYPE_CHECKING, NotRequired, TypedDict
import urllib.parse

if TYPE_CHECKING:
    from .render import Render
    from .storage import IxStorage


from .deps_perms import PermsContainer
from .error import RenderError
from .literals import DependCondition, PostgresUrlVariant
from .validations import valid_port_or_raise


class PostgresConfig(TypedDict):
    user: str
    password: str
    database: str
    port: NotRequired[int]
    max_connections: NotRequired[int]
    volume: "IxStorage"
    additional_options: NotRequired[dict[str, str]]


MAX_POSTGRES_VERSION = 18
# Postgres' own default for max_connections
DEFAULT_MAX_CONNECTIONS = 100
SUPPORTED_REPOS = [
    "postgres",
    "postgis/postgis",
    "paradedb/paradedb",
    "pgvector/pgvector",
    "timescale/timescaledb",
    "ghcr.io/oss-apps/postgres",
    "ghcr.io/immich-app/postgres",
]
ALPINE_REPOS = ["timescale/timescaledb"]
SUPPORTED_UPGRADE_REPOS = [
    "postgres",
    "postgis/postgis",
    "paradedb/paradedb",
    "pgvector/pgvector",
    # "timescale/timescaledb", // Currently NOT supported for upgrades
    "ghcr.io/oss-apps/postgres",
    "ghcr.io/immich-app/postgres",
]


def get_major_version(variant: str, tag: str):
    # Handle digest pins by taking only the tag part before the @
    tag = tag.split("@")[0]
    if variant == "postgres":
        # 17.7-bookworm
        regex = re.compile(r"^\d+\.\d+-\w+")

        def oper(x):
            return x.split(".")[0]

    elif variant == "postgis/postgis":
        # 17-3.5
        regex = re.compile(r"^\d+\-\d+\.\d+")

        def oper(x):
            return x.split("-")[0]

    elif variant == "pgvector/pgvector":
        # 0.8.1-pg17-trixie
        regex = re.compile(r"^\d+\.\d+\.\d+\-pg\d+(\-\w+)?")

        def oper(x):
            parts = x.split("-")
            return parts[1].lstrip("pg")

    elif variant == "ghcr.io/immich-app/postgres":
        # 15-vectorchord0.4.3
        regex = re.compile(r"^\d+\-vectorchord\d+\.\d+\.\d+")

        def oper(x):
            return x.split("-")[0]

    elif variant == "timescale/timescaledb":
        # 2.24.0-pg18
        regex = re.compile(r"^\d+\.\d+\.\d+-pg\d+")

        def oper(x):
            parts = x.split("-")
            return parts[1].lstrip("pg")

    elif variant == "paradedb/paradedb":
        # 0.21.8-pg18
        regex = re.compile(r"^v?\d+\.\d+\.\d+-pg\d+")

        def oper(x):
            parts = x.split("-")
            return parts[1].lstrip("pg")

    elif variant == "ghcr.io/oss-apps/postgres":
        # 18.0-trixie
        regex = re.compile(r"^\d+\.\d+-\w+")

        def oper(x):
            return x.split(".")[0]

    else:
        raise RenderError(f"Could not determine major version for unknown variant [{variant}]")

    if not regex.match(tag):
        raise RenderError(f"Could not determine major version from tag [{tag}] for variant [{variant}]")

    return oper(tag)


class PostgresContainer:
    def __init__(
        self, render_instance: "Render", name: str, image: str, config: PostgresConfig, perms_instance: PermsContainer
    ):
        self._render_instance = render_instance
        self._name = name
        self._config = config
        self._data_dir = None
        self._upgrade_name = f"{self._name}_upgrade"
        self._upgrade_container = None
        self._data_dir = "/var/lib/postgresql"

        for key in ("user", "password", "database", "volume"):
            if key not in config:
                raise RenderError(f"Expected [{key}] to be set for postgres")

        port = valid_port_or_raise(self.get_port())
        max_connections = self.get_max_connections()

        # TODO: Set some defaults for ZFS Optimizations (Need to check if applies on updates)
        # https://vadosware.io/post/everything-ive-seen-on-optimizing-postgres-on-zfs-on-linux/

        additional_options = config.get("additional_options", {})
        if "max_connections" in additional_options:
            raise RenderError("Use the [max_connections] key instead of setting it in [additional_options]")

        opts = ["-c", f"max_connections={max_connections}"]
        for k, v in additional_options.items():
            opts.extend(["-c", f"{k}={v}"])

        common_variables = {
            "POSTGRES_USER": config["user"],
            "POSTGRES_PASSWORD": config["password"],
            "POSTGRES_DB": config["database"],
            "PGPORT": port,
        }

        c = self._render_instance.add_container(name, image)
        containers = [c]

        c.set_shm_size_mb(256)
        c.remove_devices()
        c.set_grace_period(60)

        c.set_command(opts)

        target_major_version = self._get_target_version(image)
        # This is the new format upstream Postgres uses/suggests.
        # E.g., for Postgres 17, the data dir is /var/lib/postgresql/17/docker
        common_variables.update({"PGDATA": f"{self._data_dir}/{target_major_version}/docker"})

        repo = self._get_repo(image)
        c.healthcheck.set_test(
            "postgres",
            {
                "user": config["user"],
                "db": config["database"],
                "port": port,
                "binary": self._get_pg_isready_path(repo, target_major_version),
            },
        )
        if repo in SUPPORTED_UPGRADE_REPOS:
            upg = self._render_instance.add_container(self._upgrade_name, "postgres_upgrade_image")

            self._upgrade_container = upg
            containers.append(upg)

            upg.set_entrypoint(["/bin/bash", "-c", "/upgrade.sh"])
            upg.restart.set_policy("on-failure", 1)
            upg.healthcheck.disable()
            upg.setup_as_helper(profile="medium")
            upg.environment.add_env("TARGET_VERSION", target_major_version)

            c.depends.add_dependency(self._upgrade_name, "service_completed_successfully")

        for container in containers:
            # TODO: We can now use 568:568 (or any user/group).
            # Need to first plan a migration path for the existing users.
            container.set_user(999, 999)
            container.remove_devices()
            container.add_storage(self._data_dir, config["volume"])
            for k, v in common_variables.items():
                container.environment.add_env(k, v)

        perms_instance.add_or_skip_action(
            f"{self._name}_postgres_data", config["volume"], {"uid": 999, "gid": 999, "mode": "check"}
        )

        # Store container for further configuration
        # For example: c.depends.add_dependency("other_container", "service_started")
        self._container = c

    @property
    def container(self):
        return self._container

    def add_dependency(self, container_name: str, condition: DependCondition):
        self._container.depends.add_dependency(container_name, condition)
        if self._upgrade_container:
            self._upgrade_container.depends.add_dependency(container_name, condition)

    def _get_repo(self, image):
        images = self._render_instance.values["images"]
        if image not in images:
            raise RenderError(f"Image [{image}] not found in values. Available images: [{', '.join(images.keys())}]")
        repo = images[image].get("repository")
        if not repo:
            raise RenderError("Could not determine repo")
        if repo not in SUPPORTED_REPOS:
            raise RenderError(f"Unsupported repo [{repo}] for postgres. Supported repos: {', '.join(SUPPORTED_REPOS)}")
        return repo

    def _get_pg_isready_path(self, repo, major_version):
        # Alpine based images have no pg_wrapper, the binary is already in PATH
        if repo in ALPINE_REPOS:
            return "pg_isready"
        # Debian based images resolve pg_isready to the perl based pg_wrapper
        # Call the binary directly to avoid the perl overhead on every healthcheck
        return f"/usr/lib/postgresql/{major_version}/bin/pg_isready"

    def _get_target_version(self, image):
        repo = self._get_repo(image)
        images = self._render_instance.values["images"]
        if image not in images:
            raise RenderError(f"Image [{image}] not found in values. Available images: [{', '.join(images.keys())}]")
        tag = str(images[image].get("tag", ""))
        target_major_version = get_major_version(repo, tag)

        try:
            # Make sure we end up with an integer
            target_major_version = int(target_major_version)
        except ValueError:
            raise RenderError(f"Could not determine target major version from tag [{tag}]")

        if target_major_version > MAX_POSTGRES_VERSION:
            raise RenderError(f"Postgres version [{target_major_version}] is not supported")

        return target_major_version

    def get_port(self):
        return self._config.get("port") or 5432

    def get_max_connections(self):
        max_connections = self._config.get("max_connections") or DEFAULT_MAX_CONNECTIONS
        if max_connections < 1:
            raise RenderError(f"Expected [max_connections] to be greater than 0, got [{max_connections}]")
        return max_connections

    def get_url(self, variant: PostgresUrlVariant):
        raw_user = self._config["user"]
        raw_password = self._config["password"]

        # quote_plus encodes a space as [+], which URL parsers (libpq, SQLAlchemy, asyncpg) read as a literal [+]
        user = urllib.parse.quote(raw_user, safe="")
        password = urllib.parse.quote(raw_password, safe="")
        creds = f"{user}:{password}"
        addr = f"{self._name}:{self.get_port()}"
        db = self._config["database"]

        if variant == "dotnet_pgsql":
            for char in ["'", ";"]:
                if char in raw_password:
                    raise RenderError(f"Password cannot contain [{char}] for Dotnet Postgres Password")

        urls: dict[PostgresUrlVariant, str] = {
            "postgres": f"postgres://{creds}@{addr}/{db}?sslmode=disable",
            "postgresql": f"postgresql://{creds}@{addr}/{db}?sslmode=disable",
            "postgresql_no_creds": f"postgresql://{addr}/{db}?sslmode=disable",
            "postgresql_psycopg": f"postgresql+psycopg://{creds}@{addr}/{db}?sslmode=disable",
            "postgresql_psycopg2": f"postgresql+psycopg2://{creds}@{addr}/{db}?sslmode=disable",
            # asyncpg does not take libpq's sslmode
            "postgresql_asyncpg": f"postgresql+asyncpg://{creds}@{addr}/{db}",
            "jdbc": f"jdbc:postgresql://{addr}/{db}",
            "dotnet_pgsql": f"Host={addr};Database={db};Username={raw_user};Password={raw_password}",
            "host_port": addr,
        }

        if variant not in urls:
            raise RenderError(f"Expected [variant] to be one of [{', '.join(urls.keys())}], got [{variant}]")
        return urls[variant]
