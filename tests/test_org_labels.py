import importlib

import pytest

from corpus_api import main
from learning_corpus_pipeline import config


@pytest.fixture
def reload_main(monkeypatch):
    def load(value):
        if value is None:
            monkeypatch.delenv("SMART_AGENTS_EXTRA_ORGS", raising=False)
        else:
            monkeypatch.setenv("SMART_AGENTS_EXTRA_ORGS", value)
        return importlib.reload(main).VALID_ORGS

    yield load
    monkeypatch.undo()
    importlib.reload(main)


def test_only_generic_labels_are_accepted_by_default(reload_main):
    assert reload_main(None) == ("NEB", "personal", "cross")


def test_extra_labels_come_from_the_environment(reload_main):
    assert reload_main(" Acme, ,Globex ") == ("NEB", "personal", "cross", "Acme", "Globex")


def test_explicit_org_wins_over_the_host_default(monkeypatch, tmp_path):
    monkeypatch.setenv("HOST_ROLE", "mac")
    monkeypatch.setenv("SMART_AGENTS_ORG", "Acme")
    monkeypatch.setenv("SMART_AGENTS_STATE_DIR", str(tmp_path))
    assert config.Config.from_env().org == "Acme"
