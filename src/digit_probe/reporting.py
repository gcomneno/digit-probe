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


# English is the source catalog. Italian is a reviewed derived representation.
_REPORT_COPY = {
    "en": {
        "mode_digits": "MODE: digits  |  TOTAL DIGITS: {size}",
        "mode_integers": "MODE: integers  |  N={size}  alphabet M={alphabet}  (max_observed={maximum})",
        "chi_digits": "Chi-square (10 bins): {chi:.4f} (expected per bin={expected:.2f})",
        "chi_integers": "Chi-square (M={alphabet} bins): {chi:.4f} (expected per bin={expected:.2f})",
        "zscores": "Z-scores per digit:",
        "runs_digits": "Runs test (even/odd): Z={z:.3f}, p={p:.3f}",
        "runs_integers": "Runs test (even/odd values): Z={z:.3f}, p={p:.3f}",
        "gaps_digits": "Gaps summary (count, mean gap):",
        "gaps_integers": "Gaps summary (top-5 symbols by freq):",
        "gaps_row": "  {symbol}: {count} gaps, mean {mean}",
        "autocorr": "Autocorrelation (lags 1..5):",
        "lag": "  lag {lag}: {value}",
        "compression_digits": "Compression ratio (zlib over text): {ratio:.4f}",
        "compression_integers": "Compression ratio (zlib over 'ints text'): {ratio:.4f}",
        "compression_low": (
            "  --> below ~0.44; may indicate repetitions or other compressible structure. "
            "For short samples, zlib overhead can matter (theoretical limit ~0.415 for an alphabet of 10)."
        ),
        "compression_high": (
            "  --> this zlib heuristic did not detect strong compressible structure in "
            "the representation analyzed; it does not establish overall randomness."
        ),
        "ngram": "N-gram evaluation and baselines (80/20 split)",
        "uniform": "  Uniform probability (1/alphabet): {value}",
        "majority": (
            '  ngram["1"] — historical empirical majority baseline '
            "(training majority, evaluated on the full holdout): {value}"
        ),
        "holdout": "  n={n} (evaluated on holdout[{n}:]): {value}",
        "ngram_note": (
            "  The comparison with the majority baseline is interpretive: only a substantial "
            "and stable improvement can suggest contextual information."
        ),
        "schur": "SchurProbe (first 5000 symbols):",
        "schur_index": "  first matching relation at index {index} (second pair index)",
    },
    "it": {
        "mode_digits": "MODALITÀ: digits  |  CIFRE TOTALI: {size}",
        "mode_integers": "MODALITÀ: integers  |  N={size}  alfabeto M={alphabet}  (max_observed={maximum})",
        "chi_digits": "Chi quadrato (10 classi): {chi:.4f} (atteso per classe={expected:.2f})",
        "chi_integers": "Chi quadrato (M={alphabet} classi): {chi:.4f} (atteso per classe={expected:.2f})",
        "zscores": "Punteggi Z per cifra:",
        "runs_digits": "Test delle sequenze (pari/dispari): Z={z:.3f}, p={p:.3f}",
        "runs_integers": "Test delle sequenze (valori pari/dispari): Z={z:.3f}, p={p:.3f}",
        "gaps_digits": "Riepilogo delle distanze (conteggio, distanza media):",
        "gaps_integers": "Riepilogo delle distanze (5 simboli più frequenti):",
        "gaps_row": "  {symbol}: {count} distanze, media {mean}",
        "autocorr": "Autocorrelazione (ritardi 1..5):",
        "lag": "  ritardo {lag}: {value}",
        "compression_digits": "Rapporto di compressione (zlib sul testo): {ratio:.4f}",
        "compression_integers": "Rapporto di compressione (zlib sul testo degli interi): {ratio:.4f}",
        "compression_low": (
            "  --> sotto ~0.44; può indicare ripetizioni o altra struttura "
            "comprimibile. Sui campioni brevi l'overhead di zlib può incidere "
            "(limite teorico ~0.415 per alfabeto 10)."
        ),
        "compression_high": (
            "  --> questa euristica zlib non ha rilevato forte struttura "
            "comprimibile nella rappresentazione analizzata; non conclude "
            "sulla casualità complessiva."
        ),
        "ngram": "Valutazione N-gram e baseline (split 80/20)",
        "uniform": "  probabilità uniforme (1/alfabeto): {value}",
        "majority": (
            '  ngram["1"] — majority baseline empirica storica '
            "(maggioranza nel training, valutata sull'intero holdout): {value}"
        ),
        "holdout": "  n={n} (valutato su holdout[{n}:]): {value}",
        "ngram_note": (
            "  Il confronto con la majority baseline è interpretativo: solo un miglioramento "
            "sostanziale e stabile può suggerire informazione nel contesto."
        ),
        "schur": "SchurProbe (primi 5000 simboli):",
        "schur_index": "  prima relazione trovata all'indice {index} (indice della seconda coppia)",
    },
}

