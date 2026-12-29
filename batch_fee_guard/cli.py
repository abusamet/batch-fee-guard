# SPDX-License-Identifier: MIT
"""CLI. Author: Abu Samet Ibna Haque"""
from __future__ import annotations
import argparse, sys
from decimal import Decimal
from .core import audit, read_payments, read_students
from .report import render_csv, render_json, render_text

def main(argv=None):
    p=argparse.ArgumentParser(prog="batch-fee-guard",
        description="Offline coaching/batch fee dues audit from two CSV files.")
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("audit",help="audit expected fees against recorded payments")
    a.add_argument("students",help="students CSV")
    a.add_argument("payments",help="payments CSV")
    a.add_argument("--as-of",required=True,help="audit month, YYYY-MM")
    a.add_argument("--format",choices=["text","json","csv"],default="text")
    a.add_argument("--lang",choices=["en","bn"],default="en",help="reminder draft language")
    a.add_argument("--top",type=int,default=20)
    a.add_argument("--max-discount-pct",default="50")
    a.add_argument("--strict",action="store_true",
                   help="exit 2 if any student is 2+ months overdue or integrity flags exist")
    args=p.parse_args(argv)
    try:
        rep=audit(read_students(args.students),read_payments(args.payments),
                  args.as_of,Decimal(args.max_discount_pct))
    except (OSError,ValueError) as e:
        print(f"error: {e}",file=sys.stderr); return 1
    print({"text":lambda:render_text(rep,args.lang,args.top),
           "json":lambda:render_json(rep,args.lang),
           "csv":lambda:render_csv(rep,args.lang)}[args.format]())
    if args.strict and (rep["integrity_flags"] or
            any(r.verdict in ("OVERDUE_2PLUS","LEFT_WITH_DUES","NO_PAYMENT_EVER") for r in rep["students"])):
        return 2
    return 0
