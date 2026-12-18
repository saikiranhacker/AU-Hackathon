"""Shared fixtures: a sample AU site served locally, crawled into a throw-away data dir.

DATA_DIR is set (and pre-crawled) before app.main is imported, so API tests use a ready index without a startup crawl.
"""
import os
import tempfile
from pathlib import Path

_API_DIR = Path(tempfile.mkdtemp(prefix="sahayak-api-"))
os.environ["DATA_DIR"] = str(_API_DIR)  # must precede any `app` import: config reads the environment once
os.environ["ADMIN_KEY"] = "test-admin"
os.environ["SITE_ID"] = "au-demo"
os.environ["CORPUS"] = "sample"  # tests assert against the invented sample site, not the real snapshot
os.environ["LLM_ENABLED"] = "0"  # tests assert the deterministic extractive wording

import pytest  # noqa: E402

from app.ingest.indexer import IndexStore, run_crawl  # noqa: E402
from app.sample_server import start_sample_server  # noqa: E402

_srv, _base = start_sample_server()
_store = IndexStore(_API_DIR)
run_crawl(_store, [_base + "/site/sitemap.xml"])


@pytest.fixture(scope="session")
def site_base():
    return _base


@pytest.fixture(scope="session")
def store():
    return _store


@pytest.fixture(scope="session")
def pipeline(store):
    from app.pipeline import Pipeline
    return Pipeline(store)


def _make_ask(pipe):
    from app.runtime import SessionManager
    sm = SessionManager("test")

    def _ask(*turns, lang=None):
        """Answer to the last turn; all turns share one session so follow-ups keep context."""
        _, sess, _ = sm.issue("t")
        resp = None
        for t in turns:
            resp = pipe.answer(sess, t, lang)
        return resp

    return _ask


@pytest.fixture()
def ask(pipeline):
    return _make_ask(pipeline)


@pytest.fixture()
def ask_factory():
    from app.pipeline import Pipeline
    return lambda store: _make_ask(Pipeline(store))
