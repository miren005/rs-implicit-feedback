import pytest
import yaml

from rsif.config import DeferredValueError, RunConfig, platform_path

S0 = {"contract": "S0", "filters": [{"name": "year_window", "years": None}],
      "split": {"cutoff": None, "order_by": "date_added"}, "model": {"backbone": None},
      "dev_values": {"split.cutoff": {"quantile": 0.8}, "filters.year_window.years": [2010, 2017],
                     "model.backbone": None}}
ARM = {"arm": "EX", "labels": {"policy": "all_positive"}, "dev_values": {}}


@pytest.fixture
def configs(tmp_path):
    (tmp_path / "S0.yaml").write_text(yaml.safe_dump(S0))
    (tmp_path / "EX.yaml").write_text(yaml.safe_dump(ARM))
    (tmp_path / "paths.yaml").write_text(yaml.safe_dump({"data_root": "C:/data/x", "artefacts_root": "C:/data/y"}))
    return tmp_path


def test_final_refuses_undecided(configs):
    with pytest.raises(DeferredValueError, match="split.cutoff"):
        RunConfig.load("EX", "final", configs)


def test_dev_fills_and_records(configs):
    cfg = RunConfig.load("EX", "dev", configs)
    assert cfg.require("split.cutoff") == {"quantile": 0.8}
    assert cfg.get("filters.year_window.years") == [2010, 2017]        # list items addressed by name
    assert cfg.dev_used == {"split.cutoff": {"quantile": 0.8}, "filters.year_window.years": [2010, 2017]}
    assert cfg.require("labels.policy") == "all_positive"               # arm merged on top of S0


def test_require_names_missing_decision(configs):
    cfg = RunConfig.load("EX", "dev", configs)
    assert "model.backbone" in cfg.unset
    with pytest.raises(DeferredValueError, match="model.backbone"):
        cfg.require("model.backbone")


def test_platform_path():
    p = platform_path("C:/data/goodreads")
    assert str(p).replace("\\", "/").endswith("data/goodreads")
