"""Regression coverage for opt-in human-readable console reports."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
EN = "Autocorrelation (lags 1..5):"
IT = "Autocorrelazione (ritardi 1..5):"


def run_cli(directory, content, options=(), language=None):
    source = directory / "input.txt"
    report = directory / "report.json"
    source.write_text(content, encoding="utf-8")
    report.unlink(missing_ok=True)
    command = [
        sys.executable,
        "-m",
        "digit_probe",
        "--file",
        str(source),
        "--report-json",
        str(report),
        *options,
    ]
    if language is not None:
        command.extend(("--language", language))
    result = subprocess.run(
        command,
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONPATH": str(SRC)},
        check=False,
    )
    return result, report.read_bytes() if report.exists() else None


@pytest.mark.parametrize(
    ("content", "options", "english_gap", "italian_gap"),
    [
        (
            "3141592653589793",
            (),
            "Gaps summary (count, mean gap):",
            "Riepilogo delle distanze (conteggio, distanza media):",
        ),
        (
            "17\n-1\n3\n4096\n",
            ("--integers", "--alphabet", "16"),
            "Gaps summary (top-5 symbols by freq):",
            "Riepilogo delle distanze (5 simboli più frequenti):",
        ),
        (
            "0",
            (),
            "Gaps summary (count, mean gap):",
            "Riepilogo delle distanze (conteggio, distanza media):",
        ),
        (
            "0" * 100,
            (),
            "Gaps summary (count, mean gap):",
            "Riepilogo delle distanze (conteggio, distanza media):",
        ),
    ],
)
def test_language_changes_report_copy_not_values(
    tmp_path, content, options, english_gap, italian_gap
):
    legacy, legacy_json = run_cli(tmp_path, content, options)
    en, en_json = run_cli(tmp_path, content, options, "en")
    it, it_json = run_cli(tmp_path, content, options, "it")
    fallback, fallback_json = run_cli(tmp_path, content, options, "unsupported")

    assert all(result.returncode == 0 for result in (legacy, en, it, fallback))
    assert legacy_json and legacy_json == en_json == it_json == fallback_json
    assert not (legacy.stderr or en.stderr or it.stderr)
    assert fallback.stderr == "Unknown report heading language; using English (en).\n"
    assert fallback.stdout == en.stdout

    assert EN in legacy.stdout and english_gap in legacy.stdout
    assert "Valutazione N-gram e baseline (split 80/20)" in legacy.stdout
    assert "probabilità uniforme" in legacy.stdout
    assert EN in en.stdout and english_gap in en.stdout
    assert "Uniform probability (1/alphabet):" in en.stdout
    assert "Compression ratio" in en.stdout and "The comparison with" in en.stdout
    assert IT in it.stdout and italian_gap in it.stdout
    assert "Chi quadrato" in it.stdout and "Rapporto di compressione" in it.stdout
    assert "SchurProbe (primi 5000 simboli):" in it.stdout

    for stable in ('ngram["1"]', "holdout[2:]", "triples=", "count=", "expected≈"):
        assert all(stable in result.stdout for result in (legacy, en, it))
    # Every numeric value and fixed missing/infinite marker survives, in order.
    snapshot_tokens = re.compile(r"(?<!\w)[+-]?\d+(?:,\d{3})*(?:\.\d+)?%?|\bn/a\b|\bnan\b|\binf\b")
    assert snapshot_tokens.findall(legacy.stdout) == snapshot_tokens.findall(en.stdout)
    assert snapshot_tokens.findall(legacy.stdout) == snapshot_tokens.findall(it.stdout)
    if content == "0":
        assert "n/a" in legacy.stdout and "n/a" in it.stdout
    if content == "0" * 100:
        assert "below ~0.44" in en.stdout and "sotto ~0.44" in it.stdout


@pytest.mark.parametrize("language", [None, "en", "it", "unsupported"])
def test_invalid_alphabet_is_not_localized(tmp_path, language):
    result, report = run_cli(tmp_path, "1", ("--integers", "--alphabet", "0"), language)
    assert result.returncode == 1
    assert not result.stdout
    assert result.stderr == "[err] in modalità --integers devi fornire --alphabet > 0\n"
    assert report is None
