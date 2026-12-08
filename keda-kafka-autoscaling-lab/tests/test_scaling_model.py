import pytest

from model.scaling_model import desired_replicas, simulate


@pytest.mark.parametrize(
    "lag,expected",
    [(0, 0), (1, 1), (5_000, 1), (10_000, 1), (10_001, 2), (50_000, 5), (100_000, 10), (900_000, 10)],
)
def test_formula_matches_manifest_comments(lag, expected):
    assert desired_replicas(lag, 10_000, 0, 10) == expected


def test_min_replicas_floor():
    assert desired_replicas(0, 10_000, 2, 10) == 2


def test_rejects_bad_input():
    with pytest.raises(ValueError):
        desired_replicas(-1, 10_000, 0, 10)
    with pytest.raises(ValueError):
        desired_replicas(10, 0, 0, 10)


def test_never_exceeds_cap_and_always_drains():
    r = simulate(100_000, 100, 10_000, 10)
    assert r.peak_replicas == 10
    assert 0 < r.seconds_to_drain < 3600
    assert all(n <= 10 for _, n, _ in r.timeline)


def test_scale_to_zero_waits_for_cooldown():
    r = simulate(100_000, 100, 10_000, 10, cooldown_period=300)
    assert r.seconds_to_zero - r.seconds_to_drain >= 300


def test_shorter_cooldown_reaches_zero_sooner():
    slow = simulate(100_000, 100, 10_000, 10, cooldown_period=300)
    fast = simulate(100_000, 100, 10_000, 10, cooldown_period=30)
    assert fast.seconds_to_zero < slow.seconds_to_zero


def test_higher_threshold_means_fewer_pods_and_slower_drain():
    tight = simulate(100_000, 100, 10_000, 10)
    loose = simulate(100_000, 100, 40_000, 10)
    assert loose.peak_replicas < tight.peak_replicas
    assert loose.seconds_to_drain > tight.seconds_to_drain
