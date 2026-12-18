import http.client
import json
import socket
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .render import Render

from .error import RenderError
from .validations import is_truenas_system

# Talks to the Docker Engine API directly, TrueNAS no longer ships the docker SDK (middleware#20413)
# https://docs.docker.com/reference/api/engine/
DOCKER_SOCKET = "/var/run/docker.sock"
# The docker SDK used the same timeout
DOCKER_TIMEOUT = 60
# Before this, an IPv6 network took the default gateway over IPv4 networks, ignoring gw_priority
# https://github.com/moby/moby/issues/51999 (fixed by moby/moby#52328)
IPV6_GW_PRIORITY_FIX_VERSION = (29, 4, 1)


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, socket_path: str, timeout: float):
        super().__init__("localhost", timeout=timeout)
        self._socket_path = socket_path

    def connect(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        # Stored first, so close() also closes it when connect() fails
        self.sock = sock
        sock.settimeout(self.timeout)
        sock.connect(self._socket_path)


def docker_request(socket_path: str, method: str, path: str) -> Any:
    """Send a request to the Docker Engine API and return the decoded JSON response, or None when it is empty."""
    conn = UnixHTTPConnection(socket_path, DOCKER_TIMEOUT)
    try:
        conn.request(method, path)
        response = conn.getresponse()
        data = response.read()
    finally:
        conn.close()

    if response.status >= 400:
        # Docker puts the reason in {"message": "..."}
        try:
            message = json.loads(data)["message"]
        except (ValueError, KeyError, TypeError):
            message = data.decode(errors="replace") or response.reason
        raise RenderError(f"Docker returned [{response.status}] for [{method} {path}]: {message}")
    return json.loads(data) if data else None


def list_network_names(socket_path: str) -> set[str]:
    # A list of network objects: [{"Name": "bridge", "Id": ..., ...}, ...]
    return {network["Name"] for network in docker_request(socket_path, "GET", "/networks") if network.get("Name")}


def parse_engine_version(version: str) -> tuple[int, int, int] | None:
    # Engine versions look like "29.4.1", pre-releases add a suffix, eg "29.5.0-rc.1"
    parts = version.split("-")[0].split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        return None
    return int(parts[0]), int(parts[1]), int(parts[2])


def get_engine_version(socket_path: str) -> tuple[int, int, int] | None:
    return parse_engine_version(docker_request(socket_path, "GET", "/version").get("Version", ""))


class DockerClient:
    def __init__(self, render_instance: "Render"):
        self._render_instance = render_instance
        self._network_names: set[str] = set()
        self._engine_version: tuple[int, int, int] | None = None
        self._auto_fetch()

    def _auto_fetch(self):
        try:
            self._network_names = list_network_names(DOCKER_SOCKET)
            self._engine_version = get_engine_version(DOCKER_SOCKET)
        except Exception as e:
            # Outside TrueNAS (CI, tests, local renders) Docker is optional
            if is_truenas_system():
                raise RenderError(f"Could not fetch info from Docker: {e}") from e

    def network_exists(self, network_name: str) -> bool:
        return network_name in self._network_names

    def ipv6_respects_gw_priority(self) -> bool:
        # An unknown version (no Docker, unparsable version) is treated as affected
        return self._engine_version is not None and self._engine_version >= IPV6_GW_PRIORITY_FIX_VERSION
