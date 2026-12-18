import ipaddress
import os
from pathlib import Path
import re
from typing import cast, get_args

from .error import RenderError
from .literals import (
    Capability,
    Cgroup,
    CgroupPerm,
    DependCondition,
    HttpScheme,
    PortBindMode,
    PortMode,
    PortProtocol,
    PullPolicy,
    RestartPolicyName,
    SecurityOptName,
    UlimitName,
)

MAC_ADDR_REGEX = re.compile(r"^([0-9A-Fa-f]{2}:){5}([0-9A-Fa-f]{2})$")

OCTAL_MODE_REGEX = re.compile(r"^0[0-7]{3}$")
RESTRICTED_IN: tuple[Path, ...] = (Path("/mnt"), Path("/"))
RESTRICTED: tuple[Path, ...] = (
    Path("/mnt/.ix-apps"),
    Path("/data"),
    Path("/var/db"),
    Path("/root"),
    Path("/conf"),
    Path("/audit"),
    Path("/var/run/middleware"),
    # /var/run is a symlink to /run on TrueNAS, so the middleware socket resolves under /run
    Path("/run/middleware"),
    Path("/home"),
    Path("/boot"),
    Path("/var/log"),
)
# Only the exact paths, unlike RESTRICTED, as some apps mount all of /dev
RESTRICTED_DEVICES: tuple[Path, ...] = (
    # Gives control over the ZFS pools
    Path("/dev/zfs"),
)


def is_truenas_system():
    """Check if we're running on a TrueNAS system"""
    return "truenas" in os.uname().release


def valid_label_key_or_raise(key: str):
    if not key:
        raise RenderError("Label key cannot be empty")
    if key.startswith("com.docker.compose"):
        raise RenderError(f"Label [{key}] cannot start with [com.docker.compose] as it is reserved")
    return key


def valid_mac_or_raise(mac: str):
    if MAC_ADDR_REGEX.match(mac):
        return mac
    raise RenderError(f"Invalid MAC Address [{mac}], valid format is either XX:XX:XX:XX:XX:XX")


def valid_security_opt_or_raise(opt: str) -> SecurityOptName:
    if ":" in opt or "=" in opt:
        raise RenderError(f"Security Option [{opt}] cannot contain [:] or [=]. Pass value as an argument")
    valid_opts = get_args(SecurityOptName)
    if opt not in valid_opts:
        raise RenderError(f"Security Option [{opt}] is not valid. Valid options are: [{', '.join(valid_opts)}]")

    return cast(SecurityOptName, opt)


def valid_port_bind_mode_or_raise(status: str) -> PortBindMode:
    if status not in get_args(PortBindMode):
        raise RenderError(f"Invalid port status [{status}]")
    return cast(PortBindMode, status)


def valid_pull_policy_or_raise(pull_policy: str) -> PullPolicy:
    valid_policies = get_args(PullPolicy)
    if pull_policy not in valid_policies:
        raise RenderError(f"Pull policy [{pull_policy}] is not valid. Valid options are: [{', '.join(valid_policies)}]")
    return cast(PullPolicy, pull_policy)


def valid_ipc_mode_or_raise(ipc_mode: str, containers: list[str]):
    valid_modes = ("", "host", "private", "shareable", "none")
    if ipc_mode in valid_modes:
        return ipc_mode
    if ipc_mode.startswith("container:"):
        if ipc_mode[10:] not in containers:
            raise RenderError(f"IPC mode [{ipc_mode}] is not valid. Container [{ipc_mode[10:]}] does not exist")
        return ipc_mode
    raise RenderError(f"IPC mode [{ipc_mode}] is not valid. Valid options are: [{', '.join(valid_modes)}]")


def valid_pid_mode_or_raise(ipc_mode: str, containers: list[str]):
    valid_modes = ("", "host")
    if ipc_mode in valid_modes:
        return ipc_mode
    if ipc_mode.startswith("container:"):
        if ipc_mode[10:] not in containers:
            raise RenderError(f"PID mode [{ipc_mode}] is not valid. Container [{ipc_mode[10:]}] does not exist")
        return ipc_mode
    raise RenderError(f"PID mode [{ipc_mode}] is not valid. Valid options are: [{', '.join(valid_modes)}]")


def valid_sysctl_or_raise(sysctl: str, host_network: bool):
    if not sysctl:
        raise RenderError("Sysctl cannot be empty")
    if host_network and sysctl.startswith("net."):
        raise RenderError(f"Sysctl [{sysctl}] cannot start with [net.] when host network is enabled")

    valid_sysctls = [
        "kernel.msgmax",
        "kernel.msgmnb",
        "kernel.msgmni",
        "kernel.sem",
        "kernel.shmall",
        "kernel.shmmax",
        "kernel.shmmni",
        "kernel.shm_rmid_forced",
    ]
    # https://docs.docker.com/reference/cli/docker/container/run/#currently-supported-sysctls
    if not sysctl.startswith("fs.mqueue.") and not sysctl.startswith("net.") and sysctl not in valid_sysctls:
        raise RenderError(
            f"Sysctl [{sysctl}] is not valid. Valid options are: [{', '.join(valid_sysctls)}], [net.*], [fs.mqueue.*]"
        )
    return sysctl


