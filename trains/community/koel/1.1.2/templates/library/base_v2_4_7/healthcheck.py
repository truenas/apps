from collections.abc import Callable, Mapping
import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .render import Render

from .error import RenderError
from .formatter import escape_dollar
from .literals import HealthcheckVariant
from .validations import valid_http_path_or_raise, valid_http_scheme_or_raise

# A test's command and the environment variables it needs in the container,
# e.g. secrets that would otherwise be exposed in the process list as arguments
HealthcheckTest = tuple[list[str], dict[str, str]]


class Healthcheck:
    def __init__(self, render_instance: "Render"):
        self._render_instance = render_instance
        self._test: str | list[str] = ""
        self._env: dict[str, str] = {}
        self._interval_sec: int = 30
        self._timeout_sec: int = 5
        self._retries: int = 5
        self._start_period_sec: int = 15
        self._start_interval_sec: int = 2
        self._disabled: bool = False
        self._use_built_in: bool = False

    def _get_test(self):
        if isinstance(self._test, str):
            return escape_dollar(self._test)
        return [escape_dollar(t) for t in self._test]

    def disable(self):
        self._disabled = True

    def use_built_in(self):
        self._use_built_in = True

    def set_custom_test(self, test: str | list[str]):
        if isinstance(test, list) and test[0] == "CMD" and any(t.startswith("$") for t in test):
            raise RenderError(f"Healthcheck with 'CMD' cannot contain shell variables '{test}'")
        if self._disabled:
            raise RenderError("Cannot set custom test when healthcheck is disabled")
        self._test = test
        self._env = {}

    def set_test(self, variant: HealthcheckVariant, config: Mapping[str, Any] | None = None):
        config = config or {}
        test, env = test_mapping(variant, config)
        self.set_custom_test(test)
        self._env = env

    def set_interval(self, interval: int):
        self._interval_sec = interval

    def set_timeout(self, timeout: int):
        self._timeout_sec = timeout

    def set_retries(self, retries: int):
        self._retries = retries

    def set_start_period(self, start_period: int):
        self._start_period_sec = start_period

    def set_start_interval(self, start_interval: int):
        self._start_interval_sec = start_interval

    def has_healthcheck(self):
        return not self._use_built_in

    def get_env(self) -> dict[str, str]:
        """The environment variables the active test needs, the container adds them when it renders."""
        if self._disabled or self._use_built_in:
            return {}
        return dict(self._env)

    def render(self):
        if self._use_built_in:
            return RenderError("Should not be called when built in healthcheck is used")

        if self._disabled:
            return {"disable": True}

        if not self._test:
            raise RenderError("Healthcheck test is not set")

        return {
            "test": self._get_test(),
            "retries": self._retries,
            "interval": f"{self._interval_sec}s",
            "timeout": f"{self._timeout_sec}s",
            "start_period": f"{self._start_period_sec}s",
            "start_interval": f"{self._start_interval_sec}s",
        }


def test_mapping(variant: HealthcheckVariant, config: Mapping[str, Any] | None = None) -> HealthcheckTest:
    config = config or {}
    tests: dict[HealthcheckVariant, Callable[[Mapping[str, Any]], HealthcheckTest]] = {
        "curl": curl_test,
        "wget": wget_test,
        "http": http_test,
        "netcat": netcat_test,
        "tcp": tcp_test,
        "redis": redis_test,
        "postgres": postgres_test,
        "mariadb": mariadb_test,
        "mongodb": mongodb_test,
        "clickhouse": clickhouse_test,
        "pidof": pidof_test,
        "pgrep": pgrep_test,
        "node": node_test,
        "node_tcp": node_tcp_test,
    }

    if variant not in tests:
        raise RenderError(f"Test variant [{variant}] is not valid. Valid options are: [{', '.join(tests.keys())}]")

    return tests[variant](config)


def get_key(config: Mapping[str, Any], key: str, default: Any, required: bool):
    if key not in config:
        if not required:
            return default
        raise RenderError(f"Expected [{key}] to be set")
    return config[key]


