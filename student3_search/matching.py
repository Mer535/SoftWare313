from difflib import SequenceMatcher
import database as db
from datetime import datetime

def similarity(text1, text2):
    """Calculate text similarity between two strings."""

    if not text1 or not text2:
        return 0.0

    return SequenceMatcher(
        None,
        text1.strip().lower(),
        text2.strip().lower()
    ).ratio()


def calculate_match_score(lost_item, found_item):
    """Calculate matching score between lost and found reports."""

    score = 0.0

    # Category matching: 50%
    if lost_item["category"].strip().lower() == found_item["category"].strip().lower():
        score += 0.5

    # Description similarity: 30%
    score += similarity(
        lost_item["description"],
        found_item["description"]
    ) * 0.3

    # Location similarity: 20%
    score += similarity(
        lost_item["location"],
        found_item["location"]
    ) * 0.2

    return round(score, 2)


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
            score = calculate_match_score(lost, found)

            if score >= 0.5:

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
                    score,
                    datetime.now().isoformat(timespec="seconds")
                ))

                matches_found += 1

    return matches_found
