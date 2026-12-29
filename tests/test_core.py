# SPDX-License-Identifier: MIT
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from decimal import Decimal
from batch_fee_guard.core import audit, mask_phone, month_label, parse_month, read_payments, read_students, reminder_draft
from batch_fee_guard.cli import main

EX=os.path.join(os.path.dirname(__file__),"..","examples")
def rep():
    return audit(read_students(os.path.join(EX,"students.csv")),
                 read_payments(os.path.join(EX,"payments.csv")),"2026-12")
def by_id(r): return {x.student.student_id:x for x in r["students"]}

def test_month_roundtrip():
    assert month_label(parse_month("2026-12"))=="2026-12"
    assert parse_month("2027-01")-parse_month("2026-12")==1
def test_paid_up():
    r=by_id(rep())["S001"]; assert r.verdict=="PAID_UP" and r.due==0 and r.expected==9000
def test_discount_and_partial():
    r=by_id(rep())["S002"]
    assert r.student.effective_fee==1800
    assert r.due==1800*4+1000-5500  # 2700
    assert r.verdict in ("OVERDUE_1","OVERDUE_2PLUS","PARTIAL")
def test_current_month_due():
    r=by_id(rep())["S003"]; assert r.due==2500 and r.verdict=="DUE_CURRENT"
def test_left_with_dues_and_no_phone():
    r=by_id(rep())["S004"]
    assert r.verdict=="LEFT_WITH_DUES" and "NO_GUARDIAN_PHONE" in r.flags and r.due==5000
def test_advance_paid():
    r=by_id(rep())["S005"]; assert r.verdict=="ADVANCE_PAID" and r.advance==2000
def test_totals_and_aging():
    r=rep(); t=r["totals"]
    assert t["due"]==sum(x.due for x in r["students"])
    assert sum(r["aging_taka"].values())==t["due"]
    assert 0<t["collection_rate_pct"]<100
def test_batch_summary():
    b={x["batch"]:x for x in rep()["batches"]}
    assert b["SSC-Physics"]["students"]==3 and b["HSC-Math"]["defaulters"]==2
def test_mask_phone():
    assert mask_phone("01710000001")=="0171***001" and mask_phone("")==""
def test_reminder_languages():
    r=by_id(rep())["S003"]
    assert "Tk 2500" in reminder_draft(r,"en")
    assert "2500" in reminder_draft(r,"bn")
def test_integrity_flags(tmp_path=None):
    import tempfile, csv
    d=tempfile.mkdtemp()
    sp=os.path.join(d,"s.csv"); pp=os.path.join(d,"p.csv")
    open(sp,"w").write("student_id,name,batch,monthly_fee,admission_fee,joined_month,left_month,discount_pct,guardian_phone\n"
                       "S1,Test One,B1,1000,0,2026-11,,80,01710000009\n")
    open(pp,"w").write("payment_id,student_id,month,amount,method,date,receipt_no\n"
                       "P1,S9,2026-11,1000,cash,2026-11-02,R1\n"
                       "P2,S1,2026-10,200,cash,2026-10-02,R1\n")
    r=audit(read_students(sp),read_payments(pp),"2026-12")
    flags=" ".join(r["integrity_flags"])
    assert "UNKNOWN_STUDENT_PAYMENT" in flags
    assert "DUPLICATE_RECEIPT" in flags
    assert "PAYMENT_BEFORE_JOINING" in flags
    assert "DISCOUNT_OVER_CAP" in flags
def test_cli_strict_exit(capsys=None):
    code=main(["audit",os.path.join(EX,"students.csv"),os.path.join(EX,"payments.csv"),
               "--as-of","2026-12","--strict"])
    assert code==2
def test_cli_json_exit():
    code=main(["audit",os.path.join(EX,"students.csv"),os.path.join(EX,"payments.csv"),
               "--as-of","2026-12","--format","json"])
    assert code==0
