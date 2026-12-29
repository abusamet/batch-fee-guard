<p align="center"><img src="assets/banner.svg" alt="Batch Fee Guard" width="100%"></p>

# Batch Fee Guard

**Who paid, who owes, and who left with dues — a coaching centre's whole fee diary audited from two CSV files, fully offline.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/abusamet/batch-fee-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/abusamet/batch-fee-guard/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](pyproject.toml)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

## Why This Exists

In Bangladesh, a private batch teacher can teach 600+ students across batches of 70–90, and almost all of it still runs on paper: assistants collect cash, write it in a diary, and phone parents one by one about dues. Coaching guides published in December 2026 call the monthly fee the hardest part of the job — who has paid, who has not, who paid half by bKash, and who quietly left owing two months. A centre with 300 students at Tk 2,000 can lose over Tk 2 lakh a year to fees that are a month late or never paid.

Full coaching ERPs exist, but they ask a paper-diary teacher to adopt a whole platform. Batch Fee Guard is the opposite: export (or type) two CSVs, run one command, and get the exact dues list, aging, and reminder drafts — no account, no server, no student data leaving the office computer.

## Key Features

- **FIFO allocation** — every payment covers the oldest open charge first (admission, then monthly fees), so partial and half payments land where they belong.
- **Real coaching rules** — per-batch monthly fee, admission fee, percentage discounts, joined/left month windows, advance payments for next month.
- **Eight verdicts** — `PAID_UP`, `ADVANCE_PAID`, `DUE_CURRENT`, `PARTIAL`, `OVERDUE_1`, `OVERDUE_2PLUS`, `LEFT_WITH_DUES`, `NO_PAYMENT_EVER`.
- **Aging in taka** — current month / 1 / 2 / 3+ months, plus per-batch collection rate so the director sees which batch leaks.
- **Diary integrity flags** — duplicate receipt numbers, possible duplicate payments, payments for unknown students, payment before joining or after leaving, discounts above a configurable cap, missing guardian phone.
- **Privacy by default** — guardian phones are masked (`0171***002`) in every output format; reminder drafts are generated, never sent.
- **EN/BN reminder drafts**, text/JSON/CSV output, and a `--strict` exit code (2) for monthly-close automation.
- **Zero dependencies** — Python 3.9+ standard library only; 13 tests.

## Architecture

<p align="center"><img src="assets/architecture.svg" alt="Batch Fee Guard data flow" width="100%"></p>

`students.csv` + `payments.csv` → expected charges (admission + discounted monthly fees inside the joined/left window) → FIFO allocation of recorded payments → per-student verdicts and aging → per-batch summary, integrity flags, and reminder drafts. Everything runs locally; nothing is uploaded anywhere.

## Quick Start

```bash
git clone https://github.com/abusamet/batch-fee-guard.git
cd batch-fee-guard
python -m batch_fee_guard audit examples/students.csv examples/payments.csv --as-of 2026-12
```

Verified output on the bundled fictional sample:

```text
Batch Fee Guard — dues audit as of 2026-12
Students 5 | Expected Tk 36,700 | Collected Tk 26,500 (72.2%) | Due Tk 10,200 | Advance Tk 2,000 | Defaulters 3
Aging: current Tk 4,300 | 1 month Tk 3,400 | 2 months Tk 2,500 | 3+ months Tk 0

Per batch (worst due first):
  HSC-Math: 2 students, collected 55.9%, due Tk 7,500, defaulters 2
  SSC-Physics: 3 students, collected 86.3%, due Tk 2,700, defaulters 1
```

More options:

```bash
# Bangla reminder drafts, JSON for your own tooling
python -m batch_fee_guard audit students.csv payments.csv --as-of 2026-12 --lang bn --format json

# Monthly close gate: exit 2 if anyone is 2+ months overdue or the diary has integrity flags
python -m batch_fee_guard audit students.csv payments.csv --as-of 2026-12 --strict
```

### Input format

`students.csv`: `student_id,name,batch,monthly_fee,admission_fee,joined_month,left_month,discount_pct,guardian_phone` (months as `YYYY-MM`; `left_month` may be empty).

`payments.csv`: `payment_id,student_id,month,amount,method,date,receipt_no` — one row per receipt, cash/bKash/Nagad alike.

Run the tests:

```bash
python -m pytest tests -q
```

## Agentic Prompts & Automation

- [`prompts/system_agent.md`](prompts/system_agent.md) — a ready-to-use system prompt for an AI assistant that runs the monthly fee audit, reports collection rate → aging → integrity flags → top defaulters, never prints a full guardian phone, and never sends reminders itself.
- [`prompts/automation_workflow.md`](prompts/automation_workflow.md) — the 1st-of-month close workflow: export, audit with `--strict`, fix diary flags, teacher-approved reminders, file the JSON.

## Honest Limitations

- This is an auditor, not a coaching ERP: no attendance, model-test results, SMS sending, or online payment collection.
- It trusts the CSVs you give it — a payment never written in the diary cannot be detected, only flagged around (duplicate receipts, gaps, unknown students).
- Fees are monthly; per-class or per-course instalment plans are modelled only through the admission fee and discount fields.
- Not published on PyPI; install from source as shown above.

## Roadmap

- Course-fee instalment schedules alongside monthly batches.
- Guardian-wise rollup when siblings share one phone number.
- Attendance-absence risk flag joined from a third CSV.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Sample data must stay fictional — never commit a real student's name or guardian phone.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Abu Samet Ibna Haque.
