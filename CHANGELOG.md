# Changelog

## [0.1.0] - 2026-12-29
### Added
- Offline coaching/batch fee dues audit from students + payments CSVs.
- FIFO allocation across admission and monthly charges, discount handling,
  joined/left month windows, advance detection.
- Verdicts PAID_UP, ADVANCE_PAID, DUE_CURRENT, PARTIAL, OVERDUE_1,
  OVERDUE_2PLUS, LEFT_WITH_DUES, NO_PAYMENT_EVER.
- Aging buckets, per-batch collection rate, integrity flags (duplicate
  receipt/payment, unknown student, payment before joining/after leaving,
  discount over cap), masked guardian phones, EN/BN reminder drafts.
- Text/JSON/CSV output and `--strict` exit code for monthly close automation.
