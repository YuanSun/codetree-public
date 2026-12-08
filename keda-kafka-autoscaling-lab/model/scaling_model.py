"""A small model of what the ScaledObject should do, to check the lab against.

It reproduces the documented KEDA Kafka scaler formula and a coarse timeline:

    desired = clamp(ceil(total_lag / lag_threshold), min, max)

Deliberately NOT modelled: HPA scale-up rate limits, pod start-up time, rebalance
pauses, and uneven partition lag. Those are what the experiments in
EXPERIMENTS.md are for. Treat the output as the ideal case to compare against.
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass


def desired_replicas(lag: int, lag_threshold: int, min_replicas: int, max_replicas: int) -> int:
    if lag < 0 or lag_threshold <= 0:
        raise ValueError("lag must be >= 0 and lag_threshold > 0")
    return max(min_replicas, min(max_replicas, math.ceil(lag / lag_threshold)))


@dataclass(frozen=True)
class Result:
    seconds_to_drain: int
    seconds_to_zero: int
    peak_replicas: int
    timeline: list[tuple[int, int, int]]  # (t, replicas, lag)


def simulate(
    initial_lag: int,
    msgs_per_pod_per_sec: int,
    lag_threshold: int,
    max_replicas: int,
    polling_interval: int = 15,
    cooldown_period: int = 300,
    min_replicas: int = 0,
    horizon: int = 3600,
) -> Result:
    lag, replicas, peak = initial_lag, 0, 0
    drained_at = zero_at = -1
    idle_since: int | None = None
    timeline: list[tuple[int, int, int]] = []
    for t in range(horizon + 1):
        if t % polling_interval == 0:
            want = desired_replicas(lag, lag_threshold, min_replicas, max_replicas)
            if want > 0:
                replicas, idle_since = want, None
            elif replicas > 0:
                idle_since = t if idle_since is None else idle_since
                if t - idle_since >= cooldown_period:
                    replicas = min_replicas
        if t % 15 == 0:
            timeline.append((t, replicas, lag))
        peak = max(peak, replicas)
        lag = max(0, lag - replicas * msgs_per_pod_per_sec)
        if lag == 0 and drained_at < 0:
            drained_at = t
        if lag == 0 and replicas == min_replicas and drained_at >= 0 and zero_at < 0:
            zero_at = t
            break
    return Result(drained_at, zero_at, peak, timeline)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lag", type=int, default=100_000)
    ap.add_argument("--rate", type=int, default=100, help="messages per pod per second")
    ap.add_argument("--threshold", type=int, default=10_000)
    ap.add_argument("--max", type=int, default=10)
    ap.add_argument("--polling", type=int, default=15)
    ap.add_argument("--cooldown", type=int, default=300)
    a = ap.parse_args()
    r = simulate(a.lag, a.rate, a.threshold, a.max, a.polling, a.cooldown)
    print(f"lag={a.lag} rate={a.rate}/pod/s threshold={a.threshold} max={a.max}")
    print(f"peak replicas      : {r.peak_replicas}")
    print(f"lag drained at     : {r.seconds_to_drain}s")
    print(f"back to zero at    : {r.seconds_to_zero}s")
    print("t(s)  replicas  lag")
    for t, n, lag in r.timeline[:: max(1, len(r.timeline) // 12)]:
        print(f"{t:>4}  {n:>8}  {lag}")


if __name__ == "__main__":
    main()
