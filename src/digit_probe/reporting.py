"""Conversion and human-readable rendering of analysis results."""

from __future__ import annotations

import math
from typing import Any

from .core import AnalysisResult


def report_mapping(result: AnalysisResult) -> dict[str, Any]:
    """Convert a result to the established JSON-compatible report mapping."""
    schur = {
        "triples": int(result.schur.triples),
        "count": int(result.schur.count),
        "expected": float(result.schur.expected),
        "fraction": float(result.schur.fraction),
        "z": float(result.schur.z_score),
        "first_violation_index": result.schur.first_matching_relation_index,
    }
    report: dict[str, Any] = {
        "mode": result.mode,
        "N": result.sample_size,
        "alphabet": result.alphabet,
        "chi_square": result.chi_square,
        "expected_per_bin": result.expected_per_bin,
        "counts": result.counts,
    }
    if result.mode == "digits":
        report["zscores"] = {int(symbol): float(value) for symbol, value in result.zscores.items()}
    report.update(
        {
            "runs": {
                "Z": float(result.runs.z_score),
                "p_two_tailed": (
                    float(result.runs.p_two_tailed)
                    if result.runs.p_two_tailed == result.runs.p_two_tailed
                    else None
                ),
            },
        }
    )
    if result.mode == "digits":
        report["gaps"] = {
            int(symbol): {
                "count": int(gap.count),
                "mean": float(gap.mean) if math.isfinite(gap.mean) else None,
            }
            for symbol, gap in result.gaps.items()
        }
    else:
        top5 = sorted(result.counts.items(), key=lambda item: (-item[1], item[0]))[:5]
        report["gaps_top5"] = {
            int(symbol): {
                "count": int(result.gaps[symbol].count),
                "mean": float(result.gaps[symbol].mean)
                if math.isfinite(result.gaps[symbol].mean)
                else None,
            }
            for symbol, _ in top5
        }
    report.update(
        {
            "autocorr": {int(lag): float(value) for lag, value in result.autocorr.items()},
            "compress_ratio": result.compress_ratio,
            "ngram": {int(n): float(value) for n, value in result.ngram_accuracy.items()},
            "schur": schur,
        }
    )
    return report


def _signed(value: float, precision: int) -> str:
    return f"{'+' if value >= 0 else ''}{value:.{precision}f}"


def _percentage(value: float, precision: int = 4) -> str:
    """Format an accuracy as a percentage, preserving unavailable values."""
    return "n/a" if math.isnan(value) else f"{value * 100:.{precision}f}%"


_REPORT_HEADINGS = {
    "en": {
        "zscores": "Z-scores per digit:",
        "gaps_digits": "Gaps summary (count, mean gap):",
        "gaps_integers": "Gaps summary (top-5 symbols by freq):",
        "autocorr": "Autocorrelation (lags 1..5):",
        "ngram": "N-gram evaluation and baselines (80/20 split)",
    },
    "it": {
        "zscores": "Punteggi Z per cifra:",
        "gaps_digits": "Riepilogo delle distanze (conteggio, distanza media):",
        "gaps_integers": "Riepilogo delle distanze (5 simboli più frequenti):",
        "autocorr": "Autocorrelazione (ritardi 1..5):",
        "ngram": "Valutazione N-gram e baseline (split 80/20)",
    },
}
_LEGACY_HEADINGS = {**_REPORT_HEADINGS["en"], "ngram": _REPORT_HEADINGS["it"]["ngram"]}


def resolve_heading_language(requested: str) -> str:
    """Resolve an explicit report heading language, with English as fallback."""
    return requested if requested in _REPORT_HEADINGS else "en"


