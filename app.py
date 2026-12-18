from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory
from functools import wraps
from datetime import datetime, date
from pathlib import Path
from werkzeug.utils import secure_filename
import sqlite3, os, secrets
from io import BytesIO
from PIL import Image, UnidentifiedImageError
import database
from database import init_db, query_all, query_one, execute
from student1_auth.auth import hash_password, verify_password
from student3_search.matching import calculate_match_score, similarity

BASE = Path(__file__).resolve().parent
UPLOAD_DIR = BASE / 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
MAX_IMAGE_BYTES = 5 * 1024 * 1024

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY', 'change-this-secret-before-deployment'), MAX_CONTENT_LENGTH=MAX_IMAGE_BYTES)
    if test_config: app.config.update(test_config)
    init_db()
    UPLOAD_DIR.mkdir(exist_ok=True)

    def current_user():
        uid = session.get('user_id')
        if not uid: return None
        user = query_one('SELECT id, username, full_name, email, phone, role, is_active FROM users WHERE id=?', (uid,))
        if not user or not user['is_active']:
            token = session.get('session_token')
            if token: execute('DELETE FROM sessions WHERE session_token=?', (token,))
            session.clear(); return None
        return user

    def login_required(fn):
        @wraps(fn)
        def wrapped(*a, **kw):
            if not current_user():
                flash('Please log in to continue.', 'error'); return redirect(url_for('index'))
            return fn(*a, **kw)
        return wrapped

    def admin_required(fn):
        @wraps(fn)
        @login_required
        def wrapped(*a, **kw):
            if current_user()['role'] != 'admin':
                flash('Administrator access only.', 'error'); return redirect(url_for('dashboard'))
            return fn(*a, **kw)
        return wrapped

    def log_action(admin_id, action, target_type, target_id):
        execute('INSERT INTO admin_actions(admin_id,action,target_type,target_id,created_at) VALUES(?,?,?,?,?)',
                (admin_id, action, target_type, target_id, datetime.now().isoformat(timespec='seconds')))

    @app.context_processor
    def inject_user(): return {'current_user': current_user(), 'today': date.today().isoformat()}

    @app.route('/', methods=['GET','POST'])
    def index():
        if current_user(): return redirect(url_for('dashboard'))
        if request.method == 'POST':
            mode = request.form.get('mode')
            if mode == 'register':
                name=request.form.get('full_name','').strip(); username=request.form.get('username','').strip().lower()
                email=request.form.get('email','').strip().lower(); phone=request.form.get('phone','').strip()
                password=request.form.get('password',''); confirm=request.form.get('confirm_password','')
                if not name or not username or not email or not password: flash('Complete all required fields.', 'error')
                elif not email.endswith('@nu.edu.eg') or email.count('@') != 1: flash('Use your Nile University email (@nu.edu.eg).','error')
                elif len(password)<8 or not any(c.isupper() for c in password) or not any(c.islower() for c in password) or not any(c.isdigit() for c in password): flash('Password must be 8+ characters and include uppercase, lowercase and a number.','error')
                elif password != confirm: flash('Passwords do not match.','error')
                elif query_one('SELECT id FROM users WHERE username=? OR email=?',(username,email)): flash('Username or email is already registered.','error')
                else:
                    new_user_id = execute(
                        'INSERT INTO users(username,full_name,email,phone,password_hash,role,is_active,created_at) VALUES(?,?,?,?,?,?,1,?)',
                        (username,name,email,phone,hash_password(password),'student',datetime.now().isoformat(timespec='seconds'))
                    )
                    # Sign the new user in immediately after successful registration.
                    session.clear()
                    session['user_id'] = new_user_id
                    token = secrets.token_urlsafe(32)
                    session['session_token'] = token
                    now = datetime.now().isoformat(timespec='seconds')
                    execute('INSERT INTO sessions(user_id,session_token,created_at,last_seen) VALUES(?,?,?,?)',(new_user_id,token,now,now))
                    flash('Your account has been created successfully. Welcome to FindIt NU!','success')
                    return redirect(url_for('dashboard'))
            elif mode == 'login':
                username=request.form.get('username','').strip().lower(); password=request.form.get('password','')
                user=query_one('SELECT * FROM users WHERE username=?',(username,))
                if user and user['is_active'] and verify_password(password,user['password_hash']):
                    session.clear(); session['user_id']=user['id']
                    token = secrets.token_urlsafe(32); session['session_token'] = token
                    now = datetime.now().isoformat(timespec='seconds')
                    execute('INSERT INTO sessions(user_id,session_token,created_at,last_seen) VALUES(?,?,?,?)',(user['id'],token,now,now))
                    return redirect(url_for('dashboard'))
                flash('Invalid credentials or inactive account.','error')
        return render_template('index.html')

    @app.post('/logout')
    def logout():
        token = session.get('session_token')
        if token: execute('DELETE FROM sessions WHERE session_token=?', (token,))
        session.clear()
        return redirect(url_for('index'))

    @app.get('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(UPLOAD_DIR, filename)

    @app.route('/dashboard')
    @login_required
    def dashboard():
        u=current_user(); term=request.args.get('q','').strip(); kind=request.args.get('type','All'); status=request.args.get('status','All')
        category=request.args.get('category','All'); location_filter=request.args.get('location','').strip(); start=request.args.get('start',''); end=request.args.get('end',''); sort=request.args.get('sort','newest')
        sql='SELECT i.*,u.full_name AS reporter_name FROM items i JOIN users u ON u.id=i.user_id WHERE 1=1'; args=[]
        if term: sql+=' AND (i.title LIKE ? OR i.description LIKE ? OR i.location LIKE ?)'; args += [f'%{term}%']*3
        if kind in ('Lost','Found'): sql+=' AND i.item_type=?'; args.append(kind)
        if status in ('Open','Claimed','Resolved'): sql+=' AND i.status=?'; args.append(status)
        if category!='All': sql+=' AND i.category=?'; args.append(category)
        if location_filter: sql+=' AND i.location LIKE ?'; args.append(f'%{location_filter}%')
        if start: sql+=' AND i.item_date>=?'; args.append(start)
        if end: sql+=' AND i.item_date<=?'; args.append(end)
        sql += ' ORDER BY '+('i.title COLLATE NOCASE ASC' if sort=='name' else 'i.item_date ASC' if sort=='oldest' else 'i.item_date DESC, i.id DESC')
        items=query_all(sql,args)
        if term or kind!='All' or status!='All' or category!='All' or location_filter or start or end:
            execute('INSERT INTO search_queries(user_id,query_text,filters,created_at) VALUES(?,?,?,?)',
                    (u['id'],term,f'type={kind};status={status};category={category};location={location_filter};start={start};end={end};sort={sort}',datetime.now().isoformat(timespec='seconds')))
        return render_template('dashboard.html',items=items,filters=request.args,categories=['Electronics','Books & Notes','ID / Cards','Keys','Clothing','Bags','Accessories','Other'])

    @app.route('/profile', methods=['GET','POST'])
    @login_required
    def profile():
        u=current_user()
        if request.method=='POST':
            name=request.form.get('full_name','').strip(); phone=request.form.get('phone','').strip()
            if not name: flash('Full name is required.','error')
            else:
                execute('UPDATE users SET full_name=?,phone=? WHERE id=?',(name,phone,u['id']))
                flash('Profile updated.','success')
                return redirect(url_for('profile'))
        reports=query_all('SELECT id,item_type,title,status,created_at FROM items WHERE user_id=? ORDER BY id DESC',(u['id'],))
        claims=query_all('SELECT c.id,c.status,c.admin_note,c.created_at,i.title FROM claims c JOIN items i ON i.id=c.item_id WHERE c.claimant_id=? ORDER BY c.id DESC',(u['id'],))
        return render_template('profile.html',u=u,reports=reports,claims=claims)

    @app.post('/profile/deactivate')
    @login_required
    def deactivate_account():
        u=current_user()
        execute('UPDATE users SET is_active=0 WHERE id=?',(u['id'],))
        token=session.get('session_token')
        if token: execute('DELETE FROM sessions WHERE session_token=?',(token,))
        session.clear()
        flash('Your account has been deactivated. Contact an administrator if you need it restored.','success')
        return redirect(url_for('index'))

    @app.post('/reports/<int:item_id>/confirm-recovery')
    @login_required
    def confirm_recovery(item_id):
        item=query_one('SELECT * FROM items WHERE id=?',(item_id,))
        u=current_user()
        if not item or (item['user_id']!=u['id'] and u['role']!='admin'): return ('Forbidden',403)
        if item['status'] not in ('Claimed','Open'):
            flash('This report cannot be marked as recovered.','error')
        else:
            execute("UPDATE items SET status='Resolved' WHERE id=?",(item_id,))
            if u['role']=='admin': log_action(u['id'],'Confirmed item recovery','item',item_id)
            flash('Item marked as recovered and report resolved.','success')
        return redirect(url_for('dashboard'))

    @app.route('/report', methods=['GET','POST'])
    @login_required
    def report():
        if request.method=='POST':
            typ=request.form.get('item_type'); title=request.form.get('title','').strip(); desc=request.form.get('description','').strip()
            category=request.form.get('category'); location=request.form.get('location','').strip(); item_date=request.form.get('item_date','')
            if typ not in ('Lost','Found') or category not in ['Electronics','Books & Notes','ID / Cards','Keys','Clothing','Bags','Accessories','Other'] or not title or not desc or not location:
                flash('Please complete all report fields with valid values.','error')
            else:
                try:
                    parsed_date = date.fromisoformat(item_date)
                    if parsed_date > date.today(): raise ValueError('future date')
                except (ValueError, TypeError):
                    flash('Enter a valid date that is not in the future.','error'); return render_template('report.html')
                image_path=''; photo=request.files.get('photo')
                if photo and photo.filename:
                    filename=secure_filename(photo.filename); ext=filename.rsplit('.',1)[-1].lower() if '.' in filename else ''
                    data=photo.read()
                    valid_image = False
                    try:
                        with Image.open(BytesIO(data)) as img:
                            valid_image = img.format in {'PNG','JPEG','WEBP'}
                            img.verify()
                    except (UnidentifiedImageError, OSError, ValueError):
                        valid_image = False
                    if ext not in ALLOWED_EXTENSIONS or len(data)>MAX_IMAGE_BYTES or not data or not valid_image:
                        flash('Upload a valid PNG, JPG, JPEG or WEBP image no larger than 5 MB.','error'); return render_template('report.html')
                    safe_name=f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{filename}"; (UPLOAD_DIR/safe_name).write_bytes(data); image_path=f'uploads/{safe_name}'
                new_item_id = execute("INSERT INTO items(user_id,item_type,title,description,category,location,item_date,image_path,status,created_at) VALUES(?,?,?,?,?,?,?,?,'Open',?)",
                        (current_user()['id'],typ,title,desc,category,location,item_date,image_path,datetime.now().isoformat(timespec='seconds')))
                if image_path:
                    execute('INSERT INTO item_images(item_id,image_path,created_at) VALUES(?,?,?)',(new_item_id,image_path,datetime.now().isoformat(timespec='seconds')))
                flash('Report published successfully.','success'); return redirect(url_for('dashboard'))
        return render_template('report.html')

    @app.route('/reports/<int:item_id>/edit', methods=['POST'])
    @login_required
    def edit_report(item_id):
        item=query_one('SELECT * FROM items WHERE id=?',(item_id,)); u=current_user()
        if not item or (item['user_id']!=u['id'] and u['role']!='admin'): return ('Forbidden',403)
        title=request.form.get('title','').strip(); desc=request.form.get('description','').strip(); loc=request.form.get('location','').strip()
        if title and desc and loc: execute('UPDATE items SET title=?,description=?,location=? WHERE id=?',(title,desc,loc,item_id)); flash('Report updated.','success')
        return redirect(url_for('dashboard'))


    @app.post('/reports/<int:item_id>/status')
    @login_required
    def update_report_status(item_id):
        item=query_one('SELECT * FROM items WHERE id=?',(item_id,)); u=current_user()
        if not item or (item['user_id']!=u['id'] and u['role']!='admin'): return ('Forbidden',403)
        status=request.form.get('status')
        if status in ('Open','Claimed','Resolved'):
            execute('UPDATE items SET status=? WHERE id=?',(status,item_id))
            if u['role']=='admin': log_action(u['id'],f'Changed item status to {status}','item',item_id)
            flash('Report status updated.','success')
        return redirect(url_for('dashboard'))

    @app.post('/reports/<int:item_id>/delete')
    @login_required
    def delete_report(item_id):
        item=query_one('SELECT * FROM items WHERE id=?',(item_id,)); u=current_user()
        if not item or (item['user_id']!=u['id'] and u['role']!='admin'): return ('Forbidden',403)
        execute('DELETE FROM claims WHERE item_id=?',(item_id,)); execute('DELETE FROM matches WHERE lost_item_id=? OR found_item_id=?',(item_id,item_id)); execute('DELETE FROM items WHERE id=?',(item_id,))
        flash('Report deleted.','success'); return redirect(url_for('dashboard'))

    @app.route('/claims', methods=['GET','POST'])
    @login_required
    def claims():
        u=current_user()
        if request.method=='POST':
            item_id=request.form.get('item_id',type=int); message=request.form.get('message','').strip(); proof=request.form.get('proof','').strip()
            item=query_one("SELECT id FROM items WHERE id=? AND status='Open' AND user_id<>?",(item_id,u['id'])) if item_id else None
            if not item or not message: flash('Select an open report and explain your claim.','error')
            elif query_one("SELECT id FROM claims WHERE item_id=? AND status='Pending'",(item_id,)): flash('You already have a pending claim for this report.','error')
            else:
                execute("INSERT INTO claims(item_id,claimant_id,message,proof_details,status,created_at) VALUES(?,?,?,?,'Pending',?)",(item_id,u['id'],message,proof,datetime.now().isoformat(timespec='seconds')))
                flash('Claim submitted for review.','success')
            return redirect(url_for('claims'))
        available=query_all("SELECT id,title,item_type,location FROM items WHERE status='Open' AND user_id<>? ORDER BY id DESC",(u['id'],))
        mine=query_all('SELECT c.*,i.title FROM claims c JOIN items i ON i.id=c.item_id WHERE c.claimant_id=? ORDER BY c.id DESC',(u['id'],))
        return render_template('claims.html',available=available,mine=mine)

    @app.route('/admin', methods=['GET','POST'])
    @admin_required
    def admin():
        u=current_user()
        if request.method=='POST':
            claim_id=request.form.get('claim_id',type=int); decision=request.form.get('decision'); note=request.form.get('admin_note','').strip()
            c=query_one('SELECT * FROM claims WHERE id=?',(claim_id,)) if claim_id else None
            if c and c['status']=='Pending' and decision in ('Approved','Rejected'):
                execute('UPDATE claims SET status=?,admin_note=? WHERE id=?',(decision,note,claim_id))
                if decision=='Approved':
                    execute("UPDATE items SET status='Claimed' WHERE id=?",(c['item_id'],))
                    execute("UPDATE claims SET status='Rejected', admin_note='Another claim was approved.' WHERE item_id=? AND id<>? AND status='Pending'",(c['item_id'],claim_id))
                log_action(u['id'],f'{decision} claim','claim',claim_id); flash(f'Claim {decision.lower()}.','success')
            return redirect(url_for('admin'))
        stats={'users':query_one('SELECT COUNT(*) n FROM users')['n'],'reports':query_one('SELECT COUNT(*) n FROM items')['n'],
               'pending':query_one("SELECT COUNT(*) n FROM claims WHERE status='Pending'")['n'],'resolved':query_one("SELECT COUNT(*) n FROM items WHERE status='Resolved'")['n'],
               'recovered':query_one("SELECT COUNT(*) n FROM items WHERE status='Resolved'")['n'],
               'matches':query_one("SELECT COUNT(*) n FROM matches")['n']}
        pending=query_all("SELECT c.*,i.title item_title,u.full_name claimant FROM claims c JOIN items i ON i.id=c.item_id JOIN users u ON u.id=c.claimant_id ORDER BY c.id DESC")
        logs_query=request.args.get('action','').strip(); logs=query_all("SELECT a.*,u.username FROM admin_actions a JOIN users u ON u.id=a.admin_id WHERE (?='' OR a.action LIKE ?) ORDER BY a.id DESC LIMIT 100",(logs_query,f'%{logs_query}%'))
        users=query_all('SELECT id,username,full_name,is_active,role FROM users ORDER BY id')
        return render_template('admin.html',stats=stats,claims=pending,logs=logs,users=users)

    @app.post('/admin/users/<int:user_id>/toggle')
    @admin_required
    def toggle_user(user_id):
        target=query_one('SELECT * FROM users WHERE id=?',(user_id,))
        if target and target['role']!='admin':
            active=0 if target['is_active'] else 1; execute('UPDATE users SET is_active=? WHERE id=?',(active,user_id)); log_action(current_user()['id'],'Activated user' if active else 'Suspended user','user',user_id)
        return redirect(url_for('admin'))

    @app.get('/matches/<int:item_id>')
    @login_required
    def matches(item_id):
        item=query_one('SELECT * FROM items WHERE id=?',(item_id,))
        if not item: return jsonify([]),404
        opposite='Found' if item['item_type']=='Lost' else 'Lost'
        candidates=query_all("SELECT * FROM items WHERE item_type=? AND status='Open' AND id<>?",(opposite,item_id)); out=[]
        for candidate in candidates:
            score=calculate_match_score(item,candidate)
            if score>=25: out.append({'id':candidate['id'],'title':candidate['title'],'type':candidate['item_type'],'score':score,
                'reasons':[x for x,ok in [('same category',item['category']==candidate['category']),('similar description',similarity(item['description'],candidate['description'])>=0.4),('similar location',similarity(item['location'],candidate['location'])>=0.4),('close dates',abs((date.fromisoformat(item['item_date'])-date.fromisoformat(candidate['item_date'])).days)<=7)] if ok]})
        return jsonify(sorted(out,key=lambda x:x['score'],reverse=True))

    @app.errorhandler(413)
    def too_large(_): flash('Image is too large. Maximum size is 5 MB.','error'); return redirect(url_for('report'))
    return app

app=create_app()
if __name__=='__main__': app.run(debug=True)