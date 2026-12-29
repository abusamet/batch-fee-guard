# SPDX-License-Identifier: MIT
"""Text / JSON / CSV rendering. Author: Abu Samet Ibna Haque"""
from __future__ import annotations
import csv, io, json
from .core import mask_phone, reminder_draft

def to_dict(rep,lang="en"):
    return {"as_of":rep["as_of"],"totals":rep["totals"],"aging_taka":rep["aging_taka"],
      "batches":rep["batches"],"integrity_flags":rep["integrity_flags"],
      "students":[{"student_id":r.student.student_id,"name":r.student.name,"batch":r.student.batch,
        "guardian_phone_masked":mask_phone(r.student.guardian_phone),
        "expected":r.expected,"paid":r.paid,"due":r.due,"advance":r.advance,
        "verdict":r.verdict,"flags":r.flags,"months_due":r.months_due,
        "reminder":reminder_draft(r,lang) if r.due>0 else ""} for r in rep["students"]]}

def render_json(rep,lang="en"):
    return json.dumps(to_dict(rep,lang),ensure_ascii=False,indent=2)

def render_csv(rep,lang="en"):
    buf=io.StringIO(); wr=csv.writer(buf)
    wr.writerow(["student_id","name","batch","guardian_phone_masked","expected","paid","due","advance","verdict","months_due","flags"])
    for r in rep["students"]:
        wr.writerow([r.student.student_id,r.student.name,r.student.batch,mask_phone(r.student.guardian_phone),
          r.expected,r.paid,r.due,r.advance,r.verdict,
          ";".join(d["charge"] for d in r.months_due),";".join(r.flags)])
    return buf.getvalue().rstrip()

def render_text(rep,lang="en",top=20):
    t=rep["totals"]; a=rep["aging_taka"]; L=[]
    L.append(f"Batch Fee Guard — dues audit as of {rep['as_of']}")
    L.append(f"Students {t['students']} | Expected Tk {t['expected']:,} | Collected Tk {t['collected']:,} "
             f"({t['collection_rate_pct']}%) | Due Tk {t['due']:,} | Advance Tk {t['advance']:,} | Defaulters {t['defaulters']}")
    L.append(f"Aging: current Tk {a['current_month']:,} | 1 month Tk {a['1_month']:,} | "
             f"2 months Tk {a['2_months']:,} | 3+ months Tk {a['3plus_months']:,}")
    L.append("\nPer batch (worst due first):")
    for b in rep["batches"]:
        L.append(f"  {b['batch']}: {b['students']} students, collected {b['collection_rate_pct']}%, "
                 f"due Tk {b['due']:,}, defaulters {b['defaulters']}")
    if rep["integrity_flags"]:
        L.append("\nIntegrity flags:")
        L += [f"  ! {f}" for f in rep["integrity_flags"]]
    due=[r for r in rep["students"] if r.due>0]
    L.append(f"\nTop defaulters (showing {min(top,len(due))} of {len(due)}):")
    for r in due[:top]:
        months=", ".join(d["charge"] for d in r.months_due)
        L.append(f"  {r.student.student_id} {r.student.name} [{r.student.batch}] {r.verdict} "
                 f"due Tk {r.due:,} ({months}) guardian {mask_phone(r.student.guardian_phone) or 'missing'}")
        L.append(f"    Reminder: {reminder_draft(r,lang)}")
    if not due: L.append("  None — every student is paid up.")
    return "\n".join(L)
