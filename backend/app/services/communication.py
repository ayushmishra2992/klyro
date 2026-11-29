"""Communication Coach metrics (Feature 5) -- deterministic, no LLM.

Inputs are the final answer text and the optional browser timing metadata
(``answer_meta``). Everything here is approximate:

* timing comes from transcript-change timestamps in the browser;
* filler words are a LOWER BOUND -- browser speech recognition (notably
  Chrome) often drops "um"/"uh" before we ever see the text.

Klyro never infers confidence, honesty, personality or intelligence from
voice; these metrics describe delivery only.
"""
import re

TARGET_MIN_SECONDS = 30
TARGET_MAX_SECONDS = 90
TYPED_MIN_WORDS = 40
TYPED_MAX_WORDS = 250
LONG_PAUSE_MS = 3000
MIN_SPEAKING_MS_FOR_WPM = 5000

# "like" is excluded on purpose: it is usually not a filler ("I like Go").
FILLERS = ["um", "uh", "erm", "hmm", "you know", "basically", "actually", "sort of", "kind of", "i mean"]
_FILLER_PATTERNS = {f: re.compile(rf"\b{re.escape(f)}\b", re.IGNORECASE) for f in FILLERS}


def count_fillers(text: str) -> dict[str, int]:
    counts = {f: len(p.findall(text or "")) for f, p in _FILLER_PATTERNS.items()}
    return {f: n for f, n in counts.items() if n}


def compute_metrics(answer: str, meta: dict | None) -> dict:
    """Delivery metrics for one answer. Keys with no data are None."""
    words = len((answer or "").split())
    fillers = count_fillers(answer)
    metrics = {
        "approximate": True,
        "mode": (meta or {}).get("mode", "unknown"),
        "word_count": words,
        "duration_seconds": None,
        "time_to_first_word_seconds": None,
        "words_per_minute": None,
        "long_pauses": 0,
        "longest_pause_seconds": None,
        "fillers": fillers,
        "filler_count": sum(fillers.values()),
        "filler_count_is_lower_bound": True,
        "length": None,  # "short" | "ok" | "long"
    }

    if not meta:
        # Legacy answer without timing: judge length by words only.
        metrics["length"] = _length_by_words(words)
        return metrics

    duration_ms = int(meta.get("duration_ms") or 0)
    latency_ms = meta.get("latency_ms")
    metrics["duration_seconds"] = round(duration_ms / 1000, 1)

    if meta.get("mode") == "voice":
        if latency_ms is not None:
            metrics["time_to_first_word_seconds"] = round(latency_ms / 1000, 1)
        speaking_ms = duration_ms - (latency_ms or 0)
        if speaking_ms >= MIN_SPEAKING_MS_FOR_WPM and words:
            metrics["words_per_minute"] = round(words / (speaking_ms / 60000))
        long = [p["length_ms"] for p in meta.get("pauses", []) if p["length_ms"] >= LONG_PAUSE_MS]
        metrics["long_pauses"] = len(long)
        metrics["longest_pause_seconds"] = round(max(long) / 1000, 1) if long else None
        seconds = speaking_ms / 1000
        metrics["length"] = (
            "short" if seconds < TARGET_MIN_SECONDS else "long" if seconds > TARGET_MAX_SECONDS else "ok"
        )
    else:
        metrics["length"] = _length_by_words(words)
    return metrics


def _length_by_words(words: int) -> str:
    return "short" if words < TYPED_MIN_WORDS else "long" if words > TYPED_MAX_WORDS else "ok"


def metrics_for_prompt(metrics: dict) -> str:
    """Compact, factual summary handed to the evaluator."""
    parts = [f"mode={metrics['mode']}", f"words={metrics['word_count']}"]
    if metrics["duration_seconds"] is not None:
        parts.append(f"duration={metrics['duration_seconds']}s")
    if metrics["time_to_first_word_seconds"] is not None:
        parts.append(f"time_to_first_word={metrics['time_to_first_word_seconds']}s")
    if metrics["words_per_minute"] is not None:
        parts.append(f"pace={metrics['words_per_minute']} wpm")
    parts.append(f"long_pauses={metrics['long_pauses']}")
    parts.append(f"filler_words_detected={metrics['filler_count']} (lower bound)")
    parts.append(f"length_vs_30-90s_target={metrics['length']}")
    return ", ".join(parts)


def summarise(questions: list[dict]) -> dict | None:
    """Interview-level communication summary from stored evaluations."""
    rows = [
        (q.get("evaluation") or {}).get("communication_metrics")
        for q in questions
        if (q.get("evaluation") or {}).get("communication_metrics")
    ]
    if not rows:
        return None
    feedback = [
        (q.get("evaluation") or {}).get("communication") or {}
        for q in questions
        if q.get("evaluation")
    ]
    paces = [r["words_per_minute"] for r in rows if r.get("words_per_minute")]
    return {
        "answers": len(rows),
        "voice_answers": sum(1 for r in rows if r.get("mode") == "voice"),
        "average_wpm": round(sum(paces) / len(paces)) if paces else None,
        "long_pauses": sum(r.get("long_pauses", 0) for r in rows),
        "filler_count": sum(r.get("filler_count", 0) for r in rows),
        "answers_too_long": sum(1 for r in rows if r.get("length") == "long"),
        "answers_too_short": sum(1 for r in rows if r.get("length") == "short"),
        "main_point_late": sum(1 for f in feedback if f.get("main_point") in ("late", "never")),
        "approximate": True,
    }
