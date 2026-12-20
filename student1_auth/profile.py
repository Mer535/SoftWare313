"""Profile and account helpers for Student 1."""
from database import query_all, execute

def get_user_activity(user_id):
    reports = query_all("SELECT id,title,status,created_at FROM items WHERE user_id=? ORDER BY id DESC", (user_id,))
    claims = query_all("SELECT c.id,c.status,c.admin_note,c.created_at,i.title FROM claims c JOIN items i ON i.id=c.item_id WHERE c.claimant_id=? ORDER BY c.id DESC", (user_id,))
    return reports, claims

def deactivate_user(user_id):
    execute("UPDATE users SET is_active=0 WHERE id=?", (user_id,))
    execute("DELETE FROM sessions WHERE user_id=?", (user_id,))