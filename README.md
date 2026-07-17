# TailWeave

TailWeave is a zero-dependency Python simulator for a common distributed-systems trap: a request fans out to several downstream services, and the slowest branch determines the user-visible latency. Retries can improve success rate while quietly making the tail much worse.

It models parallel fan-out, per-service latency and jitter, independent failures, fixed retry backoff, and reports p50/p95/p99 latency. It is a planning tool, not a production load generator.

## Quick start

```bash
python3 tailweave.py --requests 1000 --retries 2 --seed 42
python3 -m unittest discover -s tests -v
```

Example output:

```json
{
  "avg_attempts": 3.499,
  "max_ms": 541.214,
  "p50_ms": 205.328,
  "p95_ms": 345.67,
  "p99_ms": 419.112,
  "requests": 1000,
  "success_rate": 0.986
}
```

The simulator is deterministic for a fixed seed. Change `--retries` and compare the success-rate gain against p95/p99 growth.

## Model

Each branch runs independently. A request completes when the slowest branch completes; if any branch exhausts its retry budget, the request fails. A retry adds the configured backoff and another latency sample. Jitter and failure draws use a seeded pseudo-random generator so experiments are reproducible.

## Limitations

- Branches are simulated independently; there is no shared connection pool or queue.
- Latency distributions are uniform jitter around a fixed mean, not production traces.
- The model does not represent hedged requests, circuit breakers, rate limits, or correlated outages.

## License

MIT
