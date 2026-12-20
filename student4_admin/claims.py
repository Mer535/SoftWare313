"""Claim workflow helpers for Student 4."""
from database import query_one, execute
def has_pending_claim(item_id):
    return query_one("SELECT id FROM claims WHERE item_id=? AND status='Pending'", (item_id,)) is not None
def decide_claim(claim_id, decision, note=''):
    if decision not in {'Approved','Rejected'}: return False
    claim=query_one("SELECT * FROM claims WHERE id=? AND status='Pending'", (claim_id,))
    if not claim: return False
    execute("UPDATE claims SET status=?,admin_note=? WHERE id=?", (decision,note,claim_id))
    if decision=='Approved':
        execute("UPDATE items SET status='Claimed' WHERE id=?", (claim['item_id'],))
        execute("UPDATE claims SET status='Rejected',admin_note='Another claim was approved.' WHERE item_id=? AND id<>? AND status='Pending'",(claim['item_id'],claim_id))
    return True
