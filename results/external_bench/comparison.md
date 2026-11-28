# External Real-Workbook Benchmark (`SpreadsheetBench Verified 400`, In-Scope Single-Sheet Subset)

- **Source:** `KAKA22/SpreadsheetBench` (`spreadsheetbench_verified_400.tar.gz`, NeurIPS 2024, `CC-BY-SA-4.0`, pinned `ab0b742b`), real MrExcel/ExcelForum human-authored workbooks & questions.
- **Integrity:** Filtered deterministically to single-sheet `Cell-Level Manipulation` formulas using FormulaLM's 36 allowed non-volatile functions (`<= 20` columns, verified gold execution), SHA-256 frozen in `data/external_bench/manifest.sha256` before any inference.
- **Local runtime:** Windows 11 laptop (`Intel Core i5-8365U`, `8 GB RAM`, CPU-only, `Ollama 0.40.18`), `think=False`, `temperature=0`, `seed=42`, `num_ctx=4096`, `num_predict=96`.

| System | N | Correct | **Exec. Accuracy (95% Wilson CI)** | Exact Match | Syntax Valid | Single-Cell | Col-Fill | Avg Latency | Gen tok/s | Peak RAM |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| Base `Qwen3-1.7B` (0-shot, Ollama Q4_K_M) | 56 | 6/56 | **10.7%** `[5.0%, 21.5%]` | 1.8% | 67.9% | 2/11 (18.2%) | 4/45 (8.9%) | 10.89 s | 9.8 | 2986 MB |
| Base `Qwen3-1.7B` (5-shot, Ollama Q4_K_M) | 56 | 6/56 | **10.7%** `[5.0%, 21.5%]` | 3.6% | 64.3% | 1/11 (9.1%) | 5/45 (11.1%) | 11.65 s | 8.8 | 2012 MB |
| FormulaLM `v2 Q5_K_M` (1.7B, 0-shot) | 56 | 12/56 | **21.4%** `[12.7%, 33.8%]` | 1.8% | 89.3% | 3/11 (27.3%) | 9/45 (20.0%) | 12.16 s | 9.0 | 2006 MB |
| **FormulaLM `v3 Q5_K_M` (Shipped 1.7B, 0-shot)** | 56 | 17/56 | **30.4%** `[19.9%, 43.3%]` | 1.8% | 87.5% | 4/11 (36.4%) | 13/45 (28.9%) | 11.70 s | 9.9 | 1909 MB |

## Sample Real-Workbook Wins (FormulaLM Correct, Base 1.7B 0-shot Wrong)

- **`ssb_10747`** (`גיליון1!K6`): FormulaLM `=SUMIFS($C$3:$C$8,$A$3:$A$8,$I3,$B$3:$B$8,$J3)` → `-10600.0` (expected `-10600`); Base 1.7B `=IF((@$A$3:$A$8=$I3)*(@$B$3:$B$8=$J3),C3,0)` (`0`)
- **`ssb_31202`** (`NOMINA!J2`): FormulaLM `=IF(G2>0,I2+G2*F2,IF(H2>0,I2-H2*F2,0))` → `0` (expected `0`); Base 1.7B `=IF(G2>0, J2+G2, J2-G2)` (`runtime_error`)
- **`ssb_32293`** (`Sheet1!B14`): FormulaLM `=IF(A14="MNQ",B1,IF(A14="MES",B2,IF(A14="NQ",B3,IF(A14="ES",B4,""))))` → `0.56` (expected `0.56`); Base 1.7B `=IF(A14="MNQ", B1, IF(A14="MES", B2, IF(A14="NQ", B3, IF(A14="ES", B4, "Unknown")))` (`syntax_error`)
- **`ssb_32562`** (`Sheet2!B2`): FormulaLM `=COUNTIF($A$2:$A$21,A2)` → `1` (expected `1`); Base 1.7B `=COUNTIF(Sheet2!A2:A21, "<="&A2)` (`3`)
- **`ssb_40959`** (`Sheet1!C2`): FormulaLM `=IF(OR(A2="Sales",A2="Sales-Marketing"),IF(B2="General","Marketing","Sales"),IF(A2="Sales-Marketing",IF(B2="General","Marketing","Sales"),"Marketing"))` → `Sales` (expected `Sales`); Base 1.7B `=IF(A2="Sales", "", IF(ISERROR(SEARCH("-",A2,1)), "Sales", "Marketing"))` (`unsupported_function`)

## Sample Real-Workbook Failures (Honest Error Analysis)

- **`ssb_1563`** (`Sheet1!B2`): Pred `=IF(A2="",LOOKUP(1,--A$2:A$30,B$2:B$30),A2)` → `None` (`unsupported_function`); Ref `=IF(A2="",B1,A2)` → `Red`
- **`ssb_16511`** (`Sheet1!F2`): Pred `=IFERROR(LOOKUP(D2,$A$2:$A$10),0)` → `None` (`unsupported_function`); Ref `=COUNTIF($D$2:D2,D2)` → `1`
- **`ssb_3002`** (`Sheet1!G5`): Pred `=COUNTIFS($E$4:$E$15,E4,$F$4:$F$15,F4)` → `1` (`None`); Ref `=IF(COUNTIFS($E$5:$E$15,E5,$F$5:$F$15,F5)>1,"Multiple","Single")` → `Multiple`
- **`ssb_32255`** (`Sheet1!D2`): Pred `=IF(A4<>"" , J4, "")` → `8.333333333333334` (`None`); Ref `=IF(A2="","",IF(A2=0,1,0))` → `0`
- **`ssb_32612`** (`Sheet1!E2`): Pred `=IF(COUNTIF(H2:H75,I2)=1,"Public Holiday","Not a Public Holiday")` → `Not a Public Holiday` (`None`); Ref `=IFERROR(VLOOKUP(A2,$I$2:$K$16,2,0),TEXT(A2,"ddd"))` → `Mon`
