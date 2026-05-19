#!/usr/bin/env python3
"""
Magento 2 — Price Index Auditor
================================
Detects price mismatches between catalog_product_index_price
and catalog_product_index_price_replica.

Usage:
  python audit.py                        # Audit all products
  python audit.py --skus 38977 49168     # Audit specific entity IDs
  python audit.py --email                # Send email report
  python audit.py --sms                  # Send SMS alert
  python audit.py --email --sms          # Send both
  python audit.py --export               # Export CSV to ./reports/
  python audit.py --all                  # Email + SMS + CSV
"""

import argparse
import sys
from datetime import datetime
from colorama import Fore, Style, init

import os
from magento.auditor import fetch_mismatches
from magento.report import print_terminal, export_csv, build_email_body
from magento.notifier import send_email, send_sms, sms_summary

init(autoreset=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit Magento 2 price index tables for mismatches."
    )
    parser.add_argument(
        "--skus",
        nargs="+",
        type=int,
        metavar="ENTITY_ID",
        help="One or more product entity IDs to audit (default: all products).",
    )
    parser.add_argument(
        "--email",
        action="store_true",
        help="Send the audit report via email.",
    )
    parser.add_argument(
        "--sms",
        action="store_true",
        help="Send an SMS alert via Twilio.",
    )
    parser.add_argument(
        "--export",
        action="store_true",
        help="Export mismatches to a CSV file in ./reports/.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Enable email, SMS, and CSV export.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.all:
        args.email = args.sms = args.export = True

    # ── Header ──────────────────────────────────────────────────────────────────
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    scope = f"entity_ids={args.skus}" if args.skus else "all products"
    print(Fore.WHITE + Style.BRIGHT + f"\n{'─' * 60}")
    print(f"  Magento 2 · Price Index Auditor")
    print(f"  {now}  |  scope: {scope}")
    print(f"{'─' * 60}\n" + Style.RESET_ALL)

    # ── Run audit ───────────────────────────────────────────────────────────────
    ssh_host = os.getenv("SSH_HOST")
    conn_mode = f"SSH tunnel -> {ssh_host}" if ssh_host else "direct MySQL"
    print(f"  Connecting via {conn_mode}...")
    try:
        mismatches = fetch_mismatches(entity_ids=args.skus)
    except Exception as exc:
        print(Fore.RED + f"\n✘  DB error: {exc}\n")
        sys.exit(1)

    # ── Terminal output ─────────────────────────────────────────────────────────
    print_terminal(mismatches)

    # ── CSV export ──────────────────────────────────────────────────────────────
    csv_path = None
    if args.export and mismatches:
        csv_path = export_csv(mismatches, output_dir="reports")
        print(Fore.CYAN + f"📄 CSV exported: {csv_path}\n")

    # ── Email ───────────────────────────────────────────────────────────────────
    if args.email:
        subject = (
            f"[Digidirect] Price Index Audit — "
            f"{'⚠ ' + str(len(mismatches)) + ' mismatch(es)' if mismatches else '✔ All clear'}"
        )
        body = build_email_body(mismatches)
        try:
            send_email(subject, body, attachment_path=csv_path)
        except Exception as exc:
            print(Fore.YELLOW + f"⚠  Email failed: {exc}\n")

    # ── SMS ─────────────────────────────────────────────────────────────────────
    if args.sms:
        try:
            send_sms(sms_summary(mismatches))
        except Exception as exc:
            print(Fore.YELLOW + f"⚠  SMS failed: {exc}\n")

    # ── Exit code ───────────────────────────────────────────────────────────────
    sys.exit(1 if mismatches else 0)


if __name__ == "__main__":
    main()
