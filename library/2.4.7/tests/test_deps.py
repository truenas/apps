import json
from xml.etree import ElementTree

from base.error import RenderError
from base.render import Render
import pytest


@pytest.fixture
def mock_values():
    return {
        "images": {
            "test_image": {
                "repository": "nginx",
                "tag": "latest",
            },
            "container_utils_image": {
                "repository": "ixsystems/container-utils",
                "tag": "1.0.0",
            },
            "postgres_upgrade_image": {
                "repository": "ixsystems/postgres-upgrade",
                "tag": "1.0.0",
            },
            "mongo_upgrade_image": {
                "repository": "ghcr.io/truenas/containers/mongo-upgrade",
                "tag": "1.0.0",
            },
        },
    }


def _volume():
    return {"type": "volume", "volume_config": {"volume_name": "test_volume", "auto_permissions": True}}


@pytest.mark.parametrize(
    "dep, config, match",
    [
        pytest.param(
            "redis",
            {"data": _volume()},
            r"Expected \[password\] to be set for redis",
            id="add_redis_missing_config",
        ),
        pytest.param(
            "mariadb",
            {"user": "test_user", "password": "test_password", "database": "test_database"},
            r"Expected \[data\] to be set for mariadb",
            id="add_mariadb_missing_config",
        ),
    ],
)
def test_add_dep_missing_config(render, dep, config, match):
    perms_container = render.deps.perms("perms_container")
    with pytest.raises(RenderError, match=match):
        getattr(render.deps, dep)(f"{dep}_container", config, perms_container)


# image is the key in values.images the dependency uses when image_selector is not set
@pytest.mark.parametrize(
    "dep, image, repo, config, takes_perms",
    [
        ("redis", "redis_image", "valkey/valkey", {"password": "pass"}, True),
        ("mariadb", "mariadb_image", "mariadb", {"user": "user", "password": "pass", "database": "db"}, True),
        ("meilisearch", "meilisearch_image", "getmeili/meilisearch", {"master_key": "key"}, True),
        ("elasticsearch", "elastic_search_image", "elasticsearch", {"password": "pass", "node_name": "node"}, True),
        ("solr", "solr_image", "solr", {"core": "core"}, True),
        ("chromadb", "chromadb_image", "ghcr.io/chroma-core/chroma", {}, True),
        ("tika", "tika_image", "apache/tika", {}, False),
        ("gotenberg", "gotenberg_image", "gotenberg/gotenberg", {}, False),
        ("memcached", "memcached_image", "memcached", {}, False),
        ("guacd", "guacd_image", "guacamole/guacd", {}, False),
        (
            "cron",
            "cron_image",
            "ghcr.io/truenas/containers/cron",
            {"tasks": [{"schedule": "* * * * *", "command": "true"}]},
            False,
        ),
    ],
)
def test_add_dep_default_image(mock_values, dep, image, repo, config, takes_perms):
    mock_values["images"][image] = {"repository": repo, "tag": "1.0.0"}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    if takes_perms:
        args = [{**config, "data": _volume()}, render.deps.perms("perms_container")]
    else:
        args = [config]
    getattr(render.deps, dep)("dep_container", *args)
    output = render.render()
    assert output["services"]["dep_container"]["image"] == f"{repo}:1.0.0"


DB_CONFIG = {"user": "user", "password": "pass", "database": "db"}


@pytest.mark.parametrize(
    "dep, repo, tag, config, takes_perms",
    [
        ("postgres", "postgres", "18.0-trixie", DB_CONFIG, True),
        ("mongodb", "mongo", "8.3.18", DB_CONFIG, True),
        ("rabbitmq", "rabbitmq", "4.4.2", {"user": "user", "password": "pass"}, True),
        ("mariadb", "mariadb", "1.0.0", DB_CONFIG, True),
        ("redis", "valkey/valkey", "1.0.0", {"password": "pass"}, True),
        ("meilisearch", "getmeili/meilisearch", "1.0.0", {"master_key": "key"}, True),
        ("elasticsearch", "elasticsearch", "1.0.0", {"password": "pass", "node_name": "node"}, True),
        ("solr", "solr", "1.0.0", {"core": "core"}, True),
        ("chromadb", "ghcr.io/chroma-core/chroma", "1.0.0", {}, True),
        ("tika", "apache/tika", "1.0.0", {}, False),
        ("gotenberg", "gotenberg/gotenberg", "1.0.0", {}, False),
        ("memcached", "memcached", "1.0.0", {}, False),
        ("guacd", "guacamole/guacd", "1.0.0", {}, False),
        (
            "cron",
            "ghcr.io/truenas/containers/cron",
            "1.0.0",
            {"tasks": [{"schedule": "* * * * *", "command": "true"}]},
            False,
        ),
    ],
)
def test_add_dep_additional_envs(mock_values, dep, repo, tag, config, takes_perms):
    mock_values["images"]["dep_image"] = {"repository": repo, "tag": tag}
    render = Render(mock_values)
    config = {**config, "image_selector": "dep_image", "additional_envs": [{"name": "USER_ENV", "value": "value"}]}
    args = [{**config, "data": _volume()}, render.deps.perms("perms_container")] if takes_perms else [config]
    getattr(render.deps, dep)("dep_container", *args)
    services = render.render()["services"]
    assert services["dep_container"]["environment"]["USER_ENV"] == "value"
    # The upgrade containers of the databases don't get them
    assert [name for name, s in services.items() if "USER_ENV" in s.get("environment", {})] == ["dep_container"]


@pytest.mark.parametrize("name", ["API_PORT", "APP_ENV"])
def test_add_dep_additional_envs_cannot_override(mock_values, name):
    mock_values["images"]["gotenberg_image"] = {"repository": "gotenberg/gotenberg", "tag": "8.40.0"}
    render = Render(mock_values)
    gotenberg = render.deps.gotenberg("gotenberg_container", {"additional_envs": [{"name": name, "value": "value"}]})
    # The app adds its own after the lib has added the user's
    gotenberg.environment.add_env("APP_ENV", "app")
    with pytest.raises(RenderError, match=rf"\[{name}\] is already defined from the application developer"):
        render.render()


# name is how the dependency calls itself in the error
@pytest.mark.parametrize(
    "dep, tag, config, takes_perms, name",
    [
        pytest.param(
            "redis",
            "latest",
            {"password": "test&password@", "data": _volume()},
            True,
            "redis",
            id="add_redis_unsupported_repo",
        ),
        pytest.param(
            "mariadb",
            "latest",
            {"user": "test_user", "password": "test_password", "database": "test_database", "data": _volume()},
            True,
            "mariadb",
            id="add_mariadb_unsupported_repo",
        ),
        pytest.param(
            "mongodb",
            "7",
            {"user": "test_user", "password": "test_@password", "database": "test_database", "data": _volume()},
            True,
            "mongodb",
            id="add_mongodb_unsupported_repo",
        ),
        pytest.param(
            "meilisearch",
            "7",
            {"master_key": "test_master_key", "data": _volume()},
            True,
            "meilisearch",
            id="add_meilisearch_unsupported_repo",
        ),
        pytest.param(
            "elasticsearch",
            "7",
            {"password": "test_password", "node_name": "some_test_node", "data": _volume()},
            True,
            "elasticsearch",
            id="add_elasticsearch_unsupported_repo",
        ),
        pytest.param(
            "solr",
            "7",
            {"core": "test_core", "data": _volume()},
            True,
            "solr",
            id="add_solr_unsupported_repo",
        ),
        pytest.param(
            "postgres",
            "16.6-bookworm",
            {"user": "test_user", "password": "test_@password", "database": "test_database", "data": _volume()},
            True,
            "postgres",
            id="add_postgres_unsupported_repo",
        ),
        pytest.param("chromadb", "7", {"data": _volume()}, True, "chromadb", id="add_chromadb_unsupported_repo"),
        pytest.param("tika", "7", {}, False, "tika", id="add_tika_unsupported_repo"),
        pytest.param("gotenberg", "7", {}, False, "gotenberg", id="add_gotenberg_unsupported_repo"),
        pytest.param("memcached", "7", {}, False, "memcached", id="add_memcached_unsupported_repo"),
    ],
)
def test_add_dep_unsupported_repo(mock_values, dep, tag, config, takes_perms, name):
    mock_values["images"]["dep_image"] = {"repository": "unsupported_repo", "tag": tag}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    config = {**config, "image_selector": "dep_image"}
    perms_args = [render.deps.perms("perms_container")] if takes_perms else []
    with pytest.raises(RenderError, match=rf"Unsupported repo \[unsupported_repo\] for {name}\."):
        getattr(render.deps, dep)(f"{dep}_container", config, *perms_args)


def test_add_dep_duplicate_name(mock_values):
    mock_values["images"]["tika_image"] = {"repository": "apache/tika", "tag": "3.2.3.0-full"}
    render = Render(mock_values)
    render.add_container("test_container", "test_image")
    with pytest.raises(RenderError, match=r"Container test_container already exists"):
        render.deps.tika("test_container", {})


def test_dep_is_a_container(mock_values):
    mock_values["images"]["tika_image"] = {"repository": "apache/tika", "tag": "3.2.3.0-full"}
    render = Render(mock_values)
    tika = render.deps.tika("tika_container", {})
    tika.add_network(render.networks.create_internal("test-net"))
    tika.environment.add_env("SOME_ENV", "value")
    output = render.render()
    assert output["services"]["tika_container"]["environment"]["SOME_ENV"] == "value"
    assert list(output["services"]["tika_container"]["networks"]) == ["ix-internal-app-name-test-net"]