def valid_redis_password_or_raise(password: str):
    # The password is a single quoted value in a line of the server's config
    forbidden_chars = {" ": " ", "'": "'", "#": "#", "\n": "\\n", "\r": "\\r"}
    for char, shown in forbidden_chars.items():
        if char in password:
            raise RenderError(f"Redis password cannot contain [{shown}]")


def valid_octal_mode_or_raise(mode: str):
    mode = str(mode)
    if not OCTAL_MODE_REGEX.match(mode):
        raise RenderError(f"Expected [mode] to be a octal string, got [{mode}]")
    return mode


def valid_host_path_propagation(propagation: str):
    valid_propagations = ("shared", "slave", "private", "rshared", "rslave", "rprivate")
    if propagation not in valid_propagations:
        raise RenderError(f"Expected [propagation] to be one of [{', '.join(valid_propagations)}], got [{propagation}]")
    return propagation


def valid_http_scheme_or_raise(scheme: str, kind: str) -> HttpScheme:
    schemes = get_args(HttpScheme)
    if scheme not in schemes:
        raise RenderError(f"{kind} Scheme [{scheme}] is not valid. Valid options are: [{', '.join(schemes)}]")
    return cast(HttpScheme, scheme)


def valid_port_or_raise(port: int):
    if port < 1 or port > 65535:
        raise RenderError(f"Invalid port [{port}]. Valid ports are between 1 and 65535")
    return port


def valid_ip_or_raise(ip: str):
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        raise RenderError(f"Invalid IP address [{ip}]")
    return ip


def valid_port_mode_or_raise(mode: str) -> PortMode:
    modes = get_args(PortMode)
    if mode not in modes:
        raise RenderError(f"Port Mode [{mode}] is not valid. Valid options are: [{', '.join(modes)}]")
    return cast(PortMode, mode)


def valid_port_protocol_or_raise(protocol: str) -> PortProtocol:
    protocols = get_args(PortProtocol)
    if protocol not in protocols:
        raise RenderError(f"Port Protocol [{protocol}] is not valid. Valid options are: [{', '.join(protocols)}]")
    return cast(PortProtocol, protocol)


def valid_depend_condition_or_raise(condition: str) -> DependCondition:
    valid_conditions = get_args(DependCondition)
    if condition not in valid_conditions:
        raise RenderError(
            f"Depend Condition [{condition}] is not valid. Valid options are: [{', '.join(valid_conditions)}]"
        )
    return cast(DependCondition, condition)


def valid_cgroup_perm_or_raise(cgroup_perm: str) -> CgroupPerm:
    valid_cgroup_perms = get_args(CgroupPerm)
    if cgroup_perm not in valid_cgroup_perms:
        raise RenderError(
            f"Cgroup Permission [{cgroup_perm}] is not valid. Valid options are: [{', '.join(valid_cgroup_perms)}]"
        )
    return cast(CgroupPerm, cgroup_perm)


def valid_cgroup_or_raise(cgroup: str) -> Cgroup:
    valid_cgroup = get_args(Cgroup)
    if cgroup not in valid_cgroup:
        raise RenderError(f"Cgroup [{cgroup}] is not valid. Valid options are: [{', '.join(valid_cgroup)}]")
    return cast(Cgroup, cgroup)


def valid_ulimit_or_raise(name: str, soft: int, hard: int) -> UlimitName:
    valid_ulimits = get_args(UlimitName)
    if name not in valid_ulimits:
        raise RenderError(f"Ulimit [{name}] is not valid. Valid options are: [{', '.join(valid_ulimits)}]")
    for kind, value in (("soft", soft), ("hard", hard)):
        # -1 is unlimited
        if not isinstance(value, int) or isinstance(value, bool) or value < -1:
            raise RenderError(f"Ulimit [{name}] {kind} limit [{value}] must be an integer of -1 (unlimited) or more")
    if hard != -1 and (soft == -1 or soft > hard):
        raise RenderError(f"Ulimit [{name}] soft limit [{soft}] cannot be higher than the hard limit [{hard}]")
    return cast(UlimitName, name)


def valid_device_cgroup_rule_or_raise(dev_grp_rule: str):
    parts = dev_grp_rule.split(" ")
    if len(parts) != 3:
        raise RenderError(
            f"Device Group Rule [{dev_grp_rule}] is not valid. Expected format is [<type> <major>:<minor> <permission>]"
        )

    valid_types = ("a", "b", "c")
    if parts[0] not in valid_types:
        raise RenderError(
            f"Device Group Rule [{dev_grp_rule}] is not valid. Expected type to be one of [{', '.join(valid_types)}]"
            f" but got [{parts[0]}]"
        )

    major_minor = parts[1].split(":")
    if len(major_minor) != 2:
        raise RenderError(
            f"Device Group Rule [{dev_grp_rule}] is not valid. Expected format is [<type> <major>:<minor> <permission>]"
        )

    major, minor = major_minor
    for part in (major, minor):
        if part != "*" and not part.isdigit():
            raise RenderError(
                f"Device Group Rule [{dev_grp_rule}] is not valid. Expected major and minor to be digits"
                f" or [*] but got [{major}] and [{minor}]"
            )

    valid_cgroup_perm_or_raise(parts[2])

    return dev_grp_rule


