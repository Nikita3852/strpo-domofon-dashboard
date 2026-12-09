"""Короткий учебный прогон нагрузки: p95 по /api/v1/panels."""

from __future__ import annotations

import statistics
import time
import urllib.request

URL = "http://127.0.0.1:5000/api/v1/panels"
N = 80


def main() -> None:
    samples = []
    errors = 0
    for _ in range(N):
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(URL, timeout=5) as resp:
                resp.read()
                if resp.status != 200:
                    errors += 1
        except Exception:
            errors += 1
        samples.append((time.perf_counter() - started) * 1000)
    samples.sort()
    p95 = samples[int(0.95 * (len(samples) - 1))]
    print(f"n={N} errors={errors} mean_ms={statistics.mean(samples):.1f} p95_ms={p95:.1f}")


if __name__ == "__main__":
    main()
