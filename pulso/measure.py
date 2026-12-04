"""Measure how long a TCP connection takes to open."""
import socket
import statistics
import time


def connect_ms(host, port, timeout=3.0):
    """Open one TCP connection and return the elapsed time in milliseconds."""
    start = time.perf_counter()
    with socket.create_connection((host, port), timeout=timeout):
        pass
    return (time.perf_counter() - start) * 1000


def summarise(samples, failures):
    """Reduce raw samples (ms) to the numbers shown to the user."""
    total = len(samples) + failures
    if not samples:
        return {"mediana": None, "min": None, "max": None, "falhas": failures, "amostras": total}
    return {
        "mediana": round(statistics.median(samples), 1),
        "min": round(min(samples), 1),
        "max": round(max(samples), 1),
        "falhas": failures,
        "amostras": total,
    }


def measure_target(target, samples=5, pause=0.2, connect=connect_ms, sleep=time.sleep):
    """Take several samples of one target. `connect` and `sleep` are injectable for tests."""
    times, failures = [], 0
    for index in range(samples):
        try:
            times.append(connect(target["host"], target["porta"]))
        except OSError:
            failures += 1
        if index < samples - 1:
            sleep(pause)  # be a polite client
    return summarise(times, failures)


def measure_all(targets, **options):
    return {target["nome"]: measure_target(target, **options) for target in targets}
