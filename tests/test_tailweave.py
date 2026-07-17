import unittest

from tailweave import Policy, Service, percentile, run_experiment, simulate_request


class TailweaveTests(unittest.TestCase):
    def setUp(self) -> None:
        self.services = [Service("a", 10.0, 0.0, 0.0), Service("b", 20.0, 0.0, 0.0)]

    def test_deterministic_parallel_latency(self) -> None:
        result = simulate_request(self.services, Policy(max_retries=0), seed=1)
        self.assertTrue(result.success)
        self.assertEqual(result.total_latency_ms, 20.0)
        self.assertEqual(result.attempts, 2)

    def test_failure_can_be_recovered_by_retry(self) -> None:
        service = [Service("flaky", 10.0, 0.0, 0.5)]
        first = simulate_request(service, Policy(max_retries=0), seed=1)
        recovered = simulate_request(service, Policy(max_retries=3), seed=1)
        self.assertFalse(first.success)
        self.assertTrue(recovered.success)
        self.assertGreater(recovered.total_latency_ms, first.total_latency_ms)

    def test_empty_services_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            simulate_request([], Policy())

    def test_percentile_validation(self) -> None:
        self.assertEqual(percentile([1.0, 3.0, 2.0], 0.95), 3.0)
        with self.assertRaises(ValueError):
            percentile([], 0.5)

    def test_experiment_is_json_ready(self) -> None:
        summary = run_experiment(self.services, Policy(max_retries=1), requests=20, seed=3)
        self.assertEqual(summary["requests"], 20)
        self.assertIn("p99_ms", summary)
        self.assertGreaterEqual(summary["success_rate"], 0.0)
        self.assertLessEqual(summary["success_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