def render_human_report(result: AnalysisResult, *, heading_language: str | None = None) -> str:
    """Render the established ordinary console report without printing it."""
    i18n = (
        _LEGACY_HEADINGS
        if heading_language is None
        else _REPORT_HEADINGS[resolve_heading_language(heading_language)]
    )
    lines: list[str] = []
    if result.mode == "digits":
        lines.append(f"MODE: digits  |  TOTAL DIGITS: {result.sample_size}")
        for digit in range(result.alphabet):
            lines.append(f"  {digit}: {result.counts.get(digit, 0)}")
        lines.extend(
            [
                f"\nChi-square (10 bins): {result.chi_square:.4f} (expected per bin={result.expected_per_bin:.2f})\n",
                i18n["zscores"],
            ]
        )
        lines.extend(
            f"  {digit}: {_signed(result.zscores[digit], 3)}" for digit in range(result.alphabet)
        )
        lines.append("")
        lines.append(
            f"Runs test (even/odd): Z={result.runs.z_score:.3f}, p={result.runs.p_two_tailed:.3f}\n"
        )
        lines.append(i18n["gaps_digits"])
        for digit in range(result.alphabet):
            gap = result.gaps[digit]
            mean = f"{gap.mean:.2f}" if math.isfinite(gap.mean) else "inf"
            lines.append(f"  {digit}: {gap.count} gaps, mean {mean}")
        lines.append("")
    else:
        lines.append(
            f"MODE: integers  |  N={result.sample_size}  alphabet M={result.alphabet}  "
            f"(max_observed={result.max_observed})\n"
        )
        lines.append(
            f"Chi-square (M={result.alphabet} bins): {result.chi_square:.4f} "
            f"(expected per bin={result.expected_per_bin:.2f})\n"
        )
        lines.append(
            f"Runs test (even/odd values): Z={result.runs.z_score:.3f}, "
            f"p={result.runs.p_two_tailed:.3f}\n"
        )
        lines.append(i18n["gaps_integers"])
        for symbol, _ in sorted(result.counts.items(), key=lambda item: (-item[1], item[0]))[:5]:
            gap = result.gaps[symbol]
            mean = f"{gap.mean:.2f}" if math.isfinite(gap.mean) else "inf"
            lines.append(f"  {symbol}: {gap.count} gaps, mean {mean}")
        lines.append("")

    lines.append(i18n["autocorr"])
    for lag in [1, 2, 3, 4, 5]:
        lines.append(f"  lag {lag}: {_signed(result.autocorr[lag], 4)}")
    lines.append("")
    if result.mode == "digits":
        lines.append(f"Compression ratio (zlib over text): {result.compress_ratio:.4f}")
        if result.compress_ratio <= 0.44:
            lines.append(
                "  --> sotto ~0.44; può indicare ripetizioni o altra struttura "
                "comprimibile. Sui campioni brevi l'overhead di zlib può incidere "
                "(limite teorico ~0.415 per alfabeto 10)."
            )
        else:
            lines.append(
                "  --> questa euristica zlib non ha rilevato forte struttura "
                "comprimibile nella rappresentazione analizzata; non conclude "
                "sulla casualità complessiva."
            )
        lines.append("")
    else:
        lines.append(f"Compression ratio (zlib over 'ints text'): {result.compress_ratio:.4f}\n")
    lines.append(i18n["ngram"])
    uniform_baseline = 1.0 / result.alphabet
    majority_baseline = result.ngram_accuracy[1]
    lines.append(f"  probabilità uniforme (1/alfabeto): {_percentage(uniform_baseline)}")
    lines.append(
        '  ngram["1"] — majority baseline empirica storica '
        f"(maggioranza nel training, valutata sull'intero holdout): "
        f"{_percentage(majority_baseline)}"
    )
    for n in (2, 3):
        lines.append(
            f"  n={n} (valutato su holdout[{n}:]): {_percentage(result.ngram_accuracy[n])}"
        )
    lines.append(
        "  Il confronto con la majority baseline è interpretativo: solo un miglioramento "
        "sostanziale e stabile può suggerire informazione nel contesto."
    )
    lines.append("")
    lines.append("SchurProbe (first 5000 symbols):")
    if result.schur.first_matching_relation_index is not None:
        lines.append(
            "  first matching relation at index "
            f"{result.schur.first_matching_relation_index} (second pair index)"
        )
    if result.mode == "digits":
        lines.append(
            f"  triples={result.schur.triples:,}  count={result.schur.count}  "
            f"expected≈{result.schur.expected:.0f}"
        )
        lines.append(f"  fraction={result.schur.fraction:.8f}  z={result.schur.z_score:+.2f}\n")
    else:
        lines.append(
            f"  triples={result.schur.triples:,}  count={result.schur.count}  "
            f"expected≈{result.schur.expected:.0f}  frac={result.schur.fraction:.6f}  "
            f"z={result.schur.z_score:+.2f}\n"
        )
    return "\n".join(lines) + "\n"
