
import database as db
from datetime import datetime


def match_lost_and_found():

    # Retrieve all open lost items
    lost_items = db.query_all("""
        SELECT *
        FROM items
        WHERE item_type = 'Lost'
          AND status = 'Open'
    """)

    # Retrieve all open found items
    found_items = db.query_all("""
        SELECT *
        FROM items
        WHERE item_type = 'Found'
          AND status = 'Open'
    """)

    matches_found = 0

    for lost in lost_items:

        for found in found_items:

            # Compare categories (case-insensitive)
            if lost["category"].strip().lower() == found["category"].strip().lower():

                # Prevent matching an item with itself
                if lost["id"] == found["id"]:
                    continue

                # Check if this match already exists
                existing = db.query_one("""
                    SELECT id
                    FROM matches
                    WHERE lost_item_id = ?
                      AND found_item_id = ?
                """, (lost["id"], found["id"]))

                if existing:
                    continue

                # Store the match
                db.execute("""
                    INSERT INTO matches
                    (lost_item_id, found_item_id, score, created_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    lost["id"],
                    found["id"],
                    1.0,
                    datetime.now().isoformat(timespec="seconds")
                ))

                matches_found += 1

    return matches_found