def allowed_dns_opt_or_raise(dns_opt: str):
    disallowed_dns_opts = []
    if dns_opt in disallowed_dns_opts:
        raise RenderError(f"DNS Option [{dns_opt}] is not allowed to added.")
    return dns_opt


def valid_http_path_or_raise(path: str):
    path = _valid_path_or_raise(path)
    return path


def valid_fs_path_or_raise(path: str):
    # There is no reason to allow / as a path,
    # either on host or in a container side.
    if path == "/":
        raise RenderError(f"Path [{path}] cannot be [/]")
    path = _valid_path_or_raise(path)
    return path


def is_allowed_path(input_path: str, is_ix_volume: bool = False) -> bool:
    """
    Validates that the given path (after resolving symlinks) is not
    one of the restricted paths, within those restricted directories
    or a parent of them (which would expose them too).

    Returns True if the path is allowed, False otherwise.
    """
    # Resolve the path to avoid symlink bypasses
    return _is_allowed_real_path(Path(input_path).resolve(), is_ix_volume)


def _is_allowed_real_path(real_path: Path, is_ix_volume: bool) -> bool:
    if real_path in RESTRICTED_DEVICES:
        return False

    for restricted in RESTRICTED if not is_ix_volume else [r for r in RESTRICTED if r != Path("/mnt/.ix-apps")]:
        if real_path.is_relative_to(restricted) or restricted.is_relative_to(real_path):
            return False

    return real_path not in RESTRICTED_IN


def allowed_fs_host_path_or_raise(path: str, is_ix_volume: bool = False) -> tuple[str, str]:
    """Returns the path and its resolved path.

    The path is what gets rendered, the resolved one is only for checks (it is resolved on the
    machine that renders, the system on TrueNAS, so it differs on others)."""
    real_path = Path(path).resolve()
    if not _is_allowed_real_path(real_path, is_ix_volume):
        raise RenderError(f"Path [{path}] is not allowed to be mounted.")
    return path, str(real_path)


def _valid_path_or_raise(path: str):
    if path == "":
        raise RenderError(f"Path [{path}] cannot be empty")
    if not path.startswith("/"):
        raise RenderError(f"Path [{path}] must start with /")
    if "//" in path:
        raise RenderError(f"Path [{path}] cannot contain [//]")
    if any(part in (".", "..") for part in path.split("/")):
        raise RenderError(f"Path [{path}] cannot contain [.] or [..] components")
    return path


def allowed_device_or_raise(path: str):
    disallowed_devices = ["/dev/dri", "/dev/kfd", "/dev/bus/usb", "/dev/snd", "/dev/net/tun"]
    if path in disallowed_devices:
        raise RenderError(f"Device [{path}] is not allowed to be manually added.")
    return path


def unrestricted_device_or_raise(path: str) -> str:
    """Returns the device's resolved path.

    Unlike allowed_device_or_raise, this applies to the devices the lib adds too."""
    real_path = Path(path).resolve()
    if real_path in RESTRICTED_DEVICES:
        raise RenderError(f"Device [{path}] is not allowed.")
    return str(real_path)


def valid_network_mode_or_raise(mode: str, containers: list[str]):
    valid_modes = ("host", "none")
    if mode in valid_modes:
        return mode

    if mode.startswith("service:"):
        if mode[8:] not in containers:
            raise RenderError(f"Service [{mode[8:]}] not found")
        return mode

    raise RenderError(
        f"Invalid network mode [{mode}]. Valid options are: [{', '.join(valid_modes)}] or [service:<name>]"
    )


def valid_restart_policy_or_raise(policy: str, maximum_retry_count: int = 0) -> RestartPolicyName:
    valid_restart_policies = get_args(RestartPolicyName)
    if policy not in valid_restart_policies:
        raise RenderError(
            f"Restart policy [{policy}] is not valid. Valid options are: [{', '.join(valid_restart_policies)}]"
        )
    if policy != "on-failure" and maximum_retry_count != 0:
        raise RenderError("Maximum retry count can only be set for [on-failure] restart policy")

    if maximum_retry_count < 0:
        raise RenderError("Maximum retry count must be a positive integer")

    return cast(RestartPolicyName, policy)


def valid_cap_or_raise(cap: str) -> Capability:
    valid_caps = get_args(Capability)
    if cap not in valid_caps:
        raise RenderError(f"Capability [{cap}] is not valid. Valid options are: [{', '.join(valid_caps)}]")

    return cast(Capability, cap)
