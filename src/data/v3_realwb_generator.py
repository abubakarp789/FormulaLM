"""Zero-leakage synthetic real-workbook training data generator for FormulaLM v3.

Addresses the exact distribution gap identified between clean single-table schemas (v2)
and messy real-world workbooks (multi-table layouts, sample cell previews, non-row-2
headers, target-cell circular-reference avoidance, cell-referenced criteria, drag-down
running anchors, 2D matrix INDEX/MATCH/MATCH lookups, dynamic wildcards, blank-guarded
nested IFs, and multi-sentence conversational requests).

Zero-leakage guarantees:
- Never reads or references data/external_bench/, data/test_real_v2/, data/test_real/,
  or any of the 5 held-out test sheets.
- Generates fresh synthetic workbooks in temporary .xlsx files on completely independent
  synthetic domains/headers/values, executes every single formula through
  `src.eval.executor.run_formula(formula, xlsx_path, target_cell=target_cell)`, and
  keeps ONLY examples that pass validation + execution with zero circular references.
- Mixes verified v3 real-workbook examples with stratified train_v2.jsonl rows into
  `data/processed/train_v3.jsonl` and `data/processed/val_v3.jsonl`, leaving frozen
  `val.jsonl`, `test_synthetic.jsonl`, `test_real_v2`, and `external_bench` untouched.

Usage:
    uv run python -m src.data.v3_realwb_generator --realwb-train 3500 --realwb-val 200
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.utils import get_column_letter

from formulalm.config import REPO_ROOT
from src.data.build_dataset import SYSTEM_PROMPT, build_messages
from src.eval.executor import run_formula

# ---------------------------------------------------------------------------
# Original synthetic domain pools (strictly disjoint from held-out sheets)
# ---------------------------------------------------------------------------

TRAIN_DOMAINS: tuple[dict[str, Any], ...] = (
    {
        "sheet": "Ledger",
        "cats1": ["Alpha", "Beta", "Gamma", "Delta", "Omega"],
        "cats2": ["Direct", "Partner", "Online", "Field"],
        "items": ["Pump", "Valve", "Sensor", "Relay", "Switch", "Cable", "Gauge", "Motor"],
        "h_cat1": "Region",
        "h_cat2": "Channel",
        "h_item": "Component",
        "h_num1": "Qty",
        "h_num2": "Amount",
        "h_num3": "Cost",
        "h_date": "TxnDate",
        "prefix": "CMP",
    },
    {
        "sheet": "Sheet1",
        "cats1": ["North", "South", "East", "West", "Central"],
        "cats2": ["Approved", "Pending", "Closed", "Open"],
        "items": ["Laptop", "Monitor", "Dock", "Router", "Headset", "Webcam", "Stand", "Drive"],
        "h_cat1": "Zone",
        "h_cat2": "Status",
        "h_item": "Asset",
        "h_num1": "Units",
        "h_num2": "Revenue",
        "h_num3": "Discount",
        "h_date": "OrderDate",
        "prefix": "AST",
    },
    {
        "sheet": "Operations",
        "cats1": ["PlantA", "PlantB", "PlantC", "PlantD"],
        "cats2": ["Day", "Swing", "Night"],
        "items": ["Batch-X", "Batch-Y", "Batch-Z", "Coil-1", "Coil-2", "Beam-4"],
        "h_cat1": "Facility",
        "h_cat2": "Shift",
        "h_item": "LineItem",
        "h_num1": "Hours",
        "h_num2": "Output",
        "h_num3": "Scrap",
        "h_date": "RunDate",
        "prefix": "LOT",
    },
    {
        "sheet": "Budget2025",
        "cats1": ["Ops", "Sales", "IT", "Legal", "Finance"],
        "cats2": ["Q1", "Q2", "Q3", "Q4"],
        "items": ["Cloud", "Travel", "Audit", "Licenses", "Training", "Hosting"],
        "h_cat1": "Dept",
        "h_cat2": "Quarter",
        "h_item": "Expense",
        "h_num1": "Planned",
        "h_num2": "Actual",
        "h_num3": "Variance",
        "h_date": "PostDate",
        "prefix": "EXP",
    },
    {
        "sheet": "Schedule",
        "cats1": ["Mon", "Tue", "Wed", "Thu", "Fri"],
        "cats2": ["Tier1", "Tier2", "Tier3"],
        "items": ["Clinic", "Lab", "Radiology", "Pharmacy", "Triage", "Ward"],
        "h_cat1": "Weekday",
        "h_cat2": "Tier",
        "h_item": "Service",
        "h_num1": "Visits",
        "h_num2": "Fee",
        "h_num3": "Copay",
        "h_date": "VisitDate",
        "prefix": "SRV",
    },
    {
        "sheet": "Dispatch",
        "cats1": ["Lahore", "Karachi", "Multan", "Quetta", "Peshawar"],
        "cats2": ["Express", "Standard", "Freight"],
        "items": ["Crate", "Pallet", "Parcel", "Carton", "Drum", "Tube"],
        "h_cat1": "Hub",
        "h_cat2": "Mode",
        "h_item": "Package",
        "h_num1": "Weight",
        "h_num2": "Charge",
        "h_num3": "Tax",
        "h_date": "ShipDate",
        "prefix": "SHP",
    },
)

VAL_DOMAINS: tuple[dict[str, Any], ...] = (
    {
        "sheet": "AuditLog",
        "cats1": ["Core", "Edge", "Cloud", "Mobile"],
        "cats2": ["Pass", "Warn", "Fail"],
        "items": ["Auth", "Billing", "Search", "Sync", "Export", "Import"],
        "h_cat1": "Platform",
        "h_cat2": "Outcome",
        "h_item": "Module",
        "h_num1": "Checks",
        "h_num2": "Score",
        "h_num3": "Penalty",
        "h_date": "AuditDate",
        "prefix": "AUD",
    },
    {
        "sheet": "FleetData",
        "cats1": ["Van", "Truck", "Bike", "Sedan"],
        "cats2": ["Active", "Idle", "Service"],
        "items": ["Route1", "Route2", "Route3", "Route4", "Route5"],
        "h_cat1": "Vehicle",
        "h_cat2": "State",
        "h_item": "Corridor",
        "h_num1": "Trips",
        "h_num2": "FuelCost",
        "h_num3": "Toll",
        "h_date": "LogDate",
        "prefix": "FLT",
    },
)


def _fmt_cell_val(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, float):
        if v.is_integer():
            return str(int(v))
        return f"{v:.4g}"
    return str(v)


def _infer_col_type_vals(vals: list[Any]) -> str:
    non_null = [v for v in vals if v is not None and v != ""]
    if not non_null:
        return "text"
    if all(isinstance(v, bool) for v in non_null):
        return "boolean"
    if all(isinstance(v, int) and not isinstance(v, bool) for v in non_null):
        return "integer"
    if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in non_null):
        return "decimal"
    if all(isinstance(v, date) for v in non_null):
        return "date"
    return "text"


def format_sample_cell_schema(
    wb: openpyxl.Workbook,
    sheet_name: str,
    header_row: int,
    data_start: int,
    data_end: int,
    *,
    max_sample_rows: int = 6,
) -> str:
    """Format a workbook sheet identically to real-workbook prompts (Columns + Sample cells)."""
    ws = wb[sheet_name]
    max_c = ws.max_column or 1
    max_r = ws.max_row or data_end

    col_lines: list[str] = []
    for c in range(1, max_c + 1):
        letter = get_column_letter(c)
        hdr = ws.cell(header_row, c).value
        col_vals = [ws.cell(r, c).value for r in range(data_start, min(max_r, data_end) + 1)]
        if hdr is None and all(v is None for v in col_vals):
            continue
        hdr_text = str(hdr).strip() if hdr is not None else f"Col_{letter}"
        ctype = _infer_col_type_vals(col_vals)
        col_lines.append(f"{letter}: {hdr_text} ({ctype})")

    sample_lines: list[str] = ["Sample cells:"]
    row_start = max(1, header_row - 1)
    row_stop = min(max_r, row_start + max_sample_rows)
    for r in range(row_start, row_stop + 1):
        entries: list[str] = []
        for c in range(1, max_c + 1):
            val = ws.cell(r, c).value
            if val is not None and str(val) != "":
                entries.append(f"{get_column_letter(c)}{r}={_fmt_cell_val(val)}")
        if entries:
            sample_lines.append(f"Row {r}: " + ", ".join(entries))

    lines = [
        f"Sheet: {sheet_name} (rows {data_start}..{data_end})",
        "Columns:",
        *col_lines,
        *sample_lines,
    ]
    return "\n".join(lines)


def _save_temp_wb(wb: openpyxl.Workbook) -> Path:
    fd, tmp_name = tempfile.mkstemp(prefix="flm_v3_", suffix=".xlsx")
    os.close(fd)
    p = Path(tmp_name)
    wb.save(p)
    return p


# ---------------------------------------------------------------------------
# 10 Real-Workbook Synthetic Pattern Builders
# Each returns (wb, sheet_name, header_row, data_start, data_end, target_cell,
#               request, formula, pattern_family)
# ---------------------------------------------------------------------------


def _gen_side_by_side_sumifs(rng: random.Random, dom: dict[str, Any]):
    """Multi-table sheet: data in A..E, summary lookup criteria in H..J, formula in K."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = dom["sheet"]

    hrow = rng.choice([1, 2, 3])
    dstart = hrow + 1
    nrows = rng.randint(8, 16)
    dend = dstart + nrows - 1

    if hrow > 1:
        ws.cell(1, 8, "Summary Table")

    headers = [dom["h_cat1"], dom["h_cat2"], dom["h_item"], dom["h_num1"], dom["h_num2"]]
    for idx, h in enumerate(headers, start=1):
        ws.cell(hrow, idx, h)

    rows_data = []
    for r in range(dstart, dend + 1):
        c1 = rng.choice(dom["cats1"])
        c2 = rng.choice(dom["cats2"])
        it = rng.choice(dom["items"])
        n1 = rng.randint(2, 40)
        n2 = round(rng.uniform(50, 1500), 2)
        ws.cell(r, 1, c1)
        ws.cell(r, 2, c2)
        ws.cell(r, 3, it)
        ws.cell(r, 4, n1)
        ws.cell(r, 5, n2)
        rows_data.append((c1, c2, it, n1, n2))

    # Side-by-side criteria table starting at column H (col 8) or G (col 7)
    scol = rng.choice([7, 8])
    c_key1 = get_column_letter(scol)
    c_key2 = get_column_letter(scol + 1)
    c_out = get_column_letter(scol + 2)

    variant = rng.choice(["sumifs_2cell", "sumif_1cell", "countifs_2cell", "averageif_1cell"])
    pick = rng.choice(rows_data)
    out_row = dstart + rng.randint(0, 2)

    if variant == "sumifs_2cell":
        ws.cell(hrow, scol, dom["h_cat1"])
        ws.cell(hrow, scol + 1, dom["h_cat2"])
        ws.cell(hrow, scol + 2, f"Total {dom['h_num2']}")
        ws.cell(out_row, scol, pick[0])
        ws.cell(out_row, scol + 1, pick[1])
        target = f"{c_out}{out_row}"
        formula = (
            f"=SUMIFS($E${dstart}:$E${dend},"
            f"$A${dstart}:$A${dend},{c_key1}{out_row},"
            f"$B${dstart}:$B${dend},{c_key2}{out_row})"
        )
        req = rng.choice(
            [
                f"Write the Excel formula for cell {target}. Sum {dom['h_num2']} in E{dstart}:E{dend} where {dom['h_cat1']} matches {c_key1}{out_row} and {dom['h_cat2']} matches {c_key2}{out_row}.",
                f"Write the Excel formula for cell {target}. I have a main table in A{hrow}:E{dend} and a summary table in {c_key1}{hrow}:{c_out}{out_row}. Calculate total {dom['h_num2']} matching both {c_key1}{out_row} and {c_key2}{out_row}.",
                f"In cell {target}, return the total {dom['h_num2']} from column E for rows matching {dom['h_cat1']} in {c_key1}{out_row} and {dom['h_cat2']} in {c_key2}{out_row}.",
            ]
        )
    elif variant == "sumif_1cell":
        ws.cell(hrow, scol, dom["h_cat1"])
        ws.cell(hrow, scol + 1, f"Total {dom['h_num2']}")
        ws.cell(out_row, scol, pick[0])
        target = f"{c_key2}{out_row}"
        formula = f"=SUMIF($A${dstart}:$A${dend},{c_key1}{out_row},$E${dstart}:$E${dend})"
        req = rng.choice(
            [
                f"Write the Excel formula for cell {target}. Sum {dom['h_num2']} (column E) where {dom['h_cat1']} (column A) equals {c_key1}{out_row}.",
                f"I need a formula in {target} to add up {dom['h_num2']} in E{dstart}:E{dend} for the {dom['h_cat1']} listed in {c_key1}{out_row}.",
            ]
        )
    elif variant == "countifs_2cell":
        ws.cell(hrow, scol, dom["h_cat1"])
        ws.cell(hrow, scol + 1, dom["h_cat2"])
        ws.cell(hrow, scol + 2, "Matches")
        ws.cell(out_row, scol, pick[0])
        ws.cell(out_row, scol + 1, pick[1])
        target = f"{c_out}{out_row}"
        formula = (
            f"=COUNTIFS($A${dstart}:$A${dend},{c_key1}{out_row},"
            f"$B${dstart}:$B${dend},{c_key2}{out_row})"
        )
        req = (
            f"Write the Excel formula for cell {target}. Count rows in A{dstart}:B{dend} "
            f"where {dom['h_cat1']} equals {c_key1}{out_row} and {dom['h_cat2']} equals {c_key2}{out_row}."
        )
    else:
        ws.cell(hrow, scol, dom["h_cat1"])
        ws.cell(hrow, scol + 1, f"Avg {dom['h_num2']}")
        ws.cell(out_row, scol, pick[0])
        target = f"{c_key2}{out_row}"
        formula = f"=AVERAGEIF($A${dstart}:$A${dend},{c_key1}{out_row},$E${dstart}:$E${dend})"
        req = (
            f"Write the Excel formula for cell {target}. Compute the average {dom['h_num2']} "
            f"in E{dstart}:E{dend} for rows whose {dom['h_cat1']} matches cell {c_key1}{out_row}."
        )

    return wb, dom["sheet"], hrow, dstart, dend, target, req, formula, "side_by_side_agg"


