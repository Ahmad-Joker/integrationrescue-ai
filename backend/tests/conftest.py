import os

import pytest

# Tests must not depend on the developer's shell or a deployment environment. `integrationrescue.api` reads its
# settings at import time, so an inherited IR_DEMO_MODE / IR_ACCESS_TOKEN (for example after loading the Render
# secrets to run verify_deployment.py) would silently turn every API test into an authenticated public demo, and an
# inherited model key could make tests reach a paid provider. Scrub them here, before any app module is imported.
# Tests that exercise configuration or authentication set their own values with monkeypatch.
PROVIDER_KEYS = ("GEMINI_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")


def scrub_inherited_env(environ=os.environ) -> list[str]:
    """Remove every IR_* setting and model key; returns the removed names (never their values)."""
    removed = sorted(k for k in environ if k.startswith("IR_") or k in PROVIDER_KEYS)
    for k in removed:
        del environ[k]
    environ["IR_SKIP_DOTENV"] = "1"  # never load the developer's real .env (and API key) into tests
    return removed


INHERITED_ENV_REMOVED = scrub_inherited_env()

from integrationrescue.agent.orchestrator import IncidentService  # noqa: E402
from integrationrescue.agent.store import Store  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_var(tmp_path, monkeypatch):
    # Re-scrub per test (monkeypatch restores afterwards) so one test's environment cannot leak into the next.
    for k in [k for k in os.environ if (k.startswith("IR_") and k != "IR_SKIP_DOTENV") or k in PROVIDER_KEYS]:
        monkeypatch.delenv(k)
    monkeypatch.setenv("IR_SKIP_DOTENV", "1")
    monkeypatch.setenv("IR_VAR_DIR", str(tmp_path / "var"))
    monkeypatch.setenv("IR_PROVIDER", "deterministic")
    monkeypatch.setenv("IR_EVIDENCE_DIR", str(tmp_path / "evidence"))
    return tmp_path / "var"


@pytest.fixture
def svc(isolated_var):
    return IncidentService(Store())