def curl_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    port = get_key(config, "port", None, True)
    path = valid_http_path_or_raise(get_key(config, "path", "/", False))
    scheme = get_key(config, "scheme", "http", False)
    host = get_key(config, "host", "127.0.0.1", False)
    headers = get_key(config, "headers", [], False)
    method = get_key(config, "method", "GET", False)
    data = get_key(config, "data", None, False)

    cmd = [
        "CMD",
        "curl",
        "--request",
        method,
        "--silent",
        "--output",
        "/dev/null",
        "--show-error",
        "--fail",
    ]

    if scheme == "https":
        cmd.append("--insecure")

    for header in headers:
        if not header[0] or not header[1]:
            raise RenderError("Expected [header] to be a list of two items for curl test")
        cmd.extend(["--header", f"{header[0]}: {header[1]}"])

    if data is not None:
        cmd.extend(["--data", json.dumps(data)])

    cmd.append(f"{scheme}://{host}:{port}{path}")
    return cmd, {}


def wget_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    port = get_key(config, "port", None, True)
    path = valid_http_path_or_raise(get_key(config, "path", "/", False))
    method = get_key(config, "method", "", False)
    scheme = get_key(config, "scheme", "http", False)
    host = get_key(config, "host", "127.0.0.1", False)
    headers = get_key(config, "headers", [], False)
    spider = get_key(config, "spider", True, False)
    data = get_key(config, "data", None, False)
    busybox = get_key(config, "busybox", False, False)

    cmd = ["CMD", "wget", "--quiet"]
    if method:
        if busybox:
            raise RenderError("Cannot use method with busybox's wget")
        cmd.extend(["--method", method])

    if spider:
        cmd.append("--spider")
    else:
        cmd.extend(["-O", "/dev/null"])

    if scheme == "https":
        cmd.append("--no-check-certificate")

    for header in headers:
        if not header[0] or not header[1]:
            raise RenderError("Expected [header] to be a list of two items for wget test")
        cmd.extend(["--header", f"{header[0]}: {header[1]}"])

    if data is not None:
        if busybox:
            cmd.extend(["--post-data", json.dumps(data)])
        else:
            cmd.extend(["--body-data", json.dumps(data)])

    cmd.append(f"{scheme}://{host}:{port}{path}")

    return cmd, {}


def http_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    port = get_key(config, "port", None, True)
    path = valid_http_path_or_raise(get_key(config, "path", "/", False))
    host = get_key(config, "host", "127.0.0.1", False)

    hc = f"""{{ printf "GET {path} HTTP/1.1\\r\\nHost: {host}\\r\\nConnection: close\\r\\n\\r\\n" >&0; grep "HTTP" | grep -q "200"; }} 0<>/dev/tcp/{host}/{port}"""  # noqa
    return ["CMD-SHELL", f"/bin/bash -c '{hc}'"], {}


def netcat_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    port = get_key(config, "port", None, True)
    host = get_key(config, "host", "127.0.0.1", False)
    udp_mode = get_key(config, "udp", False, False)
    cmd = ["CMD", "nc", "-z", "-w", "1"]

    if udp_mode:
        cmd.append("-u")

    cmd.extend([host, str(port)])

    return cmd, {}


def tcp_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    port = get_key(config, "port", None, True)
    host = get_key(config, "host", "127.0.0.1", False)

    return [
        "CMD",
        "timeout",
        "1",
        "bash",
        "-c",
        f"cat < /dev/null > /dev/tcp/{host}/{port}",
    ], {}


def redis_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    port = get_key(config, "port", 6379, False)
    host = get_key(config, "host", "127.0.0.1", False)
    password = get_key(config, "password", None, False)

    # Password is not passed with "-a" as it would be exposed in the process list
    # redis-cli reads the password from the REDISCLI_AUTH env var instead
    env = {"REDISCLI_AUTH": password} if password else {}
    return ["CMD", "redis-cli", "-h", host, "-p", str(port), "ping"], env


