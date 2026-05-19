import csv
import os
from datetime import datetime
from tabulate import tabulate
from colorama import Fore, Style, init

init(autoreset=True)

HEADERS = ["entity_id", "customer_group_id", "website_id", "column", "live_value", "replica_value", "delta"]


def print_terminal(mismatches: list[dict]) -> None:
    """Print a colour-coded mismatch table to stdout."""
    if not mismatches:
        print(Fore.GREEN + "\n✔  No price mismatches found. Index tables are in sync.\n")
        return

    print(
        Fore.RED
        + f"\n✘  {len(mismatches)} price mismatch(es) detected:\n"
        + Style.RESET_ALL
    )

    rows = []
    for m in mismatches:
        delta = m["delta"]
        delta_str = (
            (Fore.RED + f"+{delta:.4f}" if delta > 0 else Fore.YELLOW + f"{delta:.4f}")
            if isinstance(delta, float)
            else delta
        )
        rows.append(
            [
                m["entity_id"],
                m["customer_group_id"],
                m["website_id"],
                Fore.CYAN + m["column"] + Style.RESET_ALL,
                m["live_value"],
                m["replica_value"],
                delta_str + Style.RESET_ALL,
            ]
        )

    print(tabulate(rows, headers=HEADERS, tablefmt="rounded_outline"))
    print()


def export_csv(mismatches: list[dict], output_dir: str = ".") -> str | None:
    """Write mismatches to a timestamped CSV file. Returns the file path."""
    if not mismatches:
        return None

    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(output_dir, f"price_mismatch_{timestamp}.csv")

    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=HEADERS)
        writer.writeheader()
        writer.writerows(mismatches)

    return filename


def build_email_body(mismatches: list[dict]) -> str:
    """Return a plain-text email body summarising the mismatches."""
    if not mismatches:
        return "Price index audit completed. No mismatches found."

    lines = [
        f"Price Index Audit — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"{len(mismatches)} mismatch(es) detected between catalog_product_index_price and _replica.",
        "",
        tabulate(
            [[m[h] for h in HEADERS] for m in mismatches],
            headers=HEADERS,
            tablefmt="grid",
        ),
        "",
        "Recommended fix: delete the affected replica rows and re-run the price indexer.",
        "  DELETE FROM catalog_product_index_price_replica WHERE entity_id IN (...);",
        "  php bin/magento indexer:reindex catalog_product_price",
    ]
    return "\n".join(lines)
