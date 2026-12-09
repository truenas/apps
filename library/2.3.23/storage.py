# Keeps the annotations below unevaluated, so ReadOnly is only needed by type checkers.
# Python 3.11 has no typing.ReadOnly, and typing_extensions is not guaranteed at runtime
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Literal, NotRequired, TypedDict

if TYPE_CHECKING:
    from typing_extensions import ReadOnly

    from .container import Container
    from .render import Render

from .error import RenderError
from .validations import valid_fs_path_or_raise
from .volume_mount import VolumeMount

# The storage configs come from the user's values, so every field is ReadOnly.
# This lets apps pass their own narrower values types (e.g. a type with only "ix_volume" and "host_path")


class IxStorageTmpfsConfig(TypedDict):
    size: ReadOnly[NotRequired[int]]
    mode: ReadOnly[NotRequired[str]]
    uid: ReadOnly[NotRequired[int]]
    gid: ReadOnly[NotRequired[int]]
    exec: ReadOnly[NotRequired[bool]]


# Filled by the UI's ACL editor and middleware, the library only reads "path" from it
AclConfig = Mapping[str, Any]


class IxStorageHostPathConfig(TypedDict):
    path: ReadOnly[NotRequired[str]]  # Either this or acl.path must be set
    acl_enable: ReadOnly[NotRequired[bool]]
    acl: ReadOnly[NotRequired[AclConfig]]
    create_host_path: ReadOnly[NotRequired[bool]]
    propagation: ReadOnly[NotRequired[Literal["shared", "slave", "private", "rshared", "rslave", "rprivate"]]]
    auto_permissions: ReadOnly[NotRequired[bool]]  # Only when acl_enable is false


class IxStorageIxVolumeConfig(TypedDict):
    dataset_name: ReadOnly[str]
    acl_enable: ReadOnly[NotRequired[bool]]
    acl_entries: ReadOnly[NotRequired[AclConfig]]
    create_host_path: ReadOnly[NotRequired[bool]]
    propagation: ReadOnly[NotRequired[Literal["shared", "slave", "private", "rshared", "rslave", "rprivate"]]]
    auto_permissions: ReadOnly[NotRequired[bool]]  # Only when acl_enable is false


class IxStorageVolumeConfig(TypedDict):
    volume_name: ReadOnly[NotRequired[str]]
    nocopy: ReadOnly[NotRequired[bool]]
    auto_permissions: ReadOnly[NotRequired[bool]]


class IxStorageNfsConfig(TypedDict):
    server: ReadOnly[str]
    path: ReadOnly[str]
    options: ReadOnly[NotRequired[Sequence[str]]]


class IxStorageCifsConfig(TypedDict):
    server: ReadOnly[str]
    path: ReadOnly[str]
    username: ReadOnly[str]
    password: ReadOnly[str]
    domain: ReadOnly[NotRequired[str]]
    options: ReadOnly[NotRequired[Sequence[str]]]


IxStorageVolumeLikeConfigs = IxStorageVolumeConfig | IxStorageNfsConfig | IxStorageCifsConfig | IxStorageTmpfsConfig
IxStorageBindLikeConfigs = IxStorageHostPathConfig | IxStorageIxVolumeConfig
IxStorageLikeConfigs = IxStorageBindLikeConfigs | IxStorageVolumeLikeConfigs


class IxStorage(TypedDict):
    type: ReadOnly[Literal["ix_volume", "host_path", "nfs", "cifs", "tmpfs", "volume", "anonymous", "temporary"]]
    read_only: ReadOnly[NotRequired[bool]]

    ix_volume_config: ReadOnly[NotRequired[IxStorageIxVolumeConfig]]
    host_path_config: ReadOnly[NotRequired[IxStorageHostPathConfig]]
    tmpfs_config: ReadOnly[NotRequired[IxStorageTmpfsConfig]]
    volume_config: ReadOnly[NotRequired[IxStorageVolumeConfig]]
    nfs_config: ReadOnly[NotRequired[IxStorageNfsConfig]]
    cifs_config: ReadOnly[NotRequired[IxStorageCifsConfig]]


class Storage:
    def __init__(self, render_instance: Render, container_instance: Container):
        self._container_instance = container_instance
        self._render_instance = render_instance
        self._volume_mounts: set[VolumeMount] = set()

    def add(self, mount_path: str, config: IxStorage):
        mount_path = valid_fs_path_or_raise(mount_path)
        if self.is_defined(mount_path):
            raise RenderError(f"Mount path [{mount_path}] already used for another volume mount")
        if self._container_instance._tmpfs.is_defined(mount_path):
            raise RenderError(f"Mount path [{mount_path}] already used for another volume mount")

        volume_mount = VolumeMount(self._render_instance, mount_path, config)
        self._volume_mounts.add(volume_mount)

    def is_defined(self, mount_path: str):
        return mount_path in [m.mount_path for m in self._volume_mounts]

    def _add_docker_socket(self, mount_path: str = ""):
        mount_path = valid_fs_path_or_raise(mount_path)
        cfg: IxStorage = {
            "type": "host_path",
            "read_only": True,
            "host_path_config": {"path": "/var/run/docker.sock", "create_host_path": False},
        }
        self.add(mount_path, cfg)

    def _add_udev(self, mount_path: str = "", subpath: str = ""):
        host_path = "/run/udev"
        if subpath:
            if subpath.startswith("/") or ".." in subpath.split("/"):
                raise RenderError(f"Expected [subpath] to be a relative path without [..], got [{subpath}]")
            host_path = f"{host_path}/{subpath.rstrip('/')}"
        host_path = valid_fs_path_or_raise(host_path)
        mount_path = valid_fs_path_or_raise(mount_path or host_path)
        cfg: IxStorage = {
            "type": "host_path",
            "read_only": True,
            "host_path_config": {"path": host_path, "create_host_path": False},
        }
        self.add(mount_path, cfg)

    def _add_utmp(self, mount_path: str = ""):
        mount_path = valid_fs_path_or_raise(mount_path)
        cfg: IxStorage = {
            "type": "host_path",
            "read_only": True,
            "host_path_config": {"path": "/var/run/utmp", "create_host_path": False},
        }
        self.add(mount_path, cfg)

    def _add_dbus(self, mount_path: str = ""):
        mount_path = valid_fs_path_or_raise(mount_path)
        cfg: IxStorage = {
            "type": "host_path",
            "read_only": True,
            "host_path_config": {"path": "/run/dbus", "create_host_path": False},
        }
        self.add(mount_path, cfg)

    def has_mounts(self) -> bool:
        return bool(self._volume_mounts)

    def render(self):
        return [vm.render() for vm in sorted(self._volume_mounts, key=lambda vm: vm.mount_path)]
