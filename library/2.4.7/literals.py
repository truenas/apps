"""The fixed sets of values lib calls accept.

The validations derive their allowed values from these with get_args(), so each set is defined once.
Modes that also take a reference (e.g. "container:<name>", "service:<name>") stay plain str."""

from typing import Literal

DependCondition = Literal["service_started", "service_healthy", "service_completed_successfully"]
RestartPolicyName = Literal["always", "on-failure", "unless-stopped", "no"]
PullPolicy = Literal["missing", "always", "never", "build"]
Cgroup = Literal["host", "private"]
CgroupPerm = Literal["r", "w", "m", "rw", "rm", "wm", "rwm", ""]
PortProtocol = Literal["tcp", "udp"]
PortMode = Literal["ingress", "host"]
PortBindMode = Literal["published", "exposed", ""]
HttpScheme = Literal["http", "https"]
SecurityOptName = Literal["apparmor", "no-new-privileges", "seccomp", "systempaths", "label"]
ResourceProfile = Literal["low", "medium"]
PostgresUrlVariant = Literal[
    "postgres",
    "postgresql",
    "postgresql_no_creds",
    # SQLAlchemy URLs, with the Python driver in the scheme
    "postgresql_psycopg",
    "postgresql_psycopg2",
    "postgresql_asyncpg",
    "jdbc",
    "dotnet_pgsql",
    "host_port",
]
MariadbUrlVariant = Literal["mysql", "jdbc"]
RedisUrlVariant = Literal["redis", "dotnet_redis"]
MongodbUrlVariant = Literal["mongodb", "mongodb_node", "host_port"]
ClickhouseUrlVariant = Literal["http", "http_no_creds", "clickhouse_no_creds"]
RabbitmqUrlVariant = Literal["amqp"]
HealthcheckVariant = Literal[
    "curl",
    "wget",
    "http",
    "netcat",
    "tcp",
    "redis",
    "postgres",
    "mariadb",
    "mongodb",
    "clickhouse",
    "pidof",
    "pgrep",
    "node",
    "node_tcp",
]
# https://github.com/docker/go-units/blob/master/ulimit.go ("as" is disabled there)
UlimitName = Literal[
    "core",
    "cpu",
    "data",
    "fsize",
    "locks",
    "memlock",
    "msgqueue",
    "nice",
    "nofile",
    "nproc",
    "rss",
    "rtprio",
    "rttime",
    "sigpending",
    "stack",
]
Capability = Literal[
    "ALL",
    "AUDIT_CONTROL",
    "AUDIT_READ",
    "AUDIT_WRITE",
    "BLOCK_SUSPEND",
    "BPF",
    "CHECKPOINT_RESTORE",
    "CHOWN",
    "DAC_OVERRIDE",
    "DAC_READ_SEARCH",
    "FOWNER",
    "FSETID",
    "IPC_LOCK",
    "IPC_OWNER",
    "KILL",
    "LEASE",
    "LINUX_IMMUTABLE",
    "MAC_ADMIN",
    "MAC_OVERRIDE",
    "MKNOD",
    "NET_ADMIN",
    "NET_BIND_SERVICE",
    "NET_BROADCAST",
    "NET_RAW",
    "PERFMON",
    "SETFCAP",
    "SETGID",
    "SETPCAP",
    "SETUID",
    "SYS_ADMIN",
    "SYS_BOOT",
    "SYS_CHROOT",
    "SYS_MODULE",
    "SYS_NICE",
    "SYS_PACCT",
    "SYS_PTRACE",
    "SYS_RAWIO",
    "SYS_RESOURCE",
    "SYS_TIME",
    "SYS_TTY_CONFIG",
    "SYSLOG",
    "WAKE_ALARM",
]