# Existing consumers see the same mixed-language bytes unless they opt in.
_LEGACY_COPY = {
    **_REPORT_COPY["en"],
    **{
        key: _REPORT_COPY["it"][key]
        for key in (
            "compression_low",
            "compression_high",
            "ngram",
            "uniform",
            "majority",
            "holdout",
            "ngram_note",
        )
    },
}


def resolve_heading_language(requested: str) -> str:
    """Resolve an explicit report heading language, with English as fallback."""
    return requested if requested in _REPORT_COPY else "en"


def render_human_report(result: AnalysisResult, *, heading_language: str | None = None) -> str:
    """Render the established ordinary console report without printing it."""
    i18n = (
        _LEGACY_COPY
        if heading_language is None
        else _REPORT_COPY[resolve_heading_language(heading_language)]
    )
    lines: list[str] = []
    is_digits = result.mode == "digits"
    if is_digits:
        lines.append(i18n["mode_digits"].format(size=result.sample_size))
        for digit in range(result.alphabet):
            lines.append(f"  {digit}: {result.counts.get(digit, 0)}")
        chi = i18n["chi_digits"].format(chi=result.chi_square, expected=result.expected_per_bin)
        lines.extend([f"\n{chi}\n", i18n["zscores"]])
        lines.extend(
            f"  {digit}: {_signed(result.zscores[digit], 3)}" for digit in range(result.alphabet)
        )
        lines.append("")
    else:
        mode = i18n["mode_integers"].format(
            size=result.sample_size, alphabet=result.alphabet, maximum=result.max_observed
        )
        lines.append(f"{mode}\n")
        chi = i18n["chi_integers"].format(
            alphabet=result.alphabet, chi=result.chi_square, expected=result.expected_per_bin
        )
        lines.append(f"{chi}\n")

    runs = i18n["runs_digits" if is_digits else "runs_integers"].format(
        z=result.runs.z_score, p=result.runs.p_two_tailed
    )
    lines.append(f"{runs}\n")
    lines.append(i18n["gaps_digits" if is_digits else "gaps_integers"])
    symbols = (
        range(result.alphabet)
        if is_digits
        else [
            symbol
            for symbol, _ in sorted(result.counts.items(), key=lambda item: (-item[1], item[0]))[:5]
        ]
    )
    for symbol in symbols:
        gap = result.gaps[symbol]
        mean = f"{gap.mean:.2f}" if math.isfinite(gap.mean) else "inf"
        lines.append(i18n["gaps_row"].format(symbol=symbol, count=gap.count, mean=mean))
    lines.append("")

    lines.append(i18n["autocorr"])
    for lag in (1, 2, 3, 4, 5):
        lines.append(i18n["lag"].format(lag=lag, value=_signed(result.autocorr[lag], 4)))
    lines.append("")
    compression = i18n["compression_digits" if is_digits else "compression_integers"].format(
        ratio=result.compress_ratio
    )
    if is_digits:
        lines.append(compression)
        lines.append(
            i18n["compression_low" if result.compress_ratio <= 0.44 else "compression_high"]
        )
        lines.append("")
    else:
        lines.append(f"{compression}\n")
    lines.append(i18n["ngram"])
    uniform_baseline = 1.0 / result.alphabet
    majority_baseline = result.ngram_accuracy[1]
    lines.append(i18n["uniform"].format(value=_percentage(uniform_baseline)))
    lines.append(i18n["majority"].format(value=_percentage(majority_baseline)))
    for n in (2, 3):
        lines.append(i18n["holdout"].format(n=n, value=_percentage(result.ngram_accuracy[n])))
    lines.append(i18n["ngram_note"])
    lines.append("")
    lines.append(i18n["schur"])
    if result.schur.first_matching_relation_index is not None:
        lines.append(i18n["schur_index"].format(index=result.schur.first_matching_relation_index))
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
