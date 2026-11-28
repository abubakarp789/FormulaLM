"""Zero-leakage and quality verification tests for FormulaLM v3 dataset."""

from __future__ import annotations

import csv
import json

import pytest

from formulalm.config import REPO_ROOT
from src.data.v3_realwb_generator import TRAIN_DOMAINS, generate_realwb_split
from src.eval.executor import validate_formula

HELD_OUT_SHEETS = frozenset(
    {
        "sales_retail_store",
        "hr_employee_roster",
        "inventory_stock_movements",
        "grades_course_scores",
        "orders_ecommerce",
    }
)


def test_v3_generator_smoke_all_valid_and_diverse() -> None:
    rows = generate_realwb_split(30, domains=TRAIN_DOMAINS, seed=123, split_tag="unit")
    assert len(rows) == 30
    families = {r["category"] for r in rows}
    assert len(families) >= 4
    for r in rows:
        assert r["formula"].startswith("=")
        assert validate_formula(r["formula"]) is None
        assert "Sample cells:" in r["schema_text"]
        assert r["sheet_id"] not in HELD_OUT_SHEETS


def test_v3_built_splits_zero_leakage() -> None:
    train_p = REPO_ROOT / "data" / "processed" / "train_v3.jsonl"
    val_p = REPO_ROOT / "data" / "processed" / "val_v3.jsonl"
    if not train_p.is_file() or not val_p.is_file():
        pytest.skip("train_v3.jsonl not generated yet")

    train_rows = [
        json.loads(ln) for ln in train_p.read_text(encoding="utf-8").splitlines() if ln.strip()
    ]
    val_rows = [
        json.loads(ln) for ln in val_p.read_text(encoding="utf-8").splitlines() if ln.strip()
    ]
    assert len(train_rows) >= 9000
    assert len(val_rows) >= 600

    # Zero held-out test sheets in train_v3 or val_v3
    for r in train_rows + val_rows:
        assert r["sheet_id"] not in HELD_OUT_SHEETS, f"Leaked test sheet: {r['sheet_id']}"
        assert validate_formula(r["formula"]) is None

    # Zero exact prompt overlap between train_v3 and external_bench / test_real_v2 / test_real
    train_reqs = {r["request"].strip().lower() for r in train_rows}

    ext_csv = REPO_ROOT / "data" / "external_bench" / "external_bench.csv"
    with ext_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            assert (
                row["request"].strip().lower() not in train_reqs
            ), f"Leaked external task {row['id']}"

    for rel in ("data/test_real_v2/test_real_v2.csv", "data/test_real/test_real_DRAFT.csv"):
        with (REPO_ROOT / rel).open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                assert (
                    row["request"].strip().lower() not in train_reqs
                ), f"Leaked test request {row['id']}"
