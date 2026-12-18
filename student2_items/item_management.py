"""Item lifecycle helpers for Student 2."""
from database import query_one, execute
VALID_STATUSES={'Open','Claimed','Resolved'}
def update_item_status(item_id, status):
    if status not in VALID_STATUSES or not query_one("SELECT id FROM items WHERE id=?", (item_id,)): return False
    execute("UPDATE items SET status=? WHERE id=?", (status,item_id)); return True
def archive_resolved_item(item_id):
    return update_item_status(item_id,'Resolved')
#mkjkjhii