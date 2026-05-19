from decimal import Decimal
from magento.db import get_connection, tunnel_context


# Columns to compare between the two index tables
PRICE_COLUMNS = ["price", "final_price", "min_price", "max_price", "tier_price"]


def fetch_mismatches(entity_ids: list[int] | None = None) -> list[dict]:
    """
    Compare catalog_product_index_price vs catalog_product_index_price_replica
    and return rows where any price column differs.

    Args:
        entity_ids: Optional list of product entity IDs to narrow the audit.
                    If None, all products are scanned.

    Returns:
        List of dicts describing each mismatch, one per differing column per row.
    """
    where_clause = ""
    params = []
    if entity_ids:
        placeholders = ", ".join(["%s"] * len(entity_ids))
        where_clause = f"WHERE p.entity_id IN ({placeholders})"
        params = entity_ids

    query = f"""
        SELECT
            p.entity_id,
            p.customer_group_id,
            p.website_id,
            {", ".join(f"p.{col} AS p_{col}, r.{col} AS r_{col}" for col in PRICE_COLUMNS)}
        FROM catalog_product_index_price p
        JOIN catalog_product_index_price_replica r
          ON  p.entity_id         = r.entity_id
          AND p.customer_group_id = r.customer_group_id
          AND p.website_id        = r.website_id
        {where_clause}
    """

    mismatches = []

    with tunnel_context() as tunnel:
        conn = get_connection(tunnel)
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

    for row in rows:
        for col in PRICE_COLUMNS:
            live_val    = row[f"p_{col}"]
            replica_val = row[f"r_{col}"]

            # Normalise to Decimal for reliable comparison (handles None gracefully)
            live_dec    = Decimal(str(live_val))    if live_val    is not None else None
            replica_dec = Decimal(str(replica_val)) if replica_val is not None else None

            if live_dec != replica_dec:
                mismatches.append(
                    {
                        "entity_id":        row["entity_id"],
                        "customer_group_id": row["customer_group_id"],
                        "website_id":        row["website_id"],
                        "column":            col,
                        "live_value":        live_val,
                        "replica_value":     replica_val,
                        "delta": (
                            float(live_dec - replica_dec)
                            if live_dec is not None and replica_dec is not None
                            else "N/A"
                        ),
                    }
                )

    return mismatches
