from database import query_all
def search_items(keyword='', category='All', location='', item_type='All', status='All', start='', end='', sort='newest'):
    sql="SELECT * FROM items WHERE 1=1"; args=[]
    if keyword.strip():
        sql += " AND (title LIKE ? OR description LIKE ?)"; args += [f"%{keyword.strip()}%"]*2
    if category!='All': sql += " AND category=?"; args.append(category)
    if location.strip(): sql += " AND location LIKE ?"; args.append(f"%{location.strip()}%")
    if item_type in ('Lost','Found'): sql += " AND item_type=?"; args.append(item_type)
    if status in ('Open','Claimed','Resolved'): sql += " AND status=?"; args.append(status)
    if start: sql += " AND item_date>=?"; args.append(start)
    if end: sql += " AND item_date<=?"; args.append(end)
    sql += " ORDER BY " + ("title COLLATE NOCASE" if sort=='name' else "item_date ASC" if sort=='oldest' else "item_date DESC")
    return query_all(sql,args)