# Magento 2 — Price Index Auditor

Detects price mismatches between `catalog_product_index_price` and `catalog_product_index_price_replica` — the root cause of stale/incorrect prices on the storefront.

---

## Setup

```bash
git clone <repo>
cd price-index-auditor
pip install -r requirements.txt
cp .env.example .env
# Fill in your SSH, DB, SMTP, and Twilio credentials
```

### Getting your SSH credentials (Adobe Commerce Cloud / Upsun)

```bash
# List your environments and grab the SSH connection string
magento-cloud ssh --pipe -e <environment>

# It looks like:
# your-project-id-env-id--app@ssh.us-3.magento.cloud

# SSH_USER = everything before the @
# SSH_HOST = everything after the @
```

> The DB credentials (`DB_NAME`, `DB_USER`, `DB_PASSWORD`) can be found via:
> ```bash
> magento-cloud relationships -e <environment> | grep -A 10 database
> ```

---

## Usage

```bash
# Audit all products (terminal output only)
python audit.py

# Audit specific entity IDs
python audit.py --skus 38977 49168

# Send email report
python audit.py --email

# Send SMS alert via Twilio
python audit.py --sms

# Export mismatches to CSV
python audit.py --export

# All of the above
python audit.py --all

# Combine as needed
python audit.py --skus 38977 --email --export
```

---

## What it checks

Compares these columns per `(entity_id, customer_group_id, website_id)` combination:

| Column | Description |
|---|---|
| `price` | Base price |
| `final_price` | After discounts/rules |
| `min_price` | Minimum variant price |
| `max_price` | Maximum variant price |
| `tier_price` | Tier/group pricing |

---

## Fix for detected mismatches

```sql
-- Delete stale replica rows
DELETE FROM catalog_product_index_price_replica
WHERE entity_id IN (38977, 49168);

-- Then reindex
php bin/magento indexer:reindex catalog_product_price
```

---

## Exit codes

| Code | Meaning |
|---|---|
| `0` | No mismatches — index tables in sync |
| `1` | Mismatches detected |

Useful for piping into CI checks or monitoring scripts.

---

## Project structure

```
price-index-auditor/
├── audit.py              # CLI entry point
├── magento/
│   ├── db.py             # MySQL connection
│   ├── auditor.py        # Mismatch detection logic
│   ├── report.py         # Terminal output + CSV export
│   └── notifier.py       # Email (SMTP) + SMS (Twilio)
├── reports/              # CSV output directory (auto-created)
├── .env.example
└── requirements.txt
```