def _gen_date_window_and_wildcard(rng: random.Random, dom: dict[str, Any]):
    """Date range cell bounds and dynamic wildcard criteria ("*"&H4&"*", D2&"*")."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = dom["sheet"]

    hrow = rng.choice([1, 2, 3])
    dstart = hrow + 1
    nrows = rng.randint(10, 16)
    dend = dstart + nrows - 1
    base_d = date(2024, 1, 1)

    variant = rng.choice(["date_between_wildcard", "wildcard_prefix_sumif", "rolling_7d_sum"])
    if variant == "date_between_wildcard":
        ws.cell(hrow, 1, dom["h_date"])
        ws.cell(hrow, 2, "Description")
        ws.cell(hrow, 3, dom["h_num1"])
        ws.cell(hrow, 5, "StartDate")
        ws.cell(hrow, 6, "EndDate")
        ws.cell(hrow, 7, "Keyword")
        ws.cell(hrow, 8, "Total")
        kws = dom["items"][:4]
        for i, r in enumerate(range(dstart, dend + 1)):
            d = base_d + timedelta(days=i * 3)
            kw = rng.choice(kws)
            ws.cell(r, 1, d)
            ws.cell(r, 2, f"{rng.choice(['pro', 'std', 'eco'])}_{kw}_{rng.randint(1,9)}")
            ws.cell(r, 3, rng.randint(5, 50))
        ws.cell(dstart, 5, base_d + timedelta(days=3))
        ws.cell(dstart, 6, base_d + timedelta(days=24))
        ws.cell(dstart, 7, kws[0])
        target = f"H{dstart}"
        formula = (
            f'=SUMIFS($C${dstart}:$C${dend},'
            f'$A${dstart}:$A${dend},">="&$E${dstart},'
            f'$A${dstart}:$A${dend},"<="&$F${dstart},'
            f'$B${dstart}:$B${dend},"*"&G{dstart}&"*")'
        )
        req = (
            f"Write the Excel formula for cell {target}. Sum {dom['h_num1']} in C{dstart}:C{dend} "
            f"where {dom['h_date']} (col A) is between E{dstart} and F{dstart} inclusive "
            f"and Description (col B) contains the substring in G{dstart}."
        )
    elif variant == "wildcard_prefix_sumif":
        ws.cell(hrow, 1, "Code")
        ws.cell(hrow, 2, dom["h_num2"])
        ws.cell(hrow, 4, "Prefix")
        ws.cell(hrow, 5, "Subtotal")
        prefixes = ["AA", "BB", "CC", "DD"]
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, f"{rng.choice(prefixes)}-{rng.randint(100, 999)}")
            ws.cell(r, 2, rng.randint(10, 200))
        ws.cell(dstart, 4, prefixes[0])
        target = f"E{dstart}"
        formula = f'=SUMIF($A${dstart}:$A${dend},D{dstart}&"*",$B${dstart}:$B${dend})'
        req = (
            f"Write the Excel formula for cell {target}. Sum column B for every row where Code "
            f"in column A starts with the prefix in cell D{dstart}."
        )
    else:
        ws.cell(hrow, 1, dom["h_date"])
        ws.cell(hrow, 2, dom["h_num1"])
        ws.cell(hrow, 3, "Last7Days")
        for i, r in enumerate(range(dstart, dend + 1)):
            ws.cell(r, 1, base_d + timedelta(days=i * 2))
            ws.cell(r, 2, rng.randint(1, 20))
        trow = dstart + rng.randint(0, 3)
        target = f"C{trow}"
        formula = (
            f'=SUMIFS($B${dstart}:$B${dend},'
            f'$A${dstart}:$A${dend},"<="&A{trow},'
            f'$A${dstart}:$A${dend},">="&A{trow}-7)'
        )
        req = (
            f"Write the Excel formula for cell {target}. Calculate the rolling 7-day sum of "
            f"{dom['h_num1']} (column B) for dates in A{dstart}:A{dend} up to A{trow} and within the prior 7 days."
        )

    return wb, dom["sheet"], hrow, dstart, dend, target, req, formula, "date_and_wildcard"


def _gen_running_anchored_window(rng: random.Random, dom: dict[str, Any]):
    """Drag-down running anchors ($A$2:A2), carry-down fill, sequential numbering."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = dom["sheet"]

    hrow = rng.choice([1, 2])
    dstart = hrow + 1
    nrows = rng.randint(8, 14)
    dend = dstart + nrows - 1

    variant = rng.choice(
        [
            "running_countif",
            "running_sum_net",
            "running_average",
            "carry_down_blank",
            "seq_max_plus_one",
            "dup_flag_countifs",
        ]
    )

    if variant == "running_countif":
        ws.cell(hrow, 1, dom["h_cat1"])
        ws.cell(hrow, 2, dom["h_num1"])
        ws.cell(hrow, 3, "Occurrence")
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, rng.choice(dom["cats1"][:3]))
            ws.cell(r, 2, rng.randint(1, 50))
        trow = dstart + rng.randint(0, 3)
        target = f"C{trow}"
        formula = f"=COUNTIF($A${dstart}:A{trow},A{trow})"
        req = (
            f"Write the Excel formula for cell {target} (to be dragged down column C). "
            f"Count how many times the value in A{trow} has appeared so far from row {dstart} through row {trow}."
        )
    elif variant == "running_sum_net":
        ws.cell(hrow, 1, dom["h_cat1"])
        ws.cell(hrow, 2, "Credit")
        ws.cell(hrow, 3, "Debit")
        ws.cell(hrow, 4, "RunningBalance")
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, rng.choice(dom["cats1"][:3]))
            ws.cell(r, 2, rng.randint(100, 500))
            ws.cell(r, 3, rng.randint(50, 300))
        trow = dstart + rng.randint(0, 3)
        target = f"D{trow}"
        formula = (
            f"=SUMIFS(B${dstart}:B{trow},A${dstart}:A{trow},A{trow})"
            f"-SUMIFS(C${dstart}:C{trow},A${dstart}:A{trow},A{trow})"
        )
        req = (
            f"Write the Excel formula for cell {target}. Compute the cumulative net balance "
            f"(running Credit minus running Debit) for the {dom['h_cat1']} in A{trow} from row {dstart} down to row {trow}."
        )
    elif variant == "running_average":
        ws.cell(hrow, 1, dom["h_num2"])
        ws.cell(hrow, 2, "RunningAvg")
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, round(rng.uniform(10.0, 300.0), 2))
        trow = dstart + rng.randint(1, 4)
        target = f"B{trow}"
        formula = f"=AVERAGE($A${dstart}:A{trow})"
        req = (
            f"Write the Excel formula for cell {target}. Return the cumulative average of "
            f"{dom['h_num2']} in column A from row {dstart} down to row {trow}."
        )
    elif variant == "carry_down_blank":
        ws.cell(hrow, 1, "RawGroup")
        ws.cell(hrow, 2, "FilledGroup")
        ws.cell(dstart, 1, dom["cats1"][0])
        ws.cell(dstart, 2, dom["cats1"][0])
        for r in range(dstart + 1, dend + 1):
            ws.cell(r, 1, rng.choice(dom["cats1"]) if rng.random() < 0.45 else None)
        trow = dstart + 1
        target = f"B{trow}"
        formula = f'=IF(A{trow}="",B{trow - 1},A{trow})'
        req = (
            f"Write the Excel formula for cell {target}. Fill down blank cells in column A: "
            f"if A{trow} is empty, repeat the previous row's filled value in B{trow - 1}, otherwise return A{trow}."
        )
    elif variant == "seq_max_plus_one":
        ws.cell(hrow, 1, "Flag")
        ws.cell(hrow, 2, "SeqID")
        seq = 100
        for r in range(dstart, dend):
            if rng.random() < 0.3:
                ws.cell(r, 1, "E")
                ws.cell(r, 2, "")
            else:
                seq += 1
                ws.cell(r, 1, "OK")
                ws.cell(r, 2, seq)
        ws.cell(dend, 1, "OK")
        target = f"B{dend}"
        formula = f'=IF(A{dend}="E","",MAX(B${dstart}:B{dend - 1})+1)'
        req = (
            f"Write the Excel formula for cell {target}. If A{dend} equals \"E\", leave blank (\"\"), "
            f"otherwise increment the highest SeqID above this row (B{dstart}:B{dend - 1}) by 1."
        )
    else:
        ws.cell(hrow, 1, dom["h_cat1"])
        ws.cell(hrow, 2, dom["h_item"])
        ws.cell(hrow, 3, "Remark")
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, rng.choice(dom["cats1"][:3]))
            ws.cell(r, 2, rng.choice(dom["items"][:3]))
        trow = dstart
        target = f"C{trow}"
        formula = (
            f'=IF(COUNTIFS($A${dstart}:$A${dend},A{trow},'
            f'$B${dstart}:$B${dend},B{trow})>1,"Multiple","Single")'
        )
        req = (
            f"Write the Excel formula for cell {target}. Return \"Multiple\" if the pair "
            f"(A{trow}, B{trow}) appears more than once in A{dstart}:B{dend}, otherwise \"Single\"."
        )

    return wb, dom["sheet"], hrow, dstart, dend, target, req, formula, "running_anchored"


