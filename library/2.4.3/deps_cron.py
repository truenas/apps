from typing import TYPE_CHECKING, NotRequired, TypedDict

if TYPE_CHECKING:
    from .render import Render


from .deps_container import DepConfig, DepContainer
from .error import RenderError


class TasksConfig(TypedDict):
    schedule: str
    command: str


class CronConfig(DepConfig):
    image_selector: NotRequired[str]
    tasks: list[TasksConfig]


SUPPORTED_REPOS = ["ixsystems/cron", "ghcr.io/truenas/containers/cron"]


class CronContainer(DepContainer):
    def __init__(self, render_instance: "Render", name: str, config: CronConfig):
        image = config.get("image_selector") or "cron_image"
        super().__init__(render_instance, "cron", name, image, SUPPORTED_REPOS, config)
        self._config = config

        self.set_user(*self._get_run_as())
        self.deploy.resources.set_profile("low")
        self.environment.add_env("METRICS_PORT", 8080)
        self.healthcheck.set_test("curl", {"port": 8080, "path": "/health"})

        if not self._config.get("tasks"):
            raise RenderError("Cron tasks not defined")

        crontasks = []
        for task in self._config["tasks"]:
            sched = task["schedule"].split(" ")
            if len(sched) != 5:
                raise RenderError("Invalid cron schedule")
            crontasks.append(f"{task['schedule']} {task['command']}")

        self.configs.add("crontasks", "\n".join(crontasks), "/crontasks")
