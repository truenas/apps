from collections.abc import Mapping
import copy
import os
import sys
from typing import Any

from .configs import Configs
from .container import Container
from .deps import Deps
from .docker_client import DockerClient
from .error import RenderError
from .functions import Functions
from .networks import Networks
from .notes import Notes
from .portals import Portals
from .truenas_client import TNClient
from .volumes import Volumes


class ExitOnRenderError:
    # Checked by marker, not by class: a later render's library copy has its own ExitOnRenderError class
    ix_render_error_hook = True

    def __init__(self, previous_excepthook):
        self.previous_excepthook = previous_excepthook

    def __call__(self, exc_type, exc, tb):
        if getattr(exc_type, "ix_render_error", False):
            print(exc, file=sys.stderr)
            sys.exit(os.EX_CONFIG)
        self.previous_excepthook(exc_type, exc, tb)


def install_render_error_hook():
    # Installed once per process. A process that renders many times (the catalog validation) loads a fresh copy
    # of the library per render, wrapping the hook each time would chain one hook (and one library copy) per render.
    if not getattr(sys.excepthook, "ix_render_error_hook", False):
        sys.excepthook = ExitOnRenderError(sys.excepthook)


class Render:
    def __init__(self, values: Mapping[str, Any]):
        # The template calls into the library from its first line to its last, so a RenderError can be
        # raised anywhere in between. The hook handles whatever is left uncaught when the render process ends.
        # A RenderError is a user facing configuration error: show only its message (no traceback) and exit
        # with EX_CONFIG, the same way the migration scripts refuse a blocked upgrade.
        install_render_error_hook()

        self._containers: dict[str, Container] = {}
        # Container name -> its helper that finishes the setup after it starts
        self.init_containers: dict[str, Container] = {}
        self.values = values
        # Make a copy after we inject the images
        self._original_values = copy.deepcopy(self.values)

        self.deps: Deps = Deps(self)

        self.client: TNClient = TNClient(render_instance=self)
        self.docker: DockerClient = DockerClient(render_instance=self)

        self.configs = Configs(render_instance=self)
        self.funcs = Functions(render_instance=self).func_map()
        self.portals: Portals = Portals(render_instance=self)
        self.notes: Notes = Notes(render_instance=self)
        self.networks: Networks = Networks(render_instance=self)
        self.volumes = Volumes(render_instance=self)

        self._auto_add_networks()

    def _auto_add_networks(self):
        networks = self.values.get("network", {}).get("networks", [])
        if not networks:
            return

        for network in networks:
            self.networks.register(network["name"])

    def container_names(self):
        return list(self._containers.keys())

    def add_container(self, name: str, image: str):
        container = Container(self, name.strip(), image)
        self.register_container(container)
        return container

    def register_container(self, container: Container):
        name = container.name()
        if not name:
            raise RenderError("Container name cannot be empty")
        if name in self._containers:
            raise RenderError(f"Container {name} already exists.")
        self._containers[name] = container

    def render(self):
        if self.values != self._original_values:
            raise RenderError("Values have been modified since the renderer was created.")

        if not self._containers:
            raise RenderError("No containers added.")

        action_required = False
        if self.notes.has_deprecations() or self.notes.has_warnings():
            action_required = True

        result: dict = {
            "x-notes": self.notes.render(),
            "x-portals": self.portals.render(),
            "x-action-required": action_required,
            "services": {c._name: c.render() for c in self._containers.values()},
        }

        # Only for the metadata generator, which keeps the app's README in sync with it
        if os.environ.get("IX_RENDER_README") == "1":
            result["x-readme"] = {"risks": self.notes.readme_risks()}
            result["x-host-mounts"] = self.notes.readme_host_mounts()

        # Make sure that after services are rendered
        # there are no labels that target a non-existent container
        # This is to prevent typos
        for label in self.values.get("labels", []):
            for c in label.get("containers", []):
                if c not in self.container_names():
                    raise RenderError(f"Label [{label['key']}] references container [{c}] which does not exist")

        if self.volumes.has_volumes():
            result["volumes"] = self.volumes.render()

        if self.configs.has_configs():
            result["configs"] = self.configs.render()

        if self.networks.has_items():
            result["networks"] = self.networks.render()

        return result