def _gen_2d_matrix_and_lookup(rng: random.Random, dom: dict[str, Any]):
    """2D matrix INDEX+MATCH+MATCH, row-max header lookup, and VLOOKUP/IFERROR lookup tables."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = dom["sheet"]

    variant = rng.choice(["matrix_2d_below", "matrix_2d_side", "row_max_header", "vlookup_iferror_table"])

    if variant == "matrix_2d_below":
        # Matrix in B1:F6, query table starting at row 9
        col_headers = dom["cats2"][:4]
        row_headers = dom["items"][:5]
        ws.cell(1, 2, dom["h_item"])
        for j, ch in enumerate(col_headers, start=3):
            ws.cell(1, j, ch)
        for i, rh in enumerate(row_headers, start=2):
            ws.cell(i, 2, rh)
            for j in range(3, 3 + len(col_headers)):
                ws.cell(i, j, round(rng.uniform(10, 99), 1))
        qrow = 9
        ws.cell(qrow - 1, 2, "LookupRow")
        ws.cell(qrow - 1, 3, col_headers[1])
        ws.cell(qrow, 2, rng.choice(row_headers))
        target = f"C{qrow}"
        last_col = get_column_letter(2 + len(col_headers))
        last_row = 1 + len(row_headers)
        formula = (
            f"=INDEX($C$2:${last_col}${last_row},"
            f"MATCH($B{qrow},$B$2:$B${last_row},0),"
            f"MATCH(C${qrow - 1},$C$1:${last_col}$1,0))"
        )
        req = (
            f"Write the Excel formula for cell {target}. Look up the value in the 2D table "
            f"C2:{last_col}{last_row} matching row label B{qrow} against B2:B{last_row} "
            f"and column header C{qrow - 1} against C1:{last_col}1."
        )
        return wb, dom["sheet"], 1, 2, qrow, target, req, formula, "matrix_2d_lookup"

    if variant == "matrix_2d_side":
        # Matrix in B2:F7, query in I3 (row key) and J2 (col key), output in J3
        col_headers = dom["cats2"][:4]
        row_headers = dom["cats1"][:5]
        ws.cell(2, 2, dom["h_cat1"])
        for j, ch in enumerate(col_headers, start=3):
            ws.cell(2, j, ch)
        for i, rh in enumerate(row_headers, start=3):
            ws.cell(i, 2, rh)
            for j in range(3, 3 + len(col_headers)):
                ws.cell(i, j, rng.randint(100, 900))
        last_col = get_column_letter(2 + len(col_headers))
        last_row = 2 + len(row_headers)
        ws.cell(2, 9, "Key")
        ws.cell(2, 10, rng.choice(col_headers))
        ws.cell(3, 9, rng.choice(row_headers))
        target = "J3"
        formula = (
            f"=INDEX($C$3:${last_col}${last_row},"
            f"MATCH($I3,$B$3:$B${last_row},0),"
            f"MATCH(J$2,$C$2:${last_col}$2,0))"
        )
        req = (
            f"Write the Excel formula for cell {target}. Use INDEX and MATCH to fetch the cell "
            f"from matrix C3:{last_col}{last_row} for row key I3 (in B3:B{last_row}) and column header J2 (in C2:{last_col}2)."
        )
        return wb, dom["sheet"], 2, 3, last_row, target, req, formula, "matrix_2d_lookup"

    if variant == "row_max_header":
        # Find the column header with the maximum value in each row
        cols = ["A", "B", "C", "D"]
        ws.cell(1, 1, "Record")
        for j, lbl in enumerate(cols, start=2):
            ws.cell(1, j, lbl)
        ws.cell(1, 6, "TopCol")
        for r in range(2, 9):
            ws.cell(r, 1, f"{dom['prefix']}-{r}")
            vals = rng.sample(range(10, 95), len(cols))
            for j, v in enumerate(vals, start=2):
                ws.cell(r, j, v)
        trow = rng.choice([2, 3, 4])
        target = f"F{trow}"
        formula = f"=INDEX($B$1:$E$1,MATCH(MAX(B{trow}:E{trow}),B{trow}:E{trow},0))"
        req = (
            f"Write the Excel formula for cell {target}. Return the header from B1:E1 "
            f"corresponding to the highest value in B{trow}:E{trow}."
        )
        return wb, dom["sheet"], 1, 2, 8, target, req, formula, "matrix_2d_lookup"

    # vlookup_iferror_table
    hrow = 1
    dstart = 2
    dend = 10
    ws.cell(1, 1, "LookupID")
    ws.cell(1, 2, "Rate")
    ws.cell(1, 5, "Code")
    ws.cell(1, 6, "UnitRate")
    codes = [f"{dom['prefix']}-{i}" for i in range(1, 7)]
    for idx, code in enumerate(codes, start=2):
        ws.cell(idx, 5, code)
        ws.cell(idx, 6, round(rng.uniform(5.0, 80.0), 2))
    for r in range(dstart, dend + 1):
        ws.cell(r, 1, rng.choice(codes + ["MISSING-99"]))
    trow = 2
    target = f"B{trow}"
    fallback = rng.choice([0, '"Not Found"'])
    formula = f"=IFERROR(VLOOKUP(A{trow},$E$2:$F${1 + len(codes)},2,FALSE),{fallback})"
    req = (
        f"Write the Excel formula for cell {target}. Look up A{trow} in the reference table "
        f"E2:F{1 + len(codes)} (exact match) and return column 2 (UnitRate), or {fallback} if not found."
    )
    return wb, dom["sheet"], hrow, dstart, dend, target, req, formula, "lookup_table_cell"


def _gen_nested_if_and_row_logic(rng: random.Random, dom: dict[str, Any]):
    """Blank-guarded nested IFs, 3-branch tier IFs, substring COUNTIF tagging, row math."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = dom["sheet"]

    hrow = rng.choice([1, 2, 3])
    dstart = hrow + 1
    dend = dstart + rng.randint(7, 12)
    trow = dstart + rng.randint(0, 2)
    variant = rng.choice(
        [
            "blank_guard_tier_if",
            "three_branch_if",
            "substring_countif_tag",
            "date_from_ymd_cols",
            "text_weekday",
            "string_slice_concat",
            "strip_prefix_num",
            "suffix_match_bool",
            "round_discount_math",
            "row_if_sum_offset",
        ]
    )

    if variant == "blank_guard_tier_if":
        ws.cell(hrow, 1, dom["h_num1"])
        ws.cell(hrow, 2, dom["h_num2"])
        ws.cell(hrow, 3, "Adjusted")
        cutoff = rng.choice([20, 35, 37.5, 40])
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, round(rng.uniform(10, 60), 1))
            ws.cell(r, 2, round(rng.uniform(15, 80), 2))
        target = f"C{trow}"
        formula = f'=IF(A{trow}="","",IF(A{trow}<{cutoff},B{trow}*2,B{trow}*1.5))'
        req = rng.choice(
            [
                f"Write the Excel formula for cell {target}. If A{trow} is blank return \"\"; "
                f"otherwise if A{trow} < {cutoff} multiply B{trow} by 2, else multiply B{trow} by 1.5.",
                f"Write the Excel formula for cell {target} to copy down column C. "
                f"When A{trow} is empty leave {target} blank; if A{trow} is under {cutoff} double B{trow}, otherwise multiply B{trow} by 1.5.",
            ]
        )
    elif variant == "three_branch_if":
        ws.cell(hrow, 1, dom["h_num1"])
        ws.cell(hrow, 2, "Band")
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, rng.randint(5, 120))
        target = f"B{trow}"
        formula = f'=IF(A{trow}>=80,"High",IF(A{trow}>=40,"Medium",IF(A{trow}>=15,"Low","Minimal")))'
        req = (
            f"Write the Excel formula for cell {target}. Classify A{trow} into four bands: "
            ">=80 -> \"High\", >=40 -> \"Medium\", >=15 -> \"Low\", otherwise \"Minimal\"."
        )
    elif variant == "substring_countif_tag":
        ws.cell(hrow, 1, "Notes")
        ws.cell(hrow, 2, "Tag")
        tags = [("PRO", "Pro"), ("STD", "Std")]
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, rng.choice(["SKU-PRO-12", "SKU-STD-44", "SKU-BASIC-9"]))
        target = f"B{trow}"
        formula = (
            f'=IF(COUNTIF(A{trow},"*{tags[0][0]}*")>0,"{tags[0][1]}",'
            f'IF(COUNTIF(A{trow},"*{tags[1][0]}*")>0,"{tags[1][1]}",""))'
        )
        req = (
            f"Write the Excel formula for cell {target}. If A{trow} contains \"{tags[0][0]}\" return \"{tags[0][1]}\", "
            f"else if A{trow} contains \"{tags[1][0]}\" return \"{tags[1][1]}\", otherwise return \"\"."
        )
    elif variant == "date_from_ymd_cols":
        ws.cell(hrow, 1, "Day")
        ws.cell(hrow, 2, "Month")
        ws.cell(hrow, 3, "Year")
        ws.cell(hrow, 4, "FullDate")
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, rng.randint(1, 28))
            ws.cell(r, 2, rng.randint(1, 12))
            ws.cell(r, 3, rng.choice([2023, 2024, 2025]))
        target = f"D{trow}"
        formula = f"=DATE(C{trow},B{trow},A{trow})"
        req = (
            f"Write the Excel formula for cell {target}. Combine Day (A{trow}), Month (B{trow}), "
            f"and Year (C{trow}) into a proper Excel date value."
        )
    elif variant == "text_weekday":
        ws.cell(hrow, 1, dom["h_date"])
        ws.cell(hrow, 2, "DayName")
        b = date(2025, 1, 6)
        for i, r in enumerate(range(dstart, dend + 1)):
            ws.cell(r, 1, b + timedelta(days=i))
        target = f"B{trow}"
        formula = f'=TEXT(A{trow},"ddd")'
        req = (
            f"Write the Excel formula for cell {target}. Format the date in A{trow} as a 3-letter weekday name (e.g. Mon, Tue)."
        )
    elif variant == "string_slice_concat":
        ws.cell(hrow, 1, "RawCode")
        ws.cell(hrow, 2, "ShortCode")
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, f"{dom['prefix'][:2]}XX-{rng.randint(1000,9999)}")
        target = f"B{trow}"
        formula = f"=LEFT(A{trow},2)&RIGHT(A{trow},5)"
        req = (
            f"Write the Excel formula for cell {target}. Concatenate the first 2 characters of A{trow} with its last 5 characters."
        )
    elif variant == "strip_prefix_num":
        ws.cell(hrow, 1, "PrefixedID")
        ws.cell(hrow, 2, "NumericID")
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, f"P{rng.randint(10, 999)}")
        target = f"B{trow}"
        formula = f"=RIGHT(A{trow},LEN(A{trow})-1)*1"
        req = (
            f"Write the Excel formula for cell {target}. Remove the leading letter from A{trow} and convert the remaining digits to a number."
        )
    elif variant == "suffix_match_bool":
        ws.cell(hrow, 1, "FullText")
        ws.cell(hrow, 2, "Suffix")
        ws.cell(hrow, 3, "EndsWith")
        for r in range(dstart, dend + 1):
            suf = rng.choice(["_v1", "_ok", "_eu"])
            ws.cell(r, 1, f"item{r}{suf if r % 2 == 0 else '_old'}")
            ws.cell(r, 2, suf)
        target = f"C{trow}"
        formula = f"=RIGHT(A{trow},LEN(B{trow}))=B{trow}"
        req = (
            f"Write the Excel formula for cell {target}. Return TRUE if A{trow} ends with the exact text in B{trow}, otherwise FALSE."
        )
    elif variant == "round_discount_math":
        ws.cell(hrow, 1, dom["h_item"])
        ws.cell(hrow, 2, "ListPrice")
        ws.cell(hrow, 3, "DiscountRate")
        ws.cell(hrow, 4, "FinalPrice")
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, rng.choice(dom["items"]))
            ws.cell(r, 2, round(rng.uniform(20, 200), 2))
            ws.cell(r, 3, rng.choice([0.1, 0.15, 0.25, 0.35]))
        target = f"D{trow}"
        formula = f"=ROUND(B{trow}*(1-C{trow}),2)"
        req = (
            f"Write the Excel formula for cell {target}. Calculate FinalPrice from ListPrice (B{trow}) "
            f"after DiscountRate (C{trow}), rounded to 2 decimal places."
        )
    else:
        ws.cell(hrow, 1, "Type")
        ws.cell(hrow, 2, "Part1")
        ws.cell(hrow, 3, "Part2")
        ws.cell(hrow, 4, "AdjustedTotal")
        for r in range(dstart, dend + 1):
            ws.cell(r, 1, rng.choice(["A", "B"]))
            ws.cell(r, 2, rng.randint(50, 150))
            ws.cell(r, 3, rng.randint(20, 100))
        target = f"D{trow}"
        formula = f'=IF(A{trow}="A",SUM(B{trow}:C{trow})+10,SUM(B{trow}:C{trow})-10)'
        req = (
            f"Write the Excel formula for cell {target}. Sum B{trow}:C{trow} and add 10 if A{trow} equals \"A\", otherwise subtract 10."
        )

    return wb, dom["sheet"], hrow, dstart, dend, target, req, formula, "row_logic_and_text"


