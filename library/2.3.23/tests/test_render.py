import os
import sys

from base.error import RenderError
from base.render import Render
import pytest


def test_values_cannot_be_modified(render):
    render.values["test"] = "test"
    with pytest.raises(RenderError, match=r"Values have been modified since the renderer was created"):
        render.render()


def test_duplicate_containers(render, c1):
    with pytest.raises(RenderError, match=r"Container test_container already exists"):
        render.add_container("test_container", "test_image")


def test_no_containers(render):
    with pytest.raises(RenderError, match=r"No containers added"):
        render.render()


def test_excepthook_exits_on_render_error(monkeypatch, capsys, mock_values):
    # Restored after the test, so the hook installed by Render does not leak into other tests
    monkeypatch.setattr(sys, "excepthook", lambda *_: pytest.fail("previous hook must not be called"))
    Render(mock_values)
    with pytest.raises(SystemExit) as exc_info:
        sys.excepthook(RenderError, RenderError("Invalid port"), None)
    assert exc_info.value.code == os.EX_CONFIG
    assert capsys.readouterr().err == "Invalid port\n"


def test_excepthook_passes_other_errors(monkeypatch, mock_values):
    calls = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: calls.append(args))
    Render(mock_values)
    error = ValueError("boom")
    sys.excepthook(ValueError, error, None)
    assert calls == [(ValueError, error, None)]


def test_excepthook_installed_once(monkeypatch, mock_values):
    monkeypatch.setattr(sys, "excepthook", lambda *_: None)
    Render(mock_values)
    hook = sys.excepthook
    for _ in range(300):
        Render(mock_values)
    # Not one wrapper (and one library copy kept alive) per render
    assert sys.excepthook is hook


def test_excepthook_exits_on_render_error_from_another_library_copy(monkeypatch, capsys, mock_values):
    monkeypatch.setattr(sys, "excepthook", lambda *_: pytest.fail("previous hook must not be called"))
    Render(mock_values)

    # The RenderError of a library copy loaded by a later render, a different class
    class OtherCopyRenderError(Exception):
        ix_render_error = True

    with pytest.raises(SystemExit) as exc_info:
        sys.excepthook(OtherCopyRenderError, OtherCopyRenderError("Invalid port"), None)
    assert exc_info.value.code == os.EX_CONFIG
    assert capsys.readouterr().err == "Invalid port\n"
