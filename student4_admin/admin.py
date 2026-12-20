"""Administration analytics helpers for Student 4."""
from database import query_one, query_all
def get_platform_analytics():
    return {
      'users': query_one('SELECT COUNT(*) n FROM users')['n'],
      'reports': query_one('SELECT COUNT(*) n FROM items')['n'],
      'pending_claims': query_one("SELECT COUNT(*) n FROM claims WHERE status='Pending'")['n'],
      'recovered_items': query_one("SELECT COUNT(*) n FROM items WHERE status='Resolved'")['n'],
    }
def get_audit_log(action=''):
    return query_all("SELECT a.*,u.username FROM admin_actions a JOIN users u ON u.id=a.admin_id WHERE (?='' OR a.action LIKE ?) ORDER BY a.id DESC",(action,f'%{action}%'))
