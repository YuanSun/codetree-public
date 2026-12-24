# codetree-public

Two small, tested infrastructure and AI-tooling projects, plus a folder of small piano study tools. Every dataset is synthetic and every secret comes from the environment.

| Project | What it is | Stack | CI |
|---|---|---|---|
| [`mcp-servers`](mcp-servers) | Four MCP servers: guarded read-only Postgres, semantic search over a Markdown vault, an Obsidian REST client, and a browser bridge that only sees tabs you share | Python, Node, Postgres, pgvector | `mcp-servers` workflow |
| [`keda-kafka-autoscaling-lab`](keda-kafka-autoscaling-lab) | Local lab for KEDA scaling a Kafka consumer on lag, with a model of the expected behaviour to compare against | Kubernetes, KEDA, Kafka, Python | `keda-kafka-autoscaling-lab` workflow |
| [`piano-study-tools`](piano-study-tools) | Small offline HTML tools for piano study, starting with a legato-thirds fingering chart | HTML, JavaScript | none |

Each folder has its own README with how to run it, design trade-offs, what is and is not tested, and next steps. MIT licensed.

## Published pages

The `pages` workflow publishes [`docs`](docs) and the [`piano-study-tools`](piano-study-tools) pages to [GitHub Pages](https://yuansun.github.io/codetree-public/):

- [Legato thirds fingering chart](https://yuansun.github.io/codetree-public/piano-study-tools/legato-thirds/)
- [M5 Pro vs M1 Max: oMLX long-context notes](https://yuansun.github.io/codetree-public/local-llm-long-context-benchmark/)
