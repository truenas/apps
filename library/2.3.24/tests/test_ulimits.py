from base.error import RenderError
import pytest


def test_add_ulimits(render, c1):
    c1.ulimits.add("nproc", 1024)
    c1.ulimits.add("nofile", 1024, 65536)
    c1.ulimits.add("memlock", -1)
    output = render.render()
    assert output["services"]["test_container"]["ulimits"] == {
        "memlock": {"soft": -1, "hard": -1},
        "nofile": {"soft": 1024, "hard": 65536},
        "nproc": {"soft": 1024, "hard": 1024},
    }


def test_no_ulimits(render, c1):
    output = render.render()
    assert "ulimits" not in output["services"]["test_container"]


def test_add_ulimit_soft_below_unlimited_hard(render, c1):
    c1.ulimits.add("nofile", 65536, -1)
    output = render.render()
    assert output["services"]["test_container"]["ulimits"] == {"nofile": {"soft": 65536, "hard": -1}}


def test_add_duplicate_ulimit(c1):
    c1.ulimits.add("nofile", 1024)
    with pytest.raises(RenderError, match=r"Ulimit \[nofile\] already added"):
        c1.ulimits.add("nofile", 2048)


def test_add_invalid_ulimit(c1):
    with pytest.raises(RenderError, match=r"Ulimit \[as\] is not valid"):
        c1.ulimits.add("as", 1024)


@pytest.mark.parametrize("soft, hard", [(65536, 1024), (-1, 1024)])
def test_add_ulimit_soft_above_hard(c1, soft, hard):
    with pytest.raises(RenderError, match=r"Ulimit \[nofile\] soft limit \[.+\] cannot be higher than the hard limit"):
        c1.ulimits.add("nofile", soft, hard)


@pytest.mark.parametrize("soft, hard", [(-2, None), ("1024", None), (True, None), (1024, 2048.0)])
def test_add_ulimit_invalid_value(c1, soft, hard):
    with pytest.raises(RenderError, match=r"Ulimit \[nofile\] (soft|hard) limit \[.+\] must be an integer"):
        c1.ulimits.add("nofile", soft, hard)
