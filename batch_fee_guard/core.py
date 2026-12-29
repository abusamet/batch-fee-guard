# SPDX-License-Identifier: MIT
"""Core audit logic: expected fees vs recorded payments, FIFO allocation.

Author: Abu Samet Ibna Haque
All money is integer taka. No network, no third-party dependencies.
"""
from __future__ import annotations
import csv, re
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP

MONTH_RE=re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")

def parse_month(s):
    m=MONTH_RE.match((s or "").strip())
    if not m: raise ValueError(f"bad month {s!r}, expected YYYY-MM")
    return int(m.group(1))*12+int(m.group(2))-1

def month_label(idx):
    return f"{idx//12:04d}-{idx%12+1:02d}"

def money(s):
    s=str(s or "").strip().replace(",","")
    if not s: return 0
    return int(Decimal(s).quantize(Decimal("1"),rounding=ROUND_HALF_UP))

def mask_phone(p):
    d=re.sub(r"\D","",p or "")
    if len(d)<7: return "***" if d else ""
    return d[:4]+"***"+d[-3:]

@dataclass
class Student:
    student_id:str; name:str; batch:str; monthly_fee:int; admission_fee:int
    joined:int; left:int|None; discount_pct:Decimal; guardian_phone:str
    @property
    def effective_fee(self):
        return int((Decimal(self.monthly_fee)*(Decimal(100)-self.discount_pct)/Decimal(100)).quantize(Decimal("1"),rounding=ROUND_HALF_UP))

@dataclass
class Payment:
    payment_id:str; student_id:str; month:int|None; amount:int; method:str; date:str; receipt_no:str

@dataclass
class StudentResult:
    student:Student; expected:int; paid:int; due:int; advance:int
    months_due:list; oldest_due_age:int|None; verdict:str; flags:list=field(default_factory=list)

def read_students(path):
    out=[]
    with open(path,newline="",encoding="utf-8-sig") as f:
        for i,row in enumerate(csv.DictReader(f),2):
            try:
                left=(row.get("left_month") or "").strip()
                out.append(Student(
                    student_id=(row.get("student_id") or "").strip(),
                    name=(row.get("name") or "").strip(),
                    batch=(row.get("batch") or "").strip() or "(no batch)",
                    monthly_fee=money(row.get("monthly_fee")),
                    admission_fee=money(row.get("admission_fee")),
                    joined=parse_month(row.get("joined_month")),
                    left=parse_month(left) if left else None,
                    discount_pct=Decimal(str(row.get("discount_pct") or "0").strip() or "0"),
                    guardian_phone=(row.get("guardian_phone") or "").strip()))
            except Exception as e:
                raise ValueError(f"{path} line {i}: {e}") from e
    return out

def read_payments(path):
    out=[]
    with open(path,newline="",encoding="utf-8-sig") as f:
        for i,row in enumerate(csv.DictReader(f),2):
            try:
                m=(row.get("month") or "").strip()
                out.append(Payment(
                    payment_id=(row.get("payment_id") or "").strip(),
                    student_id=(row.get("student_id") or "").strip(),
                    month=parse_month(m) if m else None,
                    amount=money(row.get("amount")),
                    method=(row.get("method") or "").strip().lower(),
                    date=(row.get("date") or "").strip(),
                    receipt_no=(row.get("receipt_no") or "").strip()))
            except Exception as e:
                raise ValueError(f"{path} line {i}: {e}") from e
    return out

