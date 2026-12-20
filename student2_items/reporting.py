"""Validation helpers for Student 2 reporting workflow."""
from datetime import date
ALLOWED_CATEGORIES = {'Electronics','Books & Notes','ID / Cards','Keys','Clothing','Bags','Accessories','Other'}
def validate_report(item_type, title, description, category, location, item_date):
    if item_type not in {'Lost','Found'}: return False, "Choose Lost or Found."
    if category not in ALLOWED_CATEGORIES: return False, "Choose a valid category."
    if not all(str(x or '').strip() for x in (title,description,location)): return False, "Complete title, description and location."
    try:
        parsed=date.fromisoformat(item_date)
        if parsed > date.today(): return False, "Date cannot be in the future."
    except (ValueError, TypeError): return False, "Enter date as YYYY-MM-DD."
    return True, ""
#hhguyiui