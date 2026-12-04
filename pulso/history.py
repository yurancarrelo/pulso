"""Keep the last N measurement rounds in a JSON file."""
import json
from pathlib import Path

MAX_ROUNDS = 168  # one week of hourly rounds


def load(path):
    """Return the list of rounds; a missing or broken file is an empty history."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        rounds = data["medicoes"]
        return rounds if isinstance(rounds, list) else []
    except (OSError, ValueError, KeyError, TypeError):
        return []


def append(rounds, when, results, limit=MAX_ROUNDS):
    """Return a new list with this round added, keeping only the newest `limit`."""
    return (rounds + [{"quando": when, "alvos": results}])[-limit:]


def save(path, rounds):
    Path(path).write_text(
        json.dumps({"medicoes": rounds}, ensure_ascii=False, indent=1), encoding="utf-8"
    )


def series(rounds, name):
    """Median of one target in each round (None where it failed or did not exist)."""
    return [r["alvos"].get(name, {}).get("mediana") for r in rounds]


def availability(rounds, name):
    """Percentage of samples that got an answer, or None without data."""
    ok = total = 0
    for r in rounds:
        entry = r["alvos"].get(name)
        if entry:
            total += entry["amostras"]
            ok += entry["amostras"] - entry["falhas"]
    return round(100 * ok / total, 1) if total else None