def audit(students,payments,as_of,max_discount_pct=Decimal("50")):
    """Return dict with per-student results, batch summary, integrity flags."""
    as_idx=parse_month(as_of)
    by_id={s.student_id:s for s in students}
    integrity=[]
    # duplicate student ids
    seen=set()
    for s in students:
        if s.student_id in seen: integrity.append(f"DUPLICATE_STUDENT_ID {s.student_id}")
        seen.add(s.student_id)
        if s.left is not None and s.left<s.joined:
            integrity.append(f"LEFT_BEFORE_JOINED {s.student_id}")
        if s.discount_pct>max_discount_pct:
            integrity.append(f"DISCOUNT_OVER_CAP {s.student_id} {s.discount_pct}% > {max_discount_pct}%")
        if s.monthly_fee<=0:
            integrity.append(f"ZERO_MONTHLY_FEE {s.student_id}")
    # payment integrity
    receipts={}; dup_pay={}
    for p in payments:
        if p.student_id not in by_id:
            integrity.append(f"UNKNOWN_STUDENT_PAYMENT {p.payment_id} -> {p.student_id}")
        if p.amount<=0:
            integrity.append(f"NON_POSITIVE_PAYMENT {p.payment_id} Tk {p.amount}")
        if p.receipt_no:
            if p.receipt_no in receipts:
                integrity.append(f"DUPLICATE_RECEIPT {p.receipt_no} ({receipts[p.receipt_no]}, {p.payment_id})")
            receipts[p.receipt_no]=p.payment_id
        key=(p.student_id,p.month,p.amount,p.date)
        if key in dup_pay and p.date:
            integrity.append(f"POSSIBLE_DUPLICATE_PAYMENT {dup_pay[key]} / {p.payment_id} Tk {p.amount}")
        dup_pay[key]=p.payment_id
        st=by_id.get(p.student_id)
        if st and p.month is not None:
            if p.month<st.joined:
                integrity.append(f"PAYMENT_BEFORE_JOINING {p.payment_id} {month_label(p.month)}")
            if st.left is not None and p.month>st.left:
                integrity.append(f"PAYMENT_AFTER_LEAVING {p.payment_id} {month_label(p.month)}")

    pays_by={}
    for p in payments:
        if p.student_id in by_id and p.amount>0:
            pays_by.setdefault(p.student_id,[]).append(p)

    results=[]
    for s in students:
        end=min(as_idx, s.left) if s.left is not None else as_idx
        charges=[]  # (label, month_idx_or_None_for_admission, amount)
        if s.admission_fee>0 and s.joined<=as_idx:
            charges.append(("admission",None,s.admission_fee))
        m=s.joined
        while m<=end:
            charges.append((month_label(m),m,s.effective_fee)); m+=1
        expected=sum(c[2] for c in charges)
        paid=sum(p.amount for p in pays_by.get(s.student_id,[]))
        # FIFO allocation
        remaining=paid; months_due=[]; oldest=None
        for label,idx,amt in charges:
            covered=min(remaining,amt); remaining-=covered
            if covered<amt:
                months_due.append({"charge":label,"amount":amt,"covered":covered,"short":amt-covered})
                if oldest is None:
                    oldest=(as_idx-idx) if idx is not None else (as_idx-s.joined)
        due=max(expected-paid,0); advance=max(paid-expected,0)
        flags=[]
        if due>0 and not s.guardian_phone: flags.append("NO_GUARDIAN_PHONE")
        if s.discount_pct>max_discount_pct: flags.append("DISCOUNT_OVER_CAP")
        left=s.left is not None and s.left<=as_idx
        if due==0 and advance>0: verdict="ADVANCE_PAID"
        elif due==0: verdict="PAID_UP"
        elif paid==0: verdict="NO_PAYMENT_EVER"
        elif left: verdict="LEFT_WITH_DUES"
        elif oldest is not None and oldest>=2: verdict="OVERDUE_2PLUS"
        elif oldest==1: verdict="OVERDUE_1"
        elif any(d["covered"]>0 for d in months_due): verdict="PARTIAL"
        else: verdict="DUE_CURRENT"
        results.append(StudentResult(s,expected,paid,due,advance,months_due,oldest,verdict,flags))

    batches={}
    for r in results:
        b=batches.setdefault(r.student.batch,{"batch":r.student.batch,"students":0,"expected":0,"paid":0,"due":0,"advance":0,"defaulters":0})
        b["students"]+=1; b["expected"]+=r.expected; b["paid"]+=min(r.paid,r.expected)
        b["due"]+=r.due; b["advance"]+=r.advance
        if r.due>0: b["defaulters"]+=1
    for b in batches.values():
        b["collection_rate_pct"]=round(100*b["paid"]/b["expected"],1) if b["expected"] else 100.0

    aging={"current_month":0,"1_month":0,"2_months":0,"3plus_months":0}
    for r in results:
        for d in r.months_due:
            if d["charge"]=="admission": age=as_idx-r.student.joined
            else: age=as_idx-parse_month(d["charge"])
            key="current_month" if age<=0 else "1_month" if age==1 else "2_months" if age==2 else "3plus_months"
            aging[key]+=d["short"]

    totals={"students":len(results),"expected":sum(r.expected for r in results),
            "collected":sum(min(r.paid,r.expected) for r in results),
            "due":sum(r.due for r in results),"advance":sum(r.advance for r in results),
            "defaulters":sum(1 for r in results if r.due>0)}
    totals["collection_rate_pct"]=round(100*totals["collected"]/totals["expected"],1) if totals["expected"] else 100.0
    results.sort(key=lambda r:(-r.due,r.student.batch,r.student.student_id))
    return {"as_of":as_of,"totals":totals,"aging_taka":aging,
            "batches":sorted(batches.values(),key=lambda b:-b["due"]),
            "students":results,"integrity_flags":integrity}

def reminder_draft(r,lang="en"):
    s=r.student; months=", ".join(d["charge"] for d in r.months_due)
    if lang=="bn":
        return (f"আসসালামু আলাইকুম, {s.name}-এর {months} মাসের বেতন বাবদ মোট {r.due} টাকা বাকি আছে। "
                f"অনুগ্রহ করে অফিসে বা মোবাইল ব্যাংকিংয়ে পরিশোধ করে রসিদ নিন। ধন্যবাদ।")
    return (f"Assalamu alaikum, Tk {r.due} is due for {s.name} ({months}). "
            f"Please pay at the office or by mobile banking and collect your receipt. Thank you.")
