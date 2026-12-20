import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "evals" / "benchmark.py"


def generate(output, seed):
    subprocess.run(
        [sys.executable, str(SCRIPT), str(output), "--seed", str(seed), "--repeats", "2"],
        check=True,
        env={**os.environ, "PYTHONPATH": str(SCRIPT.parents[1] / "src")},
    )
    return {p.stem: [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines()] for p in output.iterdir()}


def test_benchmark(tmp_path):
    samples = generate(tmp_path / "one", 7)
    assert samples == generate(tmp_path / "two", 7)
    assert samples != generate(tmp_path / "three", 8)
    assert set(samples) == {"tickets", "chats", "ocr"}
    for rows in samples.values():
        assert len(rows) == 10
        assert sum(not row["labels"] for row in rows) == 2
        for row in rows:
            end = 0
            for label in row["labels"]:
                assert not label["type"].startswith("NEG_")
                assert end <= label["start"] < label["end"] <= len(row["text"])
                end = label["end"]

    # Check both boundaries without using detector predictions as ground truth.
    chat = samples["chats"][1]
    (phone,) = chat["labels"]
    assert phone["type"] == "PHONE"
    assert phone["start"] == chat["text"].rindex(": ") + 2
    assert phone["end"] == chat["text"].index("కి కాల్")
    old, new = samples["chats"][3]["labels"]
    assert old["type"] == new["type"] == "PHONE"
