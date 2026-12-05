"""The suite must not depend on deployment variables inherited from the developer's shell or a container.

Regression: loading the Render secrets (IR_ACCESS_TOKEN, ...) into a shell to run verify_deployment.py made the API
tests fail, because `integrationrescue.api` read them at import time and every request then needed an access code.
"""

import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]

# Obviously fake values: they must never be mistaken for, or replaced by, real secrets.
DUMMY_DEPLOY_ENV = {
    "IR_DEMO_MODE": "1",
    "IR_ACCESS_TOKEN": "dummy-access-token-not-real-0001",
    "IR_ADMIN_TOKEN": "dummy-admin-token-not-real-0002",
    "IR_PROVIDER": "gemini",
    "IR_TRUST_PROXY": "1",
    "IR_MAX_LIVE_INCIDENTS_PER_DAY": "0",
    "GEMINI_API_KEY": "dummy-gemini-key-not-real-0003",
    "ANTHROPIC_API_KEY": "dummy-anthropic-key-not-real-0004",
}


def test_this_process_runs_with_a_scrubbed_environment():
    from integrationrescue import api

    assert not api.SETTINGS.demo_mode and not api.SETTINGS.access_required
    assert api.SETTINGS.default_provider == "deterministic"
    assert not any(k in os.environ for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY"))
    assert os.environ["IR_SKIP_DOTENV"] == "1"


def test_api_tests_pass_with_inherited_deployment_variables():
    env = {**os.environ, **DUMMY_DEPLOY_ENV}
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=",
         "tests/integration/test_api.py::test_full_flow_through_api",
         "tests/integration/test_api.py::test_rejects_bad_requests",
         "tests/unit/test_env_isolation.py::test_this_process_runs_with_a_scrubbed_environment"],
        cwd=BACKEND, env=env, capture_output=True, text=True, timeout=300,
    )
    log = out.stdout + out.stderr
    # Report the outcome without echoing the dummy secrets back.
    for value in DUMMY_DEPLOY_ENV.values():
        if len(value) > 8:
            log = log.replace(value, "<dummy>")
    assert out.returncode == 0, log[-3000:]
    assert "3 passed" in log, log[-3000:]
    for name in ("IR_ACCESS_TOKEN", "IR_ADMIN_TOKEN", "GEMINI_API_KEY", "ANTHROPIC_API_KEY"):
        assert DUMMY_DEPLOY_ENV[name] not in out.stdout + out.stderr
