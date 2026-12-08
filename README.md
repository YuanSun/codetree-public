# keda-kafka-autoscaling-lab

A local lab for watching [KEDA](https://keda.sh)'s Kafka scaler scale a consumer Deployment on **consumer-group lag**, including scale-to-zero, plus a small model of what the scaler *should* do to compare against.

Everything runs in minikube. No cloud account, no real data: the producer sends the integers 1 to 100,000.

## Problem

CPU-based autoscaling is the wrong signal for a queue consumer. A consumer stuck on a slow downstream call looks idle, and a healthy one can run hot without falling behind. Lag (end offset minus committed offset) measures the thing you care about: how far behind the stream you are. This lab makes the lag-to-replicas relationship visible and lets you break it.

## Architecture

```mermaid
flowchart LR
    P[Producer Job<br/>100k messages] --> K[(Kafka<br/>orders-topic, 10 partitions)]
    K --> C[Consumer Deployment<br/>~100 msg/s per pod]
    KEDA[KEDA operator] -- "poll lag every 15 s" --> K
    KEDA -- "creates / drives" --> H[HPA<br/>external metric]
    H -- "scales 0..10" --> C
    C -- commits offsets --> K
```

`desiredReplicas = ceil(totalLag / lagThreshold)`, clamped to `[0, 10]`. Ten is the partition count: more consumers than partitions would sit idle.

## Run it

Needs `minikube`, `kubectl`, `helm`, and 4 CPUs / 8 GB free.

```bash
make up      # cluster, Kafka, KEDA, consumer at 0 replicas, ScaledObject
make load    # 100,000 messages -> lag -> scale-up
make watch   # pods, HPA, lag and ScaledObject status, refreshed every 10 s
```

Tear down with `make down`. Without a cluster, `make test` runs the static checks and the model.

## What the model predicts

`python -m model.scaling_model` simulates 100,000 messages of lag, 100 msg/s per pod, 15 s polling, 300 s cooldown. **These are model outputs, not measurements.**

| `lagThreshold` | Peak pods | Lag drained | Back to 0 pods |
|---|---|---|---|
| 1,000 | 10 | 99 s | 405 s |
| 5,000 | 10 | 174 s | 480 s |
| **10,000 (default)** | 10 | 279 s | 585 s |
| 20,000 | 5 | 444 s | 750 s |
| 40,000 | 3 | 654 s | 960 s |

The default is 2.8x slower to drain than holding 10 pods (100 s). Replicas are proportional to *remaining* lag, so as lag falls the scaler removes pods, and the last 10,000 messages drain on one. That is the main thing to look for on a real cluster. A lower threshold buys drain time with pods; the right value depends on what a late message costs.

## Design decisions and trade-offs

- **Scale on lag, cap at partitions.** Lag tracks backlog directly. The cap avoids paying for idle consumers, but it also means throughput can only be raised past 10 pods by adding partitions, which cannot be undone.
- **Scale to zero.** Saves cost when idle; the price is a cold start (image pull, rebalance) on the first message after quiet. The 300 s `cooldownPeriod` only governs 1 → 0. Between N and 1 the HPA's own stabilization window decides.
- **`kafka-console-consumer` as the workload.** It needs no custom image, so the lab is about the scaler, not an app. The `awk | sleep 0.01` stage sets a repeatable ~100 msg/s per pod. A real consumer would commit offsets after processing, not on a timer.
- **One placeholder, rendered with `sed`.** The broker address is `${KAFKA_BOOTSTRAP}` (default: the in-cluster service). `sed` rather than `envsubst` so it works on stock macOS.
- **Pinned versions.** KEDA 2.14.0, Confluent images 7.5.0, chart 0.6.1.

## What is tested

`make test` (CI runs it) checks 32 things with no cluster:

- model formula, cap, scale-to-zero timing and threshold behaviour
- the ScaledObject targets the Deployment that exists, in the same namespace
- consumer group and topic agree across the producer, consumer and trigger
- `maxReplicaCount` does not exceed the partition count in the install script
- no hard-coded IPs or unrendered placeholders; scripts pass `bash -n` and shellcheck

## Not verified

- **The scripts have not been run end to end since the broker address changed.** The original manifests used a host-network address specific to one laptop. This version points at the in-cluster Kafka service instead. That is the standard address, but it needs a run on a real cluster before you rely on it.
- The model's numbers have not been compared with a live run (see Experiment 7 in [EXPERIMENTS.md](EXPERIMENTS.md)).
- Manifests are not schema-validated against the KEDA CRD.

## What I'd do next

- Run `make up && make load` in CI on `kind` and publish measured numbers next to the model's.
- Replace the archived `cp-helm-charts` with Strimzi in KRaft mode.
- Swap the console consumer for a small Java consumer with manual offset commits after processing and idempotent writes, then repeat Experiment 6 with a real commit bug.
- Export lag and replica count to Prometheus and plot the scale-up and tail.

[EXPERIMENTS.md](EXPERIMENTS.md) has seven guided experiments (threshold tuning, scale-to-zero timing, the HPA behind KEDA, the partition ceiling, a consumer that never commits).

MIT licensed.