GENERATORS = (
    (_gen_side_by_side_sumifs, 0.28),
    (_gen_date_window_and_wildcard, 0.14),
    (_gen_running_anchored_window, 0.20),
    (_gen_2d_matrix_and_lookup, 0.18),
    (_gen_nested_if_and_row_logic, 0.20),
)


def _generate_chunk(
    args: tuple[int, int, tuple[dict[str, Any], ...], str],
) -> list[dict[str, Any]]:
    """Worker generating a chunk of execution-verified real-workbook examples."""
    target_n, seed, domains, split_tag = args
    rng = random.Random(seed)
    funcs = [g for g, _ in GENERATORS]
    weights = [w for _, w in GENERATORS]

    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    attempts = 0
    max_attempts = target_n * 4

    while len(out) < target_n and attempts < max_attempts:
        attempts += 1
        gen_fn = rng.choices(funcs, weights=weights, k=1)[0]
        dom = rng.choice(domains)
        wb, sname, hrow, dstart, dend, target, req, formula, family = gen_fn(rng, dom)

        schema_text = format_sample_cell_schema(wb, sname, hrow, dstart, dend)
        prompt_key = hashlib.sha256(f"{schema_text}\n{req}".encode()).hexdigest()
        if prompt_key in seen:
            wb.close()
            continue

        tmp_path = _save_temp_wb(wb)
        wb.close()
        try:
            res = run_formula(formula, tmp_path, target_cell=target)
        finally:
            tmp_path.unlink(missing_ok=True)

        if not res.ok:
            continue

        seen.add(prompt_key)
        out.append(
            {
                "prompt_key": prompt_key,
                "sheet_id": f"v3_synth_{sname.lower()}",
                "template_id": family,
                "category": family,
                "difficulty": 3 if family in ("matrix_2d_lookup", "date_and_wildcard") else 2,
                "schema_text": schema_text,
                "request": req,
                "formula": formula,
                "target_cell": target,
                "expected_value": str(res.value) if res.value is not None else "",
                "expected_type": type(res.value).__name__,
                "augmentation": "v3_realwb_synth",
                "messages": build_messages(schema_text, req, formula),
            }
        )
    return out