def postgres_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    port = get_key(config, "port", 5432, False)
    host = get_key(config, "host", "127.0.0.1", False)
    user = get_key(config, "user", None, True)
    db = get_key(config, "db", None, True)
    binary = get_key(config, "binary", "pg_isready", False)

    return ["CMD", binary, "-h", host, "-p", str(port), "-U", user, "-d", db], {}


def mariadb_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    port = get_key(config, "port", 3306, False)
    host = get_key(config, "host", "127.0.0.1", False)
    password = get_key(config, "password", None, True)

    # Password is not passed with "--password" as it would be exposed in the process list
    # mariadb-admin reads the password from the MYSQL_PWD env var instead.
    # The image's entrypoint sets MYSQL_PWD itself on every client call it makes, so it is not affected
    return (
        [
            "CMD",
            "mariadb-admin",
            "--user=root",
            f"--host={host}",
            f"--port={port}",
            "ping",
        ],
        {"MYSQL_PWD": password},
    )


def mongodb_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    port = get_key(config, "port", 27017, False)
    # On the first start, a temporary server listens only on 127.0.0.1 while the image creates the user.
    # The real server listens on all addresses, so only that one answers on 127.0.0.2
    host = get_key(config, "host", "127.0.0.2", False)
    db = get_key(config, "db", None, True)
    replica_set = get_key(config, "replica_set", "", False)

    check = 'db.adminCommand("ping")'
    if replica_set:
        # The name is not there while the image creates the user, that server is writable but not a replica set
        check = f'const h = db.hello(); quit(h.setName === "{replica_set}" && h.isWritablePrimary ? 0 : 1)'

    return [
        "CMD",
        "mongosh",
        "--host",
        host,
        "--port",
        str(port),
        db,
        "--eval",
        check,
        "--quiet",
    ], {}


def clickhouse_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    port = get_key(config, "port", 9000, False)
    # On every start, a temporary server listens only on 127.0.0.1 while the image creates the database.
    # The real server listens on all addresses, so only that one answers on 127.0.0.2
    host = get_key(config, "host", "127.0.0.2", False)
    db = get_key(config, "db", None, True)

    # The client reads the user and the password from the CLICKHOUSE_USER and CLICKHOUSE_PASSWORD env vars,
    # which the server's container already has. Newer images have no shell, wget or curl
    return [
        "CMD",
        "clickhouse",
        "client",
        "--host",
        host,
        "--port",
        str(port),
        "--database",
        db,
        "--query",
        "SELECT 1",
    ], {}


def pidof_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    process = get_key(config, "process", None, True)

    # -s - Single shot, return 0 if at least one process found
    return ["CMD", "pidof", "-s", process], {}


def pgrep_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    process = get_key(config, "process", None, True)

    # -f - Match against full process name
    return ["CMD", "pgrep", "-f", process], {}


def node_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    binary = get_key(config, "binary", "node", False)
    host = get_key(config, "host", "127.0.0.1", False)
    port = get_key(config, "port", None, True)
    path = valid_http_path_or_raise(get_key(config, "path", "/", False))
    scheme = valid_http_scheme_or_raise(get_key(config, "scheme", "http", False), "Healthcheck")

    opts = {"host": host, "port": port, "path": path}
    if scheme == "https":
        opts["rejectUnauthorized"] = False

    script = (
        f"require('{scheme}').get({json.dumps(opts)}, "
        "r => process.exit(r.statusCode === 200 ? 0 : 1))"
        ".on('error', () => process.exit(1));"
    )

    return ["CMD", binary, "-e", script], {}


def node_tcp_test(config: Mapping[str, Any]) -> HealthcheckTest:
    config = config or {}
    binary = get_key(config, "binary", "node", False)
    host = get_key(config, "host", "127.0.0.1", False)
    port = get_key(config, "port", None, True)

    script = (
        f"require('net').connect({port}, {json.dumps(host)}, () => process.exit(0)).on('error', () => process.exit(1));"
    )

    return ["CMD", binary, "-e", script], {}
