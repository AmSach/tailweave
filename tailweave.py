#!/usr/bin/env python3
"""Deterministic tail-latency simulator for retrying fan-out requests."""
from __future__ import annotations

import argparse
import json
import random
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Service:
    """One downstream service in a fan-out request."""

    name: str
    latency_ms: float
    jitter_ms: float
    failure_rate: float


@dataclass(frozen=True)
class Policy:
    """Retry policy applied independently to each downstream call."""

    max_retries: int = 2
    backoff_ms: float = 25.0


@dataclass(frozen=True)
class RequestResult:
    """One simulated request outcome."""

    success: bool
    total_latency_ms: float
    attempts: int
    branch_latencies_ms: tuple[float, ...]


def validate_service(service: Service) -> None:
    """Validate service parameters.

    Args:
        service: Service configuration to validate.

    Raises:
        ValueError: If a field is invalid.
    """
    if not service.name.strip():
        raise ValueError("service name must not be empty")
    if service.latency_ms < 0 or service.jitter_ms < 0:
        raise ValueError("latency and jitter must be non-negative")
    if not 0 <= service.failure_rate <= 1:
        raise ValueError("failure_rate must be between 0 and 1")


def validate_policy(policy: Policy) -> None:
    """Validate retry policy values.

    Args:
        policy: Retry configuration to validate.

    Raises:
        ValueError: If a field is invalid.
    """
    if policy.max_retries < 0:
        raise ValueError("max_retries must be non-negative")
    if policy.backoff_ms < 0:
        raise ValueError("backoff_ms must be non-negative")


def simulate_request(
    services: list[Service],
    policy: Policy,
    seed: int = 0,
) -> RequestResult:
    """Simulate one parallel fan-out request with independent retries.

    Args:
        services: Downstream services called in parallel.
        policy: Retry limit and fixed backoff between attempts.
        seed: Seed for deterministic jitter and failures.

    Returns:
        A consistent request result containing success, latency, attempts,
        and per-branch latency.

    Raises:
        ValueError: If inputs are empty, malformed, or out of range.
    """
    if not isinstance(services, list) or not services:
        raise ValueError("services must be a non-empty list")
    validate_policy(policy)
    for service in services:
        validate_service(service)
    rng = random.Random(seed)
    branch_latencies: list[float] = []
    branch_successes: list[bool] = []
    total_attempts = 0
    for service in services:
        succeeded = False
        branch_latency = 0.0
        for attempt in range(policy.max_retries + 1):
            total_attempts += 1
            branch_latency += policy.backoff_ms if attempt else 0.0
            branch_latency += max(0.0, service.latency_ms + rng.uniform(-service.jitter_ms, service.jitter_ms))
            if rng.random() >= service.failure_rate:
                succeeded = True
                break
        branch_latencies.append(branch_latency)
        branch_successes.append(succeeded)
    return RequestResult(
        success=all(branch_successes),
        total_latency_ms=max(branch_latencies),
        attempts=total_attempts,
        branch_latencies_ms=tuple(branch_latencies),
    )


def percentile(values: list[float], quantile: float) -> float:
    """Return nearest-rank percentile from a non-empty list.

    Args:
        values: Numeric observations.
        quantile: Value from 0.0 to 1.0.

    Returns:
        Selected percentile value.

    Raises:
        ValueError: If values are empty or quantile is invalid.
    """
    if not values or not 0 <= quantile <= 1:
        raise ValueError("values must be non-empty and quantile must be in [0, 1]")
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round(quantile * (len(ordered) - 1))))
    return ordered[index]


def run_experiment(
    services: list[Service],
    policy: Policy,
    requests: int = 1000,
    seed: int = 0,
) -> dict[str, Any]:
    """Run a deterministic experiment and summarise tail latency.

    Args:
        services: Downstream service configurations.
        policy: Retry policy.
        requests: Number of simulated requests.
        seed: Base random seed.

    Returns:
        JSON-serialisable experiment summary.

    Raises:
        ValueError: If requests is not a positive integer.
    """
    if not isinstance(requests, int) or isinstance(requests, bool) or requests <= 0:
        raise ValueError("requests must be a positive integer")
    results = [simulate_request(services, policy, seed + index) for index in range(requests)]
    latencies = [result.total_latency_ms for result in results]
    return {
        "requests": requests,
        "success_rate": sum(result.success for result in results) / requests,
        "p50_ms": round(percentile(latencies, 0.50), 3),
        "p95_ms": round(percentile(latencies, 0.95), 3),
        "p99_ms": round(percentile(latencies, 0.99), 3),
        "max_ms": round(max(latencies), 3),
        "avg_attempts": round(sum(result.attempts for result in results) / requests, 3),
    }


def default_services() -> list[Service]:
    """Return a useful three-service fan-out example."""
    return [
        Service("profile", 40.0, 8.0, 0.02),
        Service("permissions", 65.0, 15.0, 0.08),
        Service("recommendations", 110.0, 30.0, 0.12),
    ]


def main() -> int:
    """Run the command-line experiment.

    Returns:
        Process exit code.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=int, default=1000)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--backoff-ms", type=float, default=25.0)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        summary = run_experiment(
            default_services(),
            Policy(max_retries=args.retries, backoff_ms=args.backoff_ms),
            requests=args.requests,
            seed=args.seed,
        )
    except (TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