def generate_realwb_split(
    count: int,
    *,
    domains: tuple[dict[str, Any], ...],
    seed: int,
    split_tag: str,
    workers: int = 4,
) -> list[dict[str, Any]]:
    """Generate `count` unique, execution-verified real-workbook examples in parallel."""
    if count <= 80 or workers <= 1:
        raw = _generate_chunk((count, seed, domains, split_tag))
    else:
        n_chunks = min(workers * 4, max(workers, count // 100))
        per_chunk = (count // n_chunks) + 15
        tasks = [
            (per_chunk, seed + i * 7919, domains, split_tag) for i in range(n_chunks)
        ]
        raw = []
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for done_idx, chunk in enumerate(ex.map(_generate_chunk, tasks), start=1):
                raw.extend(chunk)
                print(
                    f"  [{split_tag}] chunk {done_idx}/{n_chunks}: {len(raw)} verified so far",
                    flush=True,
                )

    records: list[dict[str, Any]] = []
    seen_prompts: set[str] = set()
    for item in raw:
        pk = item.pop("prompt_key")
        if pk in seen_prompts:
            continue
        seen_prompts.add(pk)
        idx = len(records) + 1
        item["id"] = f"v3_realwb_{split_tag}_{idx:05d}"
        records.append(item)
        if len(records) >= count:
            break

    if len(records) < count:
        raise RuntimeError(f"Generated only {len(records)}/{count} unique verified realwb examples.")
    return records


def build_v3_datasets(
    *,
    v2_keep: int = 6500,
    realwb_train: int = 3500,
    realwb_val: int = 200,
    seed: int = 42,
) -> dict[str, Any]:
    """Build train_v3.jsonl (v2 stratified + v3 realwb) and val_v3.jsonl (val + val_realwb)."""
    v2_path = REPO_ROOT / "data" / "processed" / "train_v2.jsonl"
    val_path = REPO_ROOT / "data" / "processed" / "val.jsonl"

    v2_rows = [
        json.loads(ln)
        for ln in v2_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    val_rows = [
        json.loads(ln)
        for ln in val_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]

    rng = random.Random(seed)
    rng.shuffle(v2_rows)
    kept_v2 = v2_rows[:v2_keep]

    print(f"Generating {realwb_train} execution-verified v3 real-workbook train rows...", flush=True)
    rw_train = generate_realwb_split(
        realwb_train, domains=TRAIN_DOMAINS, seed=seed + 300, split_tag="train"
    )
    print(f"Generating {realwb_val} execution-verified v3 real-workbook val rows...", flush=True)
    rw_val = generate_realwb_split(
        realwb_val, domains=VAL_DOMAINS, seed=seed + 9001, split_tag="val"
    )

    train_v3 = kept_v2 + rw_train
    rng.shuffle(train_v3)
    val_v3 = val_rows + rw_val

    out_dir = REPO_ROOT / "data" / "processed"
    train_out = out_dir / "train_v3.jsonl"
    val_out = out_dir / "val_v3.jsonl"
    val_rw_out = out_dir / "val_v3_realwb.jsonl"

    for path, rows in ((train_out, train_v3), (val_out, val_v3), (val_rw_out, rw_val)):
        path.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
            encoding="utf-8",
        )

    fam_counts = Counter(r["category"] for r in rw_train)
    stats = {
        "train_v3_total": len(train_v3),
        "train_v2_kept": len(kept_v2),
        "train_realwb_added": len(rw_train),
        "val_v3_total": len(val_v3),
        "val_original": len(val_rows),
        "val_realwb_added": len(rw_val),
        "realwb_family_counts": dict(fam_counts),
        "system_prompt": SYSTEM_PROMPT,
    }
    stats_out = out_dir / "v3_dataset_stats.json"
    stats_out.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {train_out.relative_to(REPO_ROOT)} ({len(train_v3)} rows) and {val_out.relative_to(REPO_ROOT)} ({len(val_v3)} rows)")
    print("Real-workbook family counts:", dict(fam_counts))
    return stats


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--v2-keep", type=int, default=6500)
    p.add_argument("--realwb-train", type=int, default=3500)
    p.add_argument("--realwb-val", type=int, default=200)
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args(argv)
    build_v3_datasets(
        v2_keep=args.v2_keep,
        realwb_train=args.realwb_train,
        realwb_val=args.realwb_val,
        seed=args.seed,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
