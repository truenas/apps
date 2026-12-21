from http.server import BaseHTTPRequestHandler
import json
import os
import shutil
import socketserver
import tempfile
import threading

from base import docker_client
from base.docker_client import DockerClient, docker_request, list_network_names, parse_engine_version
from base.error import RenderError
import pytest

NETWORKS = [{"Name": "bridge"}, {"Name": "ix-internal-app_default"}, {"Name": ""}]
VERSION = {"Version": "29.4.1"}


class UnixHTTPServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def make_handler(status, body, routes):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.server.paths.append(self.path)  # type: ignore[attr-defined]
            # A route answers its own path, everything else gets the default body
            payload = routes.get(self.path, body)
            # bytes are sent as they are, anything else as JSON
            data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        # Keep the test output clean
        def log_message(self, format, *args):
            pass

    return Handler


@pytest.fixture
def fake_docker():
    # A short path, macOS limits unix socket paths to 104 characters
    tmp_dir = tempfile.mkdtemp(dir="/tmp")
    servers = []

    def start(status=200, body=NETWORKS, routes=None):
        path = os.path.join(tmp_dir, f"docker{len(servers)}.sock")
        server = UnixHTTPServer(path, make_handler(status, body, routes or {"/version": VERSION}))
        server.paths = []  # type: ignore[attr-defined]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return path, server

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()
    shutil.rmtree(tmp_dir)


def test_list_network_names(fake_docker):
    path, server = fake_docker()
    assert list_network_names(path) == {"bridge", "ix-internal-app_default"}
    assert server.paths == ["/networks"]


def test_docker_request_returns_json(fake_docker):
    path, server = fake_docker(routes={"/version": {"Version": "28.0.0"}})
    assert docker_request(path, "GET", "/version") == {"Version": "28.0.0"}
    assert server.paths == ["/version"]


def test_docker_request_empty_response(fake_docker):
    path, _ = fake_docker(204, b"")
    assert docker_request(path, "GET", "/_ping") is None


def test_docker_request_error_message(fake_docker):
    path, _ = fake_docker(500, {"message": "daemon is broken"})
    with pytest.raises(RenderError, match=r"^Docker returned \[500\] for \[GET /networks\]: daemon is broken$"):
        list_network_names(path)


def test_docker_request_error_without_json(fake_docker):
    path, _ = fake_docker(404, b"page not found")
    with pytest.raises(RenderError, match=r"^Docker returned \[404\] for \[GET /networks\]: page not found$"):
        list_network_names(path)


def test_client_fetches_networks(fake_docker, monkeypatch, render):
    path, _ = fake_docker()
    monkeypatch.setattr(docker_client, "DOCKER_SOCKET", path)
    client = DockerClient(render)
    assert client.network_exists("ix-internal-app_default")
    assert not client.network_exists("missing")


@pytest.mark.parametrize(
    "version, expected",
    [
        ("29.4.1", (29, 4, 1)),
        ("29.10.0", (29, 10, 0)),
        ("29.5.0-rc.1", (29, 5, 0)),
        ("dev", None),
        ("", None),
    ],
)
def test_parse_engine_version(version, expected):
    assert parse_engine_version(version) == expected


@pytest.mark.parametrize(
    "version, expected",
    [
        ("29.4.1", True),
        ("29.9.2", True),
        ("30.0.0", True),
        ("29.4.0", False),
        ("28.5.2", False),
        ("dev", False),
    ],
)
def test_client_ipv6_respects_gw_priority(fake_docker, monkeypatch, render, version, expected):
    path, server = fake_docker(routes={"/version": {"Version": version}})
    monkeypatch.setattr(docker_client, "DOCKER_SOCKET", path)
    assert DockerClient(render).ipv6_respects_gw_priority() is expected
    assert server.paths == ["/networks", "/version"]


def test_client_without_docker_outside_truenas(monkeypatch, render):
    monkeypatch.setattr(docker_client, "DOCKER_SOCKET", "/nonexistent/docker.sock")
    monkeypatch.setattr(docker_client, "is_truenas_system", lambda: False)
    client = DockerClient(render)
    assert not client.network_exists("bridge")
    assert not client.ipv6_respects_gw_priority()


def test_client_without_docker_on_truenas(monkeypatch, render):
    monkeypatch.setattr(docker_client, "DOCKER_SOCKET", "/nonexistent/docker.sock")
    monkeypatch.setattr(docker_client, "is_truenas_system", lambda: True)
    with pytest.raises(RenderError, match=r"Could not fetch info from Docker: .*No such file or directory"):
        DockerClient(render)
