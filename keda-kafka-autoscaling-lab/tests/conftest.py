import pathlib
import subprocess

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent


def render(rel: str, bootstrap: str = "kafka.example.svc:9092") -> list[dict]:
    out = subprocess.run(
        ["bash", str(ROOT / "scripts" / "render.sh"), str(ROOT / rel)],
        check=True, capture_output=True, text=True,
        env={"KAFKA_BOOTSTRAP": bootstrap, "PATH": "/usr/bin:/bin:/usr/local/bin"},
    ).stdout
    return [d for d in yaml.safe_load_all(out) if d]


@pytest.fixture(scope="session")
def scaled_object():
    return render("keda/scaled-object.yaml")[0]


@pytest.fixture(scope="session")
def consumer():
    return render("apps/consumer/deployment.yaml")[0]


@pytest.fixture(scope="session")
def producer():
    return render("apps/producer/job.yaml")[0]
