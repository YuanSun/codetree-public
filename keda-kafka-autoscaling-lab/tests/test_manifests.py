"""Static checks on the manifests and scripts. No cluster needed."""

import pathlib
import re
import shutil
import subprocess

import pytest

from model.scaling_model import desired_replicas

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = sorted((ROOT / "scripts").glob("*.sh"))


def test_no_unrendered_placeholders_or_hardcoded_ips(scaled_object, consumer, producer):
    for doc in (scaled_object, consumer, producer):
        text = str(doc)
        assert "${" not in text
        assert "kafka.example.svc:9092" in text
        assert not re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", text)


def test_unrendered_files_only_contain_the_one_placeholder():
    for rel in ("keda/scaled-object.yaml", "apps/consumer/deployment.yaml", "apps/producer/job.yaml"):
        found = set(re.findall(r"\$\{(\w+)\}", (ROOT / rel).read_text()))
        assert found == {"KAFKA_BOOTSTRAP"}, rel


def test_scale_target_matches_deployment(scaled_object, consumer):
    ref = scaled_object["spec"]["scaleTargetRef"]
    assert (ref["kind"], ref["name"]) == ("Deployment", consumer["metadata"]["name"])
    assert scaled_object["metadata"]["namespace"] == consumer["metadata"]["namespace"]


def test_consumer_group_and_topic_agree(scaled_object, consumer, producer):
    trig = scaled_object["spec"]["triggers"][0]
    assert trig["type"] == "kafka"
    cmd = consumer["spec"]["template"]["spec"]["containers"][0]["command"][-1]
    assert f"--group {trig['metadata']['consumerGroup']}" in cmd
    assert f"--topic {trig['metadata']['topic']}" in cmd
    assert f"--topic {trig['metadata']['topic']}" in producer["spec"]["template"]["spec"]["containers"][0]["command"][-1]


def test_max_replicas_does_not_exceed_partitions(scaled_object):
    script = (ROOT / "scripts" / "02-install-kafka.sh").read_text()
    partitions = int(re.search(r"--partitions (\d+)", script).group(1))
    assert scaled_object["spec"]["maxReplicaCount"] <= partitions


def test_scale_to_zero_configured(scaled_object):
    assert scaled_object["spec"]["minReplicaCount"] == 0
    assert scaled_object["spec"]["cooldownPeriod"] == 300


def test_documented_thresholds_hold(scaled_object):
    md = scaled_object["spec"]["triggers"][0]["metadata"]
    thr, cap = int(md["lagThreshold"]), scaled_object["spec"]["maxReplicaCount"]
    assert [desired_replicas(x, thr, 0, cap) for x in (5_000, 50_000, 100_000)] == [1, 5, 10]


def test_consumer_starts_at_zero_and_has_limits(consumer):
    assert consumer["spec"]["replicas"] == 0
    res = consumer["spec"]["template"]["spec"]["containers"][0]["resources"]
    assert "limits" in res and "requests" in res


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_script_syntax_and_strict_mode(script):
    subprocess.run(["bash", "-n", str(script)], check=True)
    if script.name != "env.sh":
        assert "set -euo pipefail" in script.read_text()


@pytest.mark.skipif(not shutil.which("shellcheck"), reason="shellcheck not installed")
def test_shellcheck():
    subprocess.run(["shellcheck", "-x", "-S", "warning", *map(str, SCRIPTS)], check=True)
