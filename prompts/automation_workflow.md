# Automation Workflow — Monthly Fee Close

## On the 1st of each month
1. Export the student register and the payment diary to CSV.
2. Run the audit for the month just ended with `--strict`.
3. If exit code is 2, review integrity flags first (duplicate receipts,
   unknown-student payments), fix the diary, and re-run.
4. Send the BN reminder drafts to guardians of OVERDUE_1 and OVERDUE_2PLUS
   students only after teacher approval; DUE_CURRENT gets a gentle note.
5. File the JSON output with the month name for year-end comparison.

## Weekly (optional)
- Re-run with `--format csv` and compare the defaulter list against last week;
  anyone newly 2+ months overdue gets a personal call from the teacher.

## Guardrails
- No auto-sending. No full phone numbers in shared reports.
- Discounts above the cap need the director's written approval before the
  next run; raise `--max-discount-pct` only with that approval recorded.
