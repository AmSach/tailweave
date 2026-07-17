# Tail Latency Is the Product of Your Slowest Dependency

A fan-out endpoint can look healthy in average latency while users experience timeouts. The reason is simple: when one request calls three services in parallel, the response waits for the slowest branch. Add retries, and failed branches may succeed more often while p95 and p99 get worse.

I built TailWeave, a zero-dependency Python simulator, to make that trade-off measurable before changing a retry policy.

```bash
python3 tailweave.py --requests 1000 --retries 2 --seed 42
```

The simulator models three branches with different latency, jitter, and failure rates. It runs each branch independently, adds fixed backoff for retries, and reports success rate plus p50/p95/p99/max latency. A fixed seed makes the comparison reproducible:

```bash
python3 tailweave.py --retries 0 --seed 42
python3 tailweave.py --retries 2 --seed 42
```

The important result is not a universal number. It is the shape of the trade-off. More retries can raise success rate, but each retry gives the slowest branch another chance to dominate the request. A retry policy should therefore have an explicit latency budget, not only a target error rate.

TailWeave is deliberately honest about scope. It does not model queues, shared pools, correlated outages, hedged requests, or real trace distributions. That makes it unsuitable as a load-testing replacement, but useful as a small reasoning tool and a base for adding one of those effects.

The code is MIT licensed and uses only the Python standard library. The next useful extension is importing observed latency histograms instead of using uniform jitter.