def test_postgres_without_upgrade_container_dependency(mock_values):
    mock_values["images"]["pg_image"] = {"repository": "timescale/timescaledb", "tag": "2.24.0-pg18"}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    pg = render.deps.postgres(
        "pg_container",
        {
            "image_selector": "pg_image",
            "user": "test_user",
            "password": "test_password",
            "database": "test_database",
            "data": _volume(),
        },
        render.deps.perms("perms_container"),
    )
    pg.depends.add_dependency("test_container", "service_started")
    output = render.render()
    assert "pg_container_upgrade" not in output["services"]
    assert output["services"]["pg_container"]["depends_on"] == {"test_container": {"condition": "service_started"}}


@pytest.mark.parametrize("key", ["image_selector", "user", "password", "database", "data"])
def test_add_postgres_missing_config(render, key):
    config = {
        "image_selector": "test_image",
        "user": "test_user",
        "password": "test_password",
        "database": "test_database",
        "data": _volume(),
    }
    config.pop(key)
    perms_container = render.deps.perms("perms_container")
    with pytest.raises(RenderError, match=rf"Expected \[{key}\] to be set for postgres"):
        render.deps.postgres("pg_container", config, perms_container)


def test_add_postgres(mock_values):
    mock_values["images"]["pg_image"] = {
        "repository": "postgres",
        "tag": "16.6-bookworm",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    p = render.deps.postgres(
        "pg_container",
        {
            "image_selector": "pg_image",
            "user": "test_user",
            "password": "test_@password",
            "database": "test_database",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
            "port": 5000,
        },
        perms_container,
    )
    if perms_container.has_actions():
        perms_container.activate()
        p.depends.add_dependency("perms_container", "service_completed_successfully")
    output = render.render()
    assert (
        p.get_url("postgres") == "postgres://test_user:test_%40password@pg_container:5000/test_database?sslmode=disable"
    )
    creds_addr_db = "test_user:test_%40password@pg_container:5000/test_database"
    assert p.get_url("postgresql_psycopg") == f"postgresql+psycopg://{creds_addr_db}?sslmode=disable"
    assert p.get_url("postgresql_psycopg2") == f"postgresql+psycopg2://{creds_addr_db}?sslmode=disable"
    assert p.get_url("postgresql_asyncpg") == f"postgresql+asyncpg://{creds_addr_db}"
    assert "devices" not in output["services"]["pg_container"]
    assert "reservations" not in output["services"]["pg_container"]["deploy"]["resources"]
    assert output["services"]["pg_container"]["stop_grace_period"] == "60s"
    assert output["services"]["pg_container"]["image"] == "postgres:16.6-bookworm"
    assert output["services"]["pg_container"]["user"] == "999:999"
    assert output["services"]["pg_container"]["deploy"]["resources"]["limits"]["cpus"] == "2.0"
    assert output["services"]["pg_container"]["deploy"]["resources"]["limits"]["memory"] == "4096M"
    assert output["services"]["pg_container"]["healthcheck"] == {
        "test": [
            "CMD",
            "/usr/lib/postgresql/16/bin/pg_isready",
            "-h",
            "127.0.0.1",
            "-p",
            "5000",
            "-U",
            "test_user",
            "-d",
            "test_database",
        ],
        "interval": "30s",
        "timeout": "5s",
        "retries": 5,
        "start_period": "15s",
        "start_interval": "2s",
    }
    assert output["services"]["pg_container"]["volumes"] == [
        {
            "type": "volume",
            "source": "test_volume",
            "target": "/var/lib/postgresql",
            "read_only": False,
            "volume": {"nocopy": False},
        }
    ]
    assert output["services"]["pg_container"]["environment"] == {
        "TZ": "Etc/UTC",
        "UMASK": "002",
        "UMASK_SET": "002",
        "NVIDIA_VISIBLE_DEVICES": "void",
        "POSTGRES_USER": "test_user",
        "POSTGRES_PASSWORD": "test_@password",
        "POSTGRES_DB": "test_database",
        "PGPORT": "5000",
        "PGDATA": "/var/lib/postgresql/16/docker",
    }
    assert output["services"]["pg_container"]["depends_on"] == {
        "perms_container": {"condition": "service_completed_successfully"},
        "pg_container_upgrade": {"condition": "service_completed_successfully"},
    }
    assert output["services"]["perms_container"]["restart"] == "on-failure:1"


def test_postgres_url_encodes_special_chars(mock_values):
    mock_values["images"]["pg_image"] = {"repository": "postgres", "tag": "16.6-bookworm"}
    render = Render(mock_values)
    perms_container = render.deps.perms("perms_container")
    p = render.deps.postgres(
        "pg_container",
        {
            "image_selector": "pg_image",
            "user": "test user",
            "password": "p@ss w+rd/?#:%",
            "database": "test_database",
            "data": {"type": "volume", "volume_config": {"volume_name": "test_volume"}},
        },
        perms_container,
    )
    creds_addr_db = "test%20user:p%40ss%20w%2Brd%2F%3F%23%3A%25@pg_container:5432/test_database"
    assert p.get_url("postgresql") == f"postgresql://{creds_addr_db}?sslmode=disable"
    assert p.get_url("postgresql_psycopg") == f"postgresql+psycopg://{creds_addr_db}?sslmode=disable"
    assert p.get_url("postgresql_asyncpg") == f"postgresql+asyncpg://{creds_addr_db}"


def test_add_postgres_options(mock_values):
    mock_values["images"]["pg_image"] = {
        "repository": "postgres",
        "tag": "16.6-bookworm",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    render.deps.postgres(
        "pg_container",
        {
            "image_selector": "pg_image",
            "user": "test_user",
            "password": "test_@password",
            "database": "test_database",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
            "additional_options": {
                "maintenance_work_mem": "1024MB",
                "work_mem": "16MB",
            },
        },
        perms_container,
    )

    output = render.render()
    assert output["services"]["pg_container"]["command"] == [
        "-c",
        "max_connections=100",
        "-c",
        "maintenance_work_mem=1024MB",
        "-c",
        "work_mem=16MB",
    ]


def test_add_postgres_max_connections(mock_values):
    mock_values["images"]["pg_image"] = {
        "repository": "postgres",
        "tag": "16.6-bookworm",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    p = render.deps.postgres(
        "pg_container",
        {
            "image_selector": "pg_image",
            "user": "test_user",
            "password": "test_@password",
            "database": "test_database",
            "max_connections": 250,
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )

    output = render.render()
    assert p.get_max_connections() == 250
    assert output["services"]["pg_container"]["command"] == [
        "-c",
        "max_connections=250",
    ]


def test_add_postgres_default_max_connections(mock_values):
    mock_values["images"]["pg_image"] = {
        "repository": "postgres",
        "tag": "16.6-bookworm",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    p = render.deps.postgres(
        "pg_container",
        {
            "image_selector": "pg_image",
            "user": "test_user",
            "password": "test_@password",
            "database": "test_database",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )

    output = render.render()
    assert p.get_max_connections() == 100
    assert output["services"]["pg_container"]["command"] == [
        "-c",
        "max_connections=100",
    ]


@pytest.mark.parametrize("config, expected", [({}, "256M"), ({"shm_size_mb": 1024}, "1024M")])
def test_add_postgres_shm_size(mock_values, config, expected):
    mock_values["images"]["pg_image"] = {
        "repository": "postgres",
        "tag": "16.6-bookworm",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    render.deps.postgres(
        "pg_container",
        {
            "image_selector": "pg_image",
            "user": "test_user",
            "password": "test_@password",
            "database": "test_database",
            "data": _volume(),
            **config,
        },
        perms_container,
    )
    output = render.render()
    assert output["services"]["pg_container"]["shm_size"] == expected
    assert "shm_size" not in output["services"]["pg_container_upgrade"]


def test_add_postgres_invalid_max_connections(mock_values):
    mock_values["images"]["pg_image"] = {
        "repository": "postgres",
        "tag": "16.6-bookworm",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    with pytest.raises(RenderError, match=r"Expected \[max_connections\] to be greater than 0, got \[-1\]"):
        render.deps.postgres(
            "pg_container",
            {
                "image_selector": "pg_image",
                "user": "test_user",
                "password": "test_@password",
                "database": "test_database",
                "max_connections": -1,
                "data": {
                    "type": "volume",
                    "volume_config": {
                        "volume_name": "test_volume",
                        "auto_permissions": True,
                    },
                },
            },
            perms_container,
        )


def test_add_postgres_max_connections_in_additional_options(mock_values):
    mock_values["images"]["pg_image"] = {
        "repository": "postgres",
        "tag": "16.6-bookworm",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    with pytest.raises(
        RenderError, match=r"Use the \[max_connections\] key instead of setting it in \[additional_options\]"
    ):
        render.deps.postgres(
            "pg_container",
            {
                "image_selector": "pg_image",
                "user": "test_user",
                "password": "test_@password",
                "database": "test_database",
                "data": {
                    "type": "volume",
                    "volume_config": {
                        "volume_name": "test_volume",
                        "auto_permissions": True,
                    },
                },
                "additional_options": {"max_connections": "200"},
            },
            perms_container,
        )


@pytest.mark.parametrize(
    "password, match",
    [
        pytest.param("test password", r"\[ \]", id="space"),
        pytest.param("test'password", r"\[\'\]", id="single_quote"),
        pytest.param("test#password", r"\[#\]", id="hash"),
        pytest.param("test\npassword", r"\[\\n\]", id="newline"),
        pytest.param("test\rpassword", r"\[\\r\]", id="carriage_return"),
    ],
)
def test_add_redis_with_invalid_password(mock_values, password, match):
    mock_values["images"]["redis_image"] = {
        "repository": "valkey/valkey",
        "tag": "latest",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    with pytest.raises(RenderError, match=rf"Redis password cannot contain {match}"):
        render.deps.redis(
            "redis_container",
            {"password": password},
            perms_container,
        )


def test_add_redis_unsupported_redis_repo(mock_values):
    mock_values["images"]["redis_image"] = {"repository": "redis", "tag": "latest"}
    render = Render(mock_values)
    perms_container = render.deps.perms("perms_container")
    with pytest.raises(RenderError, match=r"Unsupported repo \[redis\] for redis\."):
        render.deps.redis("redis_container", {"password": "test"}, perms_container)


def test_add_redis_default_volume(mock_values):
    mock_values["images"]["redis_image"] = {"repository": "valkey/valkey", "tag": "latest"}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    render.deps.redis("redis_container", {"password": "test"}, perms_container)
    assert perms_container.has_actions()
    perms_container.activate()
    output = render.render()
    assert output["services"]["redis_container"]["volumes"] == [
        {
            "type": "volume",
            "source": "redis-data",
            "target": "/data",
            "read_only": False,
            "volume": {"nocopy": False},
        }
    ]
    assert json.loads(output["configs"]["permissions_actions_data"]["content"])[0]["is_temporary"] is True


def test_redis_append_only(mock_values):
    mock_values["images"]["redis_image"] = {"repository": "valkey/valkey", "tag": "latest"}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    config = {"password": "test", "data": _volume(), "append_only": True}
    render.deps.redis("redis_container", config, render.deps.perms("perms_container"))
    output = render.render()
    assert output["services"]["redis_container"]["command"] == [
        "sh",
        "-c",
        "exec valkey-server - <<EOF\nport 6379\nrequirepass '$$REDIS_PASSWORD'\nappendonly yes\nEOF",
    ]


@pytest.mark.parametrize("data", [{}, {"data": {"type": "temporary", "volume_config": {"volume_name": "redis_data"}}}])
def test_redis_append_only_with_temporary_data(mock_values, data):
    mock_values["images"]["redis_image"] = {"repository": "valkey/valkey", "tag": "latest"}
    render = Render(mock_values)
    config = {"password": "test", "append_only": True, **data}
    with pytest.raises(RenderError, match=r"Expected \[data\] to not be temporary when \[append_only\] is set"):
        render.deps.redis("redis_container", config, render.deps.perms("perms_container"))


def test_redis_dotnet_url(mock_values):
    mock_values["images"]["redis_image"] = {"repository": "valkey/valkey", "tag": "latest"}
    render = Render(mock_values)
    perms_container = render.deps.perms("perms_container")
    r = render.deps.redis("redis_container", {"password": "test&pass=word@"}, perms_container)
    assert r.get_url("dotnet_redis") == "redis_container:6379,password=test&pass=word@,abortConnect=false"


def test_redis_dotnet_url_with_comma_in_password(mock_values):
    mock_values["images"]["redis_image"] = {"repository": "valkey/valkey", "tag": "latest"}
    render = Render(mock_values)
    perms_container = render.deps.perms("perms_container")
    r = render.deps.redis("redis_container", {"password": "test,password"}, perms_container)
    # The comma is fine for the regular url
    assert r.get_url("redis") == "redis://default:test%2Cpassword@redis_container:6379"
    with pytest.raises(RenderError, match=r"Password cannot contain \[,\] for Dotnet Redis Password"):
        r.get_url("dotnet_redis")


def test_redis_url_with_db(mock_values):
    mock_values["images"]["redis_image"] = {"repository": "valkey/valkey", "tag": "latest"}
    render = Render(mock_values)
    perms_container = render.deps.perms("perms_container")
    r = render.deps.redis("redis_container", {"password": "pass"}, perms_container)
    assert r.get_url("redis", db=0) == "redis://default:pass@redis_container:6379/0"
    assert r.get_url("redis", db=15) == "redis://default:pass@redis_container:6379/15"
    assert r.get_url("dotnet_redis", db=2) == "redis_container:6379,password=pass,abortConnect=false,defaultDatabase=2"


@pytest.mark.parametrize("db", [-1, 16, "1", True])
def test_redis_url_with_invalid_db(mock_values, db):
    mock_values["images"]["redis_image"] = {"repository": "valkey/valkey", "tag": "latest"}
    render = Render(mock_values)
    perms_container = render.deps.perms("perms_container")
    r = render.deps.redis("redis_container", {"password": "pass"}, perms_container)
    with pytest.raises(RenderError, match=r"Expected \[db\] to be an integer between 0 and 15"):
        r.get_url("redis", db=db)


def test_add_redis(mock_values):
    mock_values["images"]["redis_image"] = {
        "repository": "valkey/valkey",
        "tag": "latest",
    }
    mock_values["run_as"] = {"user": 0, "group": 0}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    r = render.deps.redis(
        "redis_container",
        {
            "password": "test&password@",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    c1.environment.add_env("REDIS_URL", r.get_url("redis"))
    if perms_container.has_actions():
        perms_container.activate()
        r.depends.add_dependency("perms_container", "service_completed_successfully")
    output = render.render()
    assert "devices" not in output["services"]["redis_container"]
    assert "reservations" not in output["services"]["redis_container"]["deploy"]["resources"]
    assert (
        output["services"]["test_container"]["environment"]["REDIS_URL"]
        == "redis://default:test%26password%40@redis_container:6379"
    )
    assert output["services"]["redis_container"]["stop_grace_period"] == "60s"
    assert output["services"]["redis_container"]["image"] == "valkey/valkey:latest"
    assert output["services"]["redis_container"]["user"] == "568:568"
    assert output["services"]["redis_container"]["deploy"]["resources"]["limits"]["cpus"] == "2.0"
    assert output["services"]["redis_container"]["deploy"]["resources"]["limits"]["memory"] == "4096M"
    assert output["services"]["redis_container"]["healthcheck"] == {
        "test": [
            "CMD",
            "redis-cli",
            "-h",
            "127.0.0.1",
            "-p",
            "6379",
            "ping",
        ],
        "interval": "30s",
        "timeout": "5s",
        "retries": 5,
        "start_period": "15s",
        "start_interval": "2s",
    }
    assert output["services"]["redis_container"]["volumes"] == [
        {
            "type": "volume",
            "source": "test_volume",
            "target": "/data",
            "read_only": False,
            "volume": {"nocopy": False},
        }
    ]
    assert output["services"]["redis_container"]["environment"] == {
        "TZ": "Etc/UTC",
        "UMASK": "002",
        "UMASK_SET": "002",
        "NVIDIA_VISIBLE_DEVICES": "void",
        "REDIS_PASSWORD": "test&password@",
        "REDISCLI_AUTH": "test&password@",
    }
    # The password is read from the env by the shell, so it is in no process arguments.
    # $$ is compose's escape for a literal $
    assert output["services"]["redis_container"]["command"] == [
        "sh",
        "-c",
        "exec valkey-server - <<EOF\nport 6379\nrequirepass '$$REDIS_PASSWORD'\nEOF",
    ]
    assert "test&password@" not in str(output["services"]["redis_container"]["command"])
    assert output["services"]["redis_container"]["depends_on"] == {
        "perms_container": {"condition": "service_completed_successfully"}
    }


def test_add_redis_ghcr_valkey(mock_values):
    mock_values["images"]["redis_image"] = {
        "repository": "ghcr.io/valkey-io/valkey",
        "tag": "latest",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    render.deps.redis(
        "redis_container",
        {
            "password": "test_password",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    output = render.render()
    assert output["services"]["redis_container"]["image"] == "ghcr.io/valkey-io/valkey:latest"


def test_add_mariadb(mock_values):
    mock_values["images"]["mariadb_image"] = {
        "repository": "mariadb",
        "tag": "latest",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    m = render.deps.mariadb(
        "mariadb_container",
        {
            "user": "test_user",
            "password": "test_password",
            "database": "test_database",
            "port": 3307,
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    if perms_container.has_actions():
        perms_container.activate()
        m.depends.add_dependency("perms_container", "service_completed_successfully")
    output = render.render()
    assert m.get_url("mysql") == "mysql://test_user:test_password@mariadb_container:3307/test_database"
    assert m.get_url("jdbc") == "jdbc:mariadb://mariadb_container:3307/test_database"
    assert "devices" not in output["services"]["mariadb_container"]
    assert "reservations" not in output["services"]["mariadb_container"]["deploy"]["resources"]
    assert output["services"]["mariadb_container"]["stop_grace_period"] == "60s"
    assert output["services"]["mariadb_container"]["image"] == "mariadb:latest"
    assert output["services"]["mariadb_container"]["user"] == "999:999"
    assert output["services"]["mariadb_container"]["deploy"]["resources"]["limits"]["cpus"] == "2.0"
    assert output["services"]["mariadb_container"]["deploy"]["resources"]["limits"]["memory"] == "4096M"
    assert output["services"]["mariadb_container"]["healthcheck"] == {
        "test": ["CMD", "mariadb-admin", "--user=root", "--host=127.0.0.1", "--port=3307", "ping"],
        "interval": "30s",
        "timeout": "5s",
        "retries": 5,
        "start_period": "15s",
        "start_interval": "2s",
    }
    assert output["services"]["mariadb_container"]["volumes"] == [
        {
            "type": "volume",
            "source": "test_volume",
            "target": "/var/lib/mysql",
            "read_only": False,
            "volume": {"nocopy": False},
        }
    ]
    assert output["services"]["mariadb_container"]["environment"] == {
        "TZ": "Etc/UTC",
        "UMASK": "002",
        "UMASK_SET": "002",
        "NVIDIA_VISIBLE_DEVICES": "void",
        "MARIADB_USER": "test_user",
        "MARIADB_PASSWORD": "test_password",
        "MARIADB_ROOT_PASSWORD": "test_password",
        "MYSQL_PWD": "test_password",
        "MARIADB_DATABASE": "test_database",
        "MARIADB_AUTO_UPGRADE": "true",
    }
    assert output["services"]["mariadb_container"]["depends_on"] == {
        "perms_container": {"condition": "service_completed_successfully"}
    }


def test_add_perms_container(mock_values):
    mock_values["ix_volumes"] = {
        "test_dataset1": "/mnt/test/1",
        "test_dataset2": "/mnt/test/2",
        "test_dataset3": "/mnt/test/3",
    }
    mock_values["images"]["postgres_image"] = {
        "repository": "postgres",
        "tag": "17.7-bookworm",
    }
    mock_values["images"]["redis_image"] = {
        "repository": "valkey/valkey",
        "tag": "latest",
    }
    mock_values["images"]["mariadb_image"] = {
        "repository": "mariadb",
        "tag": "latest",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()

    # fmt: off
    volume_perms = {"type": "volume", "volume_config": {"volume_name": "test_volume", "auto_permissions": True}}
    volume_no_perms = {"type": "volume", "volume_config": {"volume_name": "test_volume"}}
    host_path_perms = {"type": "host_path", "host_path_config": {"path": "/mnt/test", "auto_permissions": True}}
    host_path_no_perms = {"type": "host_path", "host_path_config": {"path": "/mnt/test"}}
    host_path_acl_perms = {"type": "host_path", "host_path_config": {"acl": {"path": "/mnt/test"}, "acl_enable": True, "auto_permissions": True}} # noqa
    ix_volume_no_perms = {"type": "ix_volume", "ix_volume_config": {"dataset_name": "test_dataset1"}}
    ix_volume_perms = {"type": "ix_volume", "ix_volume_config": {"dataset_name": "test_dataset2", "auto_permissions": True}} # noqa
    ix_volume_acl_perms = {"type": "ix_volume", "ix_volume_config": {"dataset_name": "test_dataset3", "acl_enable": True, "auto_permissions": True}} # noqa
    temp_volume = {"type": "temporary", "volume_config": {"volume_name": "test_temp_volume"}}
    read_only_volume = {"type": "volume", "read_only": True, "volume_config": {"volume_name": "test_read_only_volume", "auto_permissions": True}} # noqa
    # fmt: on

    c1.add_storage("/some/path1", volume_perms)
    c1.add_storage("/some/path2", volume_no_perms)
    c1.add_storage("/some/path3", host_path_perms)
    c1.add_storage("/some/path4", host_path_no_perms)
    c1.add_storage("/some/path5", host_path_acl_perms)
    c1.add_storage("/some/path6", ix_volume_no_perms)
    c1.add_storage("/some/path7", ix_volume_perms)
    c1.add_storage("/some/path8", ix_volume_acl_perms)
    c1.add_storage("/some/path9", temp_volume)
    c1.add_storage("/some/path10", read_only_volume)

    perms_container = render.deps.perms("test_perms_container")
    perms_container.add_or_skip_action("data", volume_perms, {"uid": 1000, "gid": 1000, "mode": "check"})
    perms_container.add_or_skip_action("data2", volume_no_perms, {"uid": 1000, "gid": 1000, "mode": "check"})
    perms_container.add_or_skip_action("data3", host_path_perms, {"uid": 1000, "gid": 1000, "mode": "check"})
    perms_container.add_or_skip_action("data4", host_path_no_perms, {"uid": 1000, "gid": 1000, "mode": "check"})
    perms_container.add_or_skip_action(
        "data5",
        host_path_acl_perms,
        {"uid": 1000, "gid": 1000, "mode": "check"},
    )
    perms_container.add_or_skip_action("data6", ix_volume_no_perms, {"uid": 1000, "gid": 1000, "mode": "check"})
    perms_container.add_or_skip_action("data7", ix_volume_perms, {"uid": 1000, "gid": 1000, "mode": "check"})
    perms_container.add_or_skip_action(
        "data8",
        ix_volume_acl_perms,
        {"uid": 1000, "gid": 1000, "mode": "check"},
    )
    perms_container.add_or_skip_action("data9", temp_volume, {"uid": 1000, "gid": 1000, "mode": "check"})
    perms_container.add_or_skip_action("data10", read_only_volume, {"uid": 1000, "gid": 1000, "mode": "check"})
    postgres = render.deps.postgres(
        "postgres_container",
        {
            "image_selector": "postgres_image",
            "user": "test_user",
            "password": "test_password",
            "database": "test_database",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    redis = render.deps.redis(
        "redis_container",
        {
            "password": "test_password",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    mariadb = render.deps.mariadb(
        "mariadb_container",
        {
            "user": "test_user",
            "password": "test_password",
            "database": "test_database",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )

    if perms_container.has_actions():
        perms_container.activate()
        c1.depends.add_dependency("test_perms_container", "service_completed_successfully")
        postgres.depends.add_dependency("test_perms_container", "service_completed_successfully")
        redis.depends.add_dependency("test_perms_container", "service_completed_successfully")
        mariadb.depends.add_dependency("test_perms_container", "service_completed_successfully")
    output = render.render()
    assert output["services"]["test_perms_container"]["network_mode"] == "none"
    assert output["services"]["test_container"]["depends_on"] == {
        "test_perms_container": {"condition": "service_completed_successfully"}
    }
    # fmt: off
    content = [
        {"read_only": False, "mount_path": "/mnt/permission/data", "is_temporary": False, "identifier": "data", "recursive": False, "mode": "check", "uid": 1000, "gid": 1000, "chmod": None}, # noqa
        {"read_only": False, "mount_path": "/mnt/permission/data3", "is_temporary": False, "identifier": "data3", "recursive": False, "mode": "check", "uid": 1000, "gid": 1000, "chmod": None}, # noqa
        {"read_only": False, "mount_path": "/mnt/permission/data6", "is_temporary": False, "identifier": "data6", "recursive": False, "mode": "check", "uid": 1000, "gid": 1000, "chmod": None}, # noqa
        {"read_only": False, "mount_path": "/mnt/permission/data7", "is_temporary": False, "identifier": "data7", "recursive": False, "mode": "check", "uid": 1000, "gid": 1000, "chmod": None}, # noqa
        {"read_only": False, "mount_path": "/mnt/permission/data9", "is_temporary": True, "identifier": "data9", "recursive": True, "mode": "check", "uid": 1000, "gid": 1000, "chmod": None}, # noqa
        {"read_only": True, "mount_path": "/mnt/permission/data10", "is_temporary": False, "identifier": "data10", "recursive": False, "mode": "check", "uid": 1000, "gid": 1000, "chmod": None}, # noqa
        {"read_only": False, "mount_path": "/mnt/permission/postgres_container_postgres_data", "is_temporary": False, "identifier": "postgres_container_postgres_data", "recursive": False, "mode": "check", "uid": 999, "gid": 999, "chmod": None}, # noqa
        {"read_only": False, "mount_path": "/mnt/permission/redis_container_redis_data", "is_temporary": False, "identifier": "redis_container_redis_data", "recursive": False, "mode": "check", "uid": 568, "gid": 568, "chmod": None}, # noqa
        {"read_only": False, "mount_path": "/mnt/permission/mariadb_container_mariadb_data", "is_temporary": False, "identifier": "mariadb_container_mariadb_data", "recursive": False, "mode": "check", "uid": 999, "gid": 999, "chmod": None}, # noqa
    ]
    # fmt: on
    assert output["configs"]["permissions_actions_data"]["content"] == json.dumps(content)
    assert output["services"]["test_perms_container"]["entrypoint"] == [
        "python3",
        "/script/permissions.py",
    ]


def test_add_duplicate_perms_action(render, c1):
    vol_config = {
        "type": "volume",
        "volume_config": {
            "volume_name": "test_volume",
            "auto_permissions": True,
        },
    }
    c1.add_storage("/some/path", vol_config)
    perms_container = render.deps.perms("test_perms_container")
    perms_container.add_or_skip_action("data", vol_config, {"uid": 1000, "gid": 1000, "mode": "check"})
    with pytest.raises(RenderError, match=r"Action with id \[data\] already used for another permission action"):
        perms_container.add_or_skip_action("data", vol_config, {"uid": 1000, "gid": 1000, "mode": "check"})


def test_add_perm_action_without_auto_perms_enabled(render, c1):
    vol_config = {
        "type": "volume",
        "volume_config": {
            "volume_name": "test_volume",
            "auto_permissions": False,
        },
    }
    c1.add_storage("/some/path", vol_config)
    perms_container = render.deps.perms("test_perms_container")
    perms_container.add_or_skip_action("data", vol_config, {"uid": 1000, "gid": 1000, "mode": "check"})
    if perms_container.has_actions():
        perms_container.activate()
        c1.depends.add_dependency("test_perms_container", "service_completed_successfully")
    output = render.render()
    assert "configs" not in output
    assert "ix-test_perms_container" not in output["services"]
    assert "depends_on" not in output["services"]["test_container"]


def test_add_unsupported_postgres_version(mock_values):
    mock_values["images"]["pg_image"] = {"repository": "postgres", "tag": "99.0-bookworm"}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    with pytest.raises(RenderError, match=r"Postgres version \[99\] is not supported"):
        render.deps.postgres(
            "pg_container",
            {
                "image_selector": "pg_image",
                "user": "test_user",
                "password": "test_password",
                "database": "test_database",
                "data": {
                    "type": "volume",
                    "volume_config": {
                        "volume_name": "test_volume",
                        "auto_permissions": True,
                    },
                },
            },
            perms_container,
        )


def test_add_postgres_with_invalid_tag(mock_values):
    mock_values["images"]["pg_image"] = {
        "repository": "postgres",
        "tag": "latest",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    with pytest.raises(RenderError, match=r"Could not determine major version from tag \[latest\]"):
        render.deps.postgres(
            "pg_container",
            {
                "image_selector": "pg_image",
                "user": "test_user",
                "password": "test_password",
                "database": "test_database",
                "data": {
                    "type": "volume",
                    "volume_config": {
                        "volume_name": "test_volume",
                        "auto_permissions": True,
                    },
                },
            },
            perms_container,
        )


def test_postgres_with_upgrade_container(mock_values):
    mock_values["images"]["pg_image"] = {
        "repository": "postgres",
        "tag": "16.6-bookworm",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("test_perms_container")
    pg = render.deps.postgres(
        "postgres_container",
        {
            "image_selector": "pg_image",
            "user": "test_user",
            "password": "test_password",
            "database": "test_database",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    if perms_container.has_actions():
        perms_container.activate()
        pg.depends.add_dependency("test_perms_container", "service_completed_successfully")
    output = render.render()
    pg = output["services"]["postgres_container"]
    pgup = output["services"]["postgres_container_upgrade"]
    assert pg["volumes"] == pgup["volumes"]
    assert pg["user"] == pgup["user"]
    assert pgup["environment"]["TARGET_VERSION"] == "16"
    assert pgup["environment"]["PGDATA"] == "/var/lib/postgresql/16/docker"
    pgup_env = pgup["environment"]
    pgup_env.pop("TARGET_VERSION")
    assert pg["environment"] == pgup_env
    assert pg["depends_on"] == {
        "test_perms_container": {"condition": "service_completed_successfully"},
        "postgres_container_upgrade": {"condition": "service_completed_successfully"},
    }
    assert pgup["depends_on"] == {"test_perms_container": {"condition": "service_completed_successfully"}}
    assert pgup["restart"] == "on-failure:1"
    assert pgup["healthcheck"] == {"disable": True}
    assert pgup["image"] == "ixsystems/postgres-upgrade:1.0.0"
    assert pgup["entrypoint"] == ["/bin/bash", "-c", "/upgrade.sh"]


def test_postgres_version_with_digest_pin(mock_values):
    mock_values["images"]["pg_image"] = {
        "repository": "postgres",
        "tag": "17.7-bookworm@sha256:1234567890",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("test_perms_container")
    pg = render.deps.postgres(
        "postgres_container",
        {
            "image_selector": "pg_image",
            "user": "test_user",
            "password": "test_password",
            "database": "test_database",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    if perms_container.has_actions():
        perms_container.activate()
        pg.depends.add_dependency("test_perms_container", "service_completed_successfully")
    output = render.render()
    pgup = output["services"]["postgres_container_upgrade"]
    assert pgup["environment"]["TARGET_VERSION"] == "17"


@pytest.mark.parametrize(
    "repo, tag, binary",
    [
        ("postgres", "17.7-bookworm", "/usr/lib/postgresql/17/bin/pg_isready"),
        ("postgis/postgis", "18-3.6", "/usr/lib/postgresql/18/bin/pg_isready"),
        ("pgvector/pgvector", "0.8.1-pg16-trixie", "/usr/lib/postgresql/16/bin/pg_isready"),
        ("paradedb/paradedb", "v0.21.8-pg18", "/usr/lib/postgresql/18/bin/pg_isready"),
        ("ghcr.io/immich-app/postgres", "15-vectorchord0.4.3", "/usr/lib/postgresql/15/bin/pg_isready"),
        ("ghcr.io/oss-apps/postgres", "18.0-trixie", "/usr/lib/postgresql/18/bin/pg_isready"),
        ("timescale/timescaledb", "2.24.0-pg18", "pg_isready"),
        ("postgres", "19.0-trixie", "/usr/lib/postgresql/19/bin/pg_isready"),
        ("postgis/postgis", "19-3.7", "/usr/lib/postgresql/19/bin/pg_isready"),
        ("pgvector/pgvector", "1.0.0-pg19-trixie", "/usr/lib/postgresql/19/bin/pg_isready"),
        ("paradedb/paradedb", "0.28.4-pg19", "/usr/lib/postgresql/19/bin/pg_isready"),
        ("ghcr.io/immich-app/postgres", "19-vectorchord1.5.0", "/usr/lib/postgresql/19/bin/pg_isready"),
    ],
)
def test_postgres_healthcheck_binary(mock_values, repo, tag, binary):
    mock_values["images"]["pg_image"] = {"repository": repo, "tag": tag}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("test_perms_container")
    pg = render.deps.postgres(
        "postgres_container",
        {
            "image_selector": "pg_image",
            "user": "test_user",
            "password": "test_password",
            "database": "test_database",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    if perms_container.has_actions():
        perms_container.activate()
        pg.depends.add_dependency("test_perms_container", "service_completed_successfully")
    output = render.render()
    assert output["services"]["postgres_container"]["healthcheck"]["test"][1] == binary


def test_add_mongodb(mock_values):
    mock_values["images"]["mongodb_image"] = {
        "repository": "mongo",
        "tag": "9.0.9",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    m = render.deps.mongodb(
        "mongodb_container",
        {
            "image_selector": "mongodb_image",
            "user": "test_user",
            "password": "test_password",
            "database": "test_database",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    if perms_container.has_actions():
        perms_container.activate()
        m.depends.add_dependency("perms_container", "service_completed_successfully")
    output = render.render()
    assert (
        m.get_url("mongodb")
        == "mongodb://test_user:test_password@mongodb_container:27017/test_database?authSource=admin"
    )
    assert "devices" not in output["services"]["mongodb_container"]
    assert "reservations" not in output["services"]["mongodb_container"]["deploy"]["resources"]
    assert output["services"]["mongodb_container"]["stop_grace_period"] == "60s"
    assert output["services"]["mongodb_container"]["image"] == "mongo:9.0.9"
    assert output["services"]["mongodb_container"]["user"] == "568:568"
    assert output["services"]["mongodb_container"]["deploy"]["resources"]["limits"]["cpus"] == "2.0"
    assert output["services"]["mongodb_container"]["deploy"]["resources"]["limits"]["memory"] == "4096M"
    assert output["services"]["mongodb_container"]["healthcheck"] == {
        "test": [
            "CMD",
            "mongosh",
            "--host",
            "127.0.0.2",
            "--port",
            "27017",
            "test_database",
            "--eval",
            'db.adminCommand("ping")',
            "--quiet",
        ],
        "interval": "30s",
        "timeout": "5s",
        "retries": 5,
        "start_period": "15s",
        "start_interval": "2s",
    }
    assert output["services"]["mongodb_container"]["volumes"] == [
        {
            "type": "volume",
            "source": "test_volume",
            "target": "/data/db",
            "read_only": False,
            "volume": {"nocopy": False},
        }
    ]
    assert output["services"]["mongodb_container"]["environment"] == {
        "TZ": "Etc/UTC",
        "UMASK": "002",
        "UMASK_SET": "002",
        "NVIDIA_VISIBLE_DEVICES": "void",
        "MONGO_INITDB_ROOT_USERNAME": "test_user",
        "MONGO_INITDB_ROOT_PASSWORD": "test_password",
        "MONGO_INITDB_DATABASE": "test_database",
    }
    assert output["services"]["mongodb_container"]["depends_on"] == {
        "perms_container": {"condition": "service_completed_successfully"},
        "mongodb_container_upgrade": {"condition": "service_completed_successfully"},
    }


def _mongodb_config():
    return {
        "image_selector": "mongodb_image",
        "user": "test_user",
        "password": "test_password",
        "database": "test_database",
        "data": _volume(),
    }


@pytest.mark.parametrize("key", ["image_selector", "user", "password", "database", "data"])
def test_add_mongodb_missing_config(render, key):
    config = _mongodb_config()
    config.pop(key)
    perms_container = render.deps.perms("perms_container")
    with pytest.raises(RenderError, match=rf"Expected \[{key}\] to be set for mongodb"):
        render.deps.mongodb("mongodb_container", config, perms_container)


def test_mongodb_with_upgrade_container(mock_values):
    mock_values["run_as"] = {"user": 1000, "group": 1001}
    mock_values["images"]["mongodb_image"] = {"repository": "mongo", "tag": "9.0.9"}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("test_perms_container")
    mongo = render.deps.mongodb("mongodb_container", _mongodb_config(), perms_container)
    perms_container.activate()
    mongo.depends.add_dependency("test_perms_container", "service_completed_successfully")
    c1.depends.add_dependency("mongodb_container", "service_healthy")
    output = render.render()
    mongo = output["services"]["mongodb_container"]
    upg = output["services"]["mongodb_container_upgrade"]
    assert output["services"]["test_container"]["depends_on"] == {"mongodb_container": {"condition": "service_healthy"}}
    assert mongo["user"] == upg["user"] == "1000:1001"
    assert mongo["volumes"] == upg["volumes"]
    assert upg["environment"]["TARGET_VERSION"] == "9"
    assert "MONGO_INITDB_ROOT_PASSWORD" not in upg["environment"]
    assert upg["depends_on"] == {"test_perms_container": {"condition": "service_completed_successfully"}}
    assert upg["restart"] == "on-failure:1"
    assert upg["healthcheck"] == {"disable": True}
    assert upg["network_mode"] == "none"
    assert upg["image"] == "ghcr.io/truenas/containers/mongo-upgrade:1.0.0"
    assert upg["entrypoint"] == ["/bin/bash", "-c", "/upgrade.sh"]
    assert "REPLICA_SET" not in upg["environment"]
    assert "extra_hosts" not in upg
    assert "entrypoint" not in mongo
    assert "command" not in mongo
    assert "mongodb_container_init" not in output["services"]
    assert "mongodb-replica-set-init.js" not in output["configs"]


def test_mongodb_replica_set(mock_values):
    mock_values["run_as"] = {"user": 1000, "group": 1001}
    mock_values["images"]["mongodb_image"] = {"repository": "mongo", "tag": "9.0.9"}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    net = render.networks.create_internal("test-net")
    config = {**_mongodb_config(), "replica_set": True}
    m = render.deps.mongodb("mongodb_container", config, render.deps.perms("test_perms_container"))
    m.add_network(net, {"aliases": ["db"]})
    c1.depends.add_dependency("mongodb_container", "service_healthy")
    output = render.render()
    mongo = output["services"]["mongodb_container"]
    upg = output["services"]["mongodb_container_upgrade"]
    init = output["services"]["mongodb_container_init"]

    assert output["services"]["test_container"]["depends_on"] == {
        "mongodb_container": {"condition": "service_healthy"},
        "mongodb_container_init": {"condition": "service_completed_successfully"},
    }

    assert m.get_url("mongodb") == (
        "mongodb://test_user:test_password@mongodb_container:27017/test_database?authSource=admin&replicaSet=rs0"
    )
    assert m.get_url("mongodb_node") == f"{m.get_url('mongodb')}&autoSelectFamilyAttemptTimeout=5000"
    assert "entrypoint" not in mongo
    assert mongo["command"] == ["mongod", "--replSet", "rs0", "--keyFile", "/replica-set-key", "--oplogSize", "990"]
    assert mongo["configs"] == [
        {
            "source": "mongodb_container-replica-set-key",
            "target": "/replica-set-key",
            "mode": 0o400,
            "uid": "1000",
            "gid": "1001",
        }
    ]
    key = output["configs"]["mongodb_container-replica-set-key"]["content"]
    assert len(key) == 64
    assert "test_password" not in key
    assert "isWritablePrimary" in mongo["healthcheck"]["test"][8]
    assert mongo["networks"][net]["aliases"] == ["db"]

    assert upg["environment"]["REPLICA_SET"] == "rs0"
    assert upg["extra_hosts"] == {"mongodb_container": "127.0.0.1"}
    assert upg["network_mode"] == "none"

    assert init["image"] == mongo["image"]
    assert init["user"] == mongo["user"] == "1000:1001"
    assert init["restart"] == "on-failure:1"
    assert init["healthcheck"] == {"disable": True}
    assert init["depends_on"] == {"mongodb_container": {"condition": "service_started"}}
    assert init["entrypoint"] == ["mongosh", "--nodb", "--norc", "--quiet", "/init.js"]
    assert init["configs"] == [{"source": "mongodb-replica-set-init.js", "target": "/init.js"}]
    assert init["networks"] == {net: {}}
    assert "volumes" not in init
    assert init["environment"]["REPLICA_SET"] == "rs0"
    assert init["environment"]["MEMBER_HOST"] == "mongodb_container:27017"
    assert init["environment"]["MONGO_USER"] == "test_user"
    assert init["environment"]["MONGO_PASSWORD"] == "test_password"
    # Compose would replace the unescaped ones
    script = output["configs"]["mongodb-replica-set-init.js"]["content"]
    assert "$${MEMBER_HOST}" in script


@pytest.mark.parametrize(
    "tag, expected",
    [
        ("7.0.50", "7"),
        ("8.3.18-noble", "8"),
        ("9.0.9@sha256:798193aa1672bb8afd04afd2d1cca5db88e9f2f4a269215e984fbb9ecebcdee5", "9"),
    ],
)
def test_mongodb_target_version(mock_values, tag, expected):
    mock_values["images"]["mongodb_image"] = {"repository": "mongo", "tag": tag}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    render.deps.mongodb("mongodb_container", _mongodb_config(), render.deps.perms("test_perms_container"))
    output = render.render()
    assert output["services"]["mongodb_container_upgrade"]["environment"]["TARGET_VERSION"] == expected


@pytest.mark.parametrize(
    "tag, match",
    [
        ("latest", r"Could not determine major version from tag \[latest\] for mongodb"),
        ("9", r"Could not determine major version from tag \[9\] for mongodb"),
        ("9.0.9rc1", r"Could not determine major version from tag \[9.0.9rc1\] for mongodb"),
        ("10.0.1", r"MongoDB version \[10\] is not supported"),
    ],
)
def test_mongodb_invalid_target_version(mock_values, tag, match):
    mock_values["images"]["mongodb_image"] = {"repository": "mongo", "tag": tag}
    render = Render(mock_values)
    with pytest.raises(RenderError, match=match):
        render.deps.mongodb("mongodb_container", _mongodb_config(), render.deps.perms("test_perms_container"))


def _add_clickhouse(mock_values, **overrides):
    mock_values["images"]["clickhouse_image"] = {"repository": "clickhouse/clickhouse-server", "tag": "26.12.13.5"}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    config = {
        "user": "test_user",
        "password": "test_password",
        "database": "test_database",
        "data": _volume(),
        **overrides,
    }
    ch = render.deps.clickhouse("clickhouse_container", config, perms_container)
    if perms_container.has_actions():
        perms_container.activate()
        ch.depends.add_dependency("perms_container", "service_completed_successfully")
    return render, ch


def _clickhouse_xml(output, name):
    return ElementTree.fromstring(output["configs"][f"clickhouse_container-{name}"]["content"])


def test_add_clickhouse(mock_values):
    render, ch = _add_clickhouse(mock_values)
    output = render.render()
    service = output["services"]["clickhouse_container"]
    assert "devices" not in service
    assert "reservations" not in service["deploy"]["resources"]
    assert service["stop_grace_period"] == "60s"
    assert service["image"] == "clickhouse/clickhouse-server:26.12.13.5"
    assert service["user"] == "568:568"
    assert service["ulimits"] == {"nofile": {"soft": 262144, "hard": 262144}}
    assert service["healthcheck"] == {
        "test": [
            "CMD",
            "clickhouse",
            "client",
            "--host",
            "127.0.0.2",
            "--port",
            "9000",
            "--database",
            "test_database",
            "--query",
            "SELECT 1",
        ],
        "interval": "30s",
        "timeout": "5s",
        "retries": 5,
        "start_period": "15s",
        "start_interval": "2s",
    }
    assert [v["target"] for v in service["volumes"]] == ["/var/lib/clickhouse"]
    assert service["environment"] == {
        "TZ": "Etc/UTC",
        "UMASK": "002",
        "UMASK_SET": "002",
        "NVIDIA_VISIBLE_DEVICES": "void",
        "CLICKHOUSE_USER": "test_user",
        "CLICKHOUSE_PASSWORD": "test_password",
        "CLICKHOUSE_DB": "test_database",
        "CLICKHOUSE_ALWAYS_RUN_INITDB_SCRIPTS": "1",
        "HOME": "/tmp",
    }
    assert service["depends_on"] == {"perms_container": {"condition": "service_completed_successfully"}}
    # Without profile settings, there is only one file
    assert service["configs"] == [
        {
            "source": "clickhouse_container-server-settings",
            "target": "/etc/clickhouse-server/config.d/ix-server-settings.xml",
        }
    ]
    xml = _clickhouse_xml(output, "server-settings")
    assert xml.tag == "clickhouse"
    assert xml.findtext("http_port") == "8123"
    assert xml.findtext("tcp_port") == "9000"
    assert xml.findtext("timezone") == "UTC"
    assert xml.findtext("mark_cache_size") == "524288000"
    assert xml.findtext("logger/console") == "1"
    assert xml.findtext("query_log/ttl") == "event_date + INTERVAL 30 DAY DELETE"
    assert xml.find("trace_log").attrib == {"remove": "1"}


def test_clickhouse_ports_and_run_as(mock_values):
    mock_values["run_as"] = {"user": 1000, "group": 1001}
    render, ch = _add_clickhouse(mock_values, port=18123, native_port=19000)
    output = render.render()
    service = output["services"]["clickhouse_container"]
    assert service["user"] == "1000:1001"
    assert service["healthcheck"]["test"][5:7] == ["--port", "19000"]
    xml = _clickhouse_xml(output, "server-settings")
    assert xml.findtext("http_port") == "18123"
    assert xml.findtext("tcp_port") == "19000"
    assert ch.get_port() == 18123
    assert ch.get_native_port() == 19000


def test_clickhouse_settings(mock_values):
    render, _ = _add_clickhouse(
        mock_values,
        server_settings={
            "mark_cache_size": 1024,
            "query_log": None,
            "text_log": {"level": "error"},
            "merge_tree": {"max_suspicious_broken_parts": 5},
            "macros": [{"a": "1"}, {"b": "x < y & $z"}],
        },
        profile_settings={"async_insert": True, "log_queries": False, "max_threads": 4},
    )
    output = render.render()
    xml = _clickhouse_xml(output, "server-settings")
    # The defaults can be changed, removed and restored
    assert [e.text for e in xml.findall("mark_cache_size")] == ["1024"]
    assert xml.find("query_log").attrib == {"remove": "1"}
    assert xml.find("text_log").attrib == {}
    assert xml.findtext("text_log/level") == "error"
    assert xml.findtext("merge_tree/max_suspicious_broken_parts") == "5"
    assert len(xml.findall("macros")) == 2
    # The dollar is escaped for compose
    assert xml.findtext("macros/b") == "x < y & $$z"

    profile = _clickhouse_xml(output, "profile-settings").find("profiles/default")
    assert {e.tag: e.text for e in profile} == {"async_insert": "1", "log_queries": "0", "max_threads": "4"}
    assert {
        "source": "clickhouse_container-profile-settings",
        "target": "/etc/clickhouse-server/users.d/ix-profile-settings.xml",
    } in output["services"]["clickhouse_container"]["configs"]


def test_clickhouse_urls(mock_values):
    _, ch = _add_clickhouse(mock_values, password="p@ss/w:rd")
    assert ch.get_url("http") == "http://test_user:p%40ss%2Fw%3Ard@clickhouse_container:8123/test_database"
    assert ch.get_url("http_no_creds") == "http://clickhouse_container:8123"
    assert ch.get_url("clickhouse_no_creds") == "clickhouse://clickhouse_container:9000"
    with pytest.raises(RenderError, match=r"Expected \[variant\] to be one of \[http, .*\], got \[invalid\]"):
        ch.get_url("invalid")


@pytest.mark.parametrize("key", ["user", "password", "database", "data"])
def test_add_clickhouse_missing_config(render, key):
    config = {"user": "test_user", "password": "test_password", "database": "test_database", "data": _volume()}
    config.pop(key)
    perms_container = render.deps.perms("perms_container")
    with pytest.raises(RenderError, match=rf"Expected \[{key}\] to be set for clickhouse"):
        render.deps.clickhouse("clickhouse_container", config, perms_container)


@pytest.mark.parametrize(
    "overrides, match",
    [
        pytest.param({"user": "1user"}, r"Clickhouse user \[1user\] can only contain", id="user"),
        pytest.param({"user": "a b"}, r"Clickhouse user \[a b\] can only contain", id="user_space"),
        pytest.param({"user": "usér"}, r"Clickhouse user \[usér\] can only contain", id="user_non_ascii"),
        pytest.param({"database": "my-db"}, r"Clickhouse database \[my-db\] can only contain", id="database"),
        pytest.param({"password": ""}, r"Clickhouse password cannot be empty", id="password"),
        pytest.param(
            {"server_settings": {"timezone": "Europe/Athens"}},
            r"Clickhouse server setting \[timezone\] is managed by the library",
            id="managed_setting",
        ),
    ],
)
def test_clickhouse_invalid_config(mock_values, overrides, match):
    with pytest.raises(RenderError, match=match):
        _add_clickhouse(mock_values, **overrides)


def _rabbitmq_config():
    return {"user": "test_user", "password": "test_p@ss/word", "data": _volume()}


def _add_rabbitmq(mock_values, tag="4.4.2", **overrides):
    mock_values["images"]["rabbitmq_image"] = {"repository": "rabbitmq", "tag": tag}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    r = render.deps.rabbitmq("rabbitmq_container", {**_rabbitmq_config(), **overrides}, perms_container)
    c1.depends.add_dependency("rabbitmq_container", "service_healthy")
    if perms_container.has_actions():
        perms_container.activate()
        r.depends.add_dependency("perms_container", "service_completed_successfully")
    return render, r


def test_add_rabbitmq(mock_values):
    mock_values["run_as"] = {"user": 1000, "group": 1001}
    mock_values["resources"] = {"limits": {"memory": 1000}}
    render, r = _add_rabbitmq(mock_values)
    net = render.networks.create_internal("test-net")
    r.add_network(net)
    output = render.render()
    service = output["services"]["rabbitmq_container"]
    init = output["services"]["rabbitmq_container_init"]

    assert "devices" not in service
    assert "reservations" not in service["deploy"]["resources"]
    assert service["stop_grace_period"] == "60s"
    assert service["image"] == "rabbitmq:4.4.2"
    assert service["user"] == "1000:1001"
    # Changing it makes existing installs start empty
    assert service["hostname"] == "rabbitmq"
    assert service["ulimits"] == {"nofile": {"soft": 65536, "hard": 65536}}
    assert service["healthcheck"]["test"][-1] == "cat < /dev/null > /dev/tcp/127.0.0.1/5672"
    assert [v["target"] for v in service["volumes"]] == ["/var/lib/rabbitmq"]
    assert service["deploy"]["resources"]["limits"]["memory"] == "1000M"
    assert service["configs"] == [{"source": "rabbitmq_container-config", "target": "/etc/rabbitmq/conf.d/90-ix.conf"}]
    assert output["configs"]["rabbitmq_container-config"]["content"] == (
        "listeners.tcp.default = 5672\ntotal_memory_available_override_value = 1048576000\n"
    )
    assert service["environment"]["RABBITMQ_DEFAULT_USER"] == "test_user"
    assert service["environment"]["RABBITMQ_DEFAULT_PASS"] == "test_p@ss/word"
    assert service["depends_on"] == {"perms_container": {"condition": "service_completed_successfully"}}
    assert "ports" not in service

    assert init["image"] == service["image"]
    assert init["user"] == service["user"]
    assert init["restart"] == "on-failure:1"
    assert init["healthcheck"] == {"disable": True}
    assert init["network_mode"] == "service:rabbitmq_container"
    assert init["volumes"] == service["volumes"]
    assert init["entrypoint"] == ["rabbitmqctl", "--node", "rabbit@rabbitmq", "enable_feature_flag", "all"]
    # It must not wait for itself
    assert init["depends_on"] == {"rabbitmq_container": {"condition": "service_healthy"}}

    assert output["services"]["test_container"]["depends_on"] == {
        "rabbitmq_container": {"condition": "service_healthy"},
        "rabbitmq_container_init": {"condition": "service_completed_successfully"},
    }


def test_rabbitmq_url(mock_values):
    _, r = _add_rabbitmq(mock_values)
    assert r.get_port() == 5672
    assert r.get_url("amqp") == "amqp://test_user:test_p%40ss%2Fword@rabbitmq_container:5672/%2F"
    with pytest.raises(RenderError, match=r"Expected \[variant\] to be one of \[amqp\], got \[invalid\]"):
        r.get_url("invalid")


def test_rabbitmq_port(mock_values):
    render, r = _add_rabbitmq(mock_values, port=50672)
    output = render.render()
    assert r.get_port() == 50672
    assert r.get_url("amqp") == "amqp://test_user:test_p%40ss%2Fword@rabbitmq_container:50672/%2F"
    assert output["services"]["rabbitmq_container"]["healthcheck"]["test"][-1].endswith("/127.0.0.1/50672")
    assert "listeners.tcp.default = 50672\n" in output["configs"]["rabbitmq_container-config"]["content"]


def test_rabbitmq_invalid_port(mock_values):
    with pytest.raises(RenderError, match=r"Invalid port \[70000\]"):
        _add_rabbitmq(mock_values, port=70000)


@pytest.mark.parametrize("key", ["user", "password", "data"])
def test_add_rabbitmq_missing_config(render, key):
    config = _rabbitmq_config()
    config.pop(key)
    with pytest.raises(RenderError, match=rf"Expected \[{key}\] to be set for rabbitmq"):
        render.deps.rabbitmq("rabbitmq_container", config, render.deps.perms("perms_container"))


@pytest.mark.parametrize("key", ["user", "password"])
def test_add_rabbitmq_empty_config(mock_values, key):
    with pytest.raises(RenderError, match=rf"RabbitMQ {key} cannot be empty"):
        _add_rabbitmq(mock_values, **{key: ""})


@pytest.mark.parametrize("tag", ["4.4.2", "4.4.10-management", "4.4.2@sha256:798193aa1672bb8afd04afd2d1cca5db"])
def test_rabbitmq_supported_version(mock_values, tag):
    render, _ = _add_rabbitmq(mock_values, tag=tag)
    assert render.render()["services"]["rabbitmq_container"]["image"] == f"rabbitmq:{tag}"


@pytest.mark.parametrize(
    "tag, match",
    [
        ("latest", r"Could not determine version from tag \[latest\] for rabbitmq"),
        ("4.4", r"Could not determine version from tag \[4.4\] for rabbitmq"),
        ("4.3.9", r"RabbitMQ version \[4.3\] is not supported"),
        ("5.0.0", r"RabbitMQ version \[5.0\] is not supported"),
    ],
)
def test_rabbitmq_unsupported_version(mock_values, tag, match):
    with pytest.raises(RenderError, match=match):
        _add_rabbitmq(mock_values, tag=tag)


def test_add_meilisearch(mock_values):
    mock_values["images"]["meili_image"] = {
        "repository": "getmeili/meilisearch",
        "tag": "v1.17.0",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    m = render.deps.meilisearch(
        "meili_container",
        {
            "image_selector": "meili_image",
            "master_key": "test_master_key",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    if perms_container.has_actions():
        perms_container.activate()
        m.depends.add_dependency("perms_container", "service_completed_successfully")
    output = render.render()
    assert "devices" not in output["services"]["meili_container"]
    assert "reservations" not in output["services"]["meili_container"]["deploy"]["resources"]
    assert output["services"]["meili_container"]["stop_grace_period"] == "60s"
    assert output["services"]["meili_container"]["image"] == "getmeili/meilisearch:v1.17.0"
    assert output["services"]["meili_container"]["user"] == "568:568"
    assert output["services"]["meili_container"]["deploy"]["resources"]["limits"]["cpus"] == "2.0"
    assert output["services"]["meili_container"]["deploy"]["resources"]["limits"]["memory"] == "4096M"
    assert output["services"]["meili_container"]["healthcheck"] == {
        "test": [
            "CMD",
            "curl",
            "--request",
            "GET",
            "--silent",
            "--output",
            "/dev/null",
            "--show-error",
            "--fail",
            "http://127.0.0.1:7700/health",
        ],
        "interval": "30s",
        "timeout": "5s",
        "retries": 5,
        "start_period": "15s",
        "start_interval": "2s",
    }
    assert output["services"]["meili_container"]["volumes"] == [
        {
            "type": "volume",
            "source": "test_volume",
            "target": "/meili_data",
            "read_only": False,
            "volume": {"nocopy": False},
        }
    ]
    assert output["services"]["meili_container"]["environment"] == {
        "TZ": "Etc/UTC",
        "UMASK": "002",
        "UMASK_SET": "002",
        "NVIDIA_VISIBLE_DEVICES": "void",
        "MEILI_MASTER_KEY": "test_master_key",
        "MEILI_HTTP_ADDR": "0.0.0.0:7700",
        "MEILI_NO_ANALYTICS": "true",
        "MEILI_UPGRADE_DB": "true",
    }
    assert output["services"]["meili_container"]["depends_on"] == {
        "perms_container": {"condition": "service_completed_successfully"}
    }


def test_add_elasticsearch(mock_values):
    mock_values["images"]["elastic_image"] = {
        "repository": "elasticsearch",
        "tag": "9.1.2",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    m = render.deps.elasticsearch(
        "elastic_container",
        {
            "image_selector": "elastic_image",
            "password": "test_password",
            "node_name": "some_test_node",
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    if perms_container.has_actions():
        perms_container.activate()
        m.depends.add_dependency("perms_container", "service_completed_successfully")
    output = render.render()
    assert "devices" not in output["services"]["elastic_container"]
    assert "reservations" not in output["services"]["elastic_container"]["deploy"]["resources"]
    assert output["services"]["elastic_container"]["stop_grace_period"] == "60s"
    assert output["services"]["elastic_container"]["image"] == "elasticsearch:9.1.2"
    assert output["services"]["elastic_container"]["user"] == "1000:1000"
    assert output["services"]["elastic_container"]["deploy"]["resources"]["limits"]["cpus"] == "2.0"
    assert output["services"]["elastic_container"]["deploy"]["resources"]["limits"]["memory"] == "4096M"
    assert output["services"]["elastic_container"]["healthcheck"] == {
        "test": [
            "CMD",
            "curl",
            "--request",
            "GET",
            "--silent",
            "--output",
            "/dev/null",
            "--show-error",
            "--fail",
            "--header",
            "Authorization: Basic ZWxhc3RpYzp0ZXN0X3Bhc3N3b3Jk",
            "http://127.0.0.1:9200/_cluster/health?local=true",
        ],  # noqa
        "interval": "30s",
        "timeout": "5s",
        "retries": 5,
        "start_period": "15s",
        "start_interval": "2s",
    }
    assert output["services"]["elastic_container"]["volumes"] == [
        {
            "type": "volume",
            "source": "test_volume",
            "target": "/usr/share/elasticsearch/data",
            "read_only": False,
            "volume": {"nocopy": False},
        }
    ]
    assert output["services"]["elastic_container"]["environment"] == {
        "TZ": "Etc/UTC",
        "UMASK": "002",
        "UMASK_SET": "002",
        "NVIDIA_VISIBLE_DEVICES": "void",
        "ELASTIC_PASSWORD": "test_password",
        "http.port": "9200",
        "path.data": "/usr/share/elasticsearch/data",
        "path.repo": "/usr/share/elasticsearch/data/snapshots",
        "node.name": "some_test_node",
        "discovery.type": "single-node",
        "xpack.security.enabled": "true",
        "xpack.security.transport.ssl.enabled": "false",
    }
    assert output["services"]["elastic_container"]["depends_on"] == {
        "perms_container": {"condition": "service_completed_successfully"}
    }


def test_add_solr(mock_values):
    mock_values["images"]["solr_image"] = {"repository": "solr", "tag": "9.9.0"}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    perms_container = render.deps.perms("perms_container")
    m = render.deps.solr(
        "solr_container",
        {
            "core": "test_core",
            "modules": ["analysis-extras", "some-other-module"],
            "data": {
                "type": "volume",
                "volume_config": {
                    "volume_name": "test_volume",
                    "auto_permissions": True,
                },
            },
        },
        perms_container,
    )
    if perms_container.has_actions():
        perms_container.activate()
        m.depends.add_dependency("perms_container", "service_completed_successfully")
    output = render.render()
    assert "devices" not in output["services"]["solr_container"]
    assert "reservations" not in output["services"]["solr_container"]["deploy"]["resources"]
    assert output["services"]["solr_container"]["stop_grace_period"] == "60s"
    assert output["services"]["solr_container"]["image"] == "solr:9.9.0"
    assert output["services"]["solr_container"]["user"] == "568:568"
    assert output["services"]["solr_container"]["deploy"]["resources"]["limits"]["cpus"] == "2.0"
    assert output["services"]["solr_container"]["deploy"]["resources"]["limits"]["memory"] == "4096M"
    assert output["services"]["solr_container"]["healthcheck"] == {
        "test": [
            "CMD",
            "curl",
            "--request",
            "GET",
            "--silent",
            "--output",
            "/dev/null",
            "--show-error",
            "--fail",
            "http://127.0.0.1:8983/solr/test_core/admin/ping",
        ],
        "interval": "30s",
        "timeout": "5s",
        "retries": 5,
        "start_period": "15s",
        "start_interval": "2s",
    }
    assert output["services"]["solr_container"]["volumes"] == [
        {
            "type": "volume",
            "source": "test_volume",
            "target": "/var/solr",
            "read_only": False,
            "volume": {"nocopy": False},
        }
    ]
    assert output["services"]["solr_container"]["environment"] == {
        "TZ": "Etc/UTC",
        "UMASK": "002",
        "UMASK_SET": "002",
        "NVIDIA_VISIBLE_DEVICES": "void",
        "SOLR_PORT": "8983",
        "SOLR_MODULES": "analysis-extras,some-other-module",
    }
    assert output["services"]["solr_container"]["command"] == [
        "solr-precreate",
        "test_core",
    ]
    assert output["services"]["solr_container"]["depends_on"] == {
        "perms_container": {"condition": "service_completed_successfully"}
    }


def test_add_tika(mock_values):
    mock_values["images"]["tika_image"] = {
        "repository": "apache/tika",
        "tag": "3.2.3.0-full",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    render.deps.tika(
        "tika_container",
        {
            "port": 10999,
        },
    )
    output = render.render()
    assert "devices" not in output["services"]["tika_container"]
    assert "reservations" not in output["services"]["tika_container"]["deploy"]["resources"]
    assert output["services"]["tika_container"]["stop_grace_period"] == "60s"
    assert output["services"]["tika_container"]["image"] == "apache/tika:3.2.3.0-full"
    assert output["services"]["tika_container"]["user"] == "568:568"
    assert output["services"]["tika_container"]["deploy"]["resources"]["limits"]["cpus"] == "2.0"
    assert output["services"]["tika_container"]["deploy"]["resources"]["limits"]["memory"] == "4096M"
    assert output["services"]["tika_container"]["healthcheck"] == {
        "test": [
            "CMD",
            "wget",
            "--quiet",
            "-O",
            "/dev/null",
            "http://127.0.0.1:10999/tika",
        ],
        "interval": "30s",
        "timeout": "5s",
        "retries": 5,
        "start_period": "15s",
        "start_interval": "2s",
    }
    assert output["services"]["tika_container"]["environment"] == {
        "TZ": "Etc/UTC",
        "UMASK": "002",
        "UMASK_SET": "002",
        "NVIDIA_VISIBLE_DEVICES": "void",
    }
    assert output["services"]["tika_container"]["command"] == [
        "--port",
        "10999",
    ]


def test_add_gotenberg(mock_values):
    mock_values["images"]["gotenberg_image"] = {"repository": "gotenberg/gotenberg", "tag": "8.40.0"}
    mock_values["run_as"] = {"user": 1000, "group": 1001}
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    gotenberg = render.deps.gotenberg("gotenberg_container", {"port": 10999})
    assert gotenberg.get_url() == "http://gotenberg_container:10999"
    output = render.render()
    service = output["services"]["gotenberg_container"]
    assert "devices" not in service
    assert service["image"] == "gotenberg/gotenberg:8.40.0"
    assert service["user"] == "1000:1001"
    assert service["stop_grace_period"] == "60s"
    assert service["environment"]["HOME"] == "/tmp"
    assert service["environment"]["API_PORT"] == "10999"
    assert service["healthcheck"]["test"][:2] == ["CMD", "curl"]
    assert service["healthcheck"]["test"][-1] == "http://127.0.0.1:10999/health"


def test_add_gotenberg_defaults(mock_values):
    mock_values["images"]["gotenberg_image"] = {"repository": "gotenberg/gotenberg", "tag": "8.40.0"}
    render = Render(mock_values)
    gotenberg = render.deps.gotenberg("gotenberg_container", {})
    assert gotenberg.get_url() == "http://gotenberg_container:3000"
    assert render.render()["services"]["gotenberg_container"]["user"] == "568:568"


def test_add_memcached(mock_values):
    mock_values["images"]["memcached_image"] = {
        "repository": "memcached",
        "tag": "1.6.40",
    }
    render = Render(mock_values)
    c1 = render.add_container("test_container", "test_image")
    c1.healthcheck.disable()
    render.deps.memcached(
        "memcached_container",
        {
            "port": 10999,
            "memory_mb": 512,
        },
    )
    output = render.render()
    assert "devices" not in output["services"]["memcached_container"]
    assert "reservations" not in output["services"]["memcached_container"]["deploy"]["resources"]
    assert output["services"]["memcached_container"]["stop_grace_period"] == "60s"
    assert output["services"]["memcached_container"]["image"] == "memcached:1.6.40"
    assert output["services"]["memcached_container"]["user"] == "568:568"
    assert output["services"]["memcached_container"]["deploy"]["resources"]["limits"]["cpus"] == "2.0"
    assert output["services"]["memcached_container"]["deploy"]["resources"]["limits"]["memory"] == "4096M"
    assert output["services"]["memcached_container"]["healthcheck"] == {
        "test": [
            "CMD",
            "timeout",
            "1",
            "bash",
            "-c",
            "cat < /dev/null > /dev/tcp/127.0.0.1/10999",
        ],
        "interval": "30s",
        "timeout": "5s",
        "retries": 5,
        "start_period": "15s",
        "start_interval": "2s",
    }
    assert output["services"]["memcached_container"]["environment"] == {
        "TZ": "Etc/UTC",
        "UMASK": "002",
        "UMASK_SET": "002",
        "NVIDIA_VISIBLE_DEVICES": "void",
    }
    assert output["services"]["memcached_container"]["command"] == [
        "-p",
        "10999",
        "-m",
        "512M",
    ]
