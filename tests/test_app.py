import tempfile, unittest
from pathlib import Path
import database
from app import create_app

class FindItWebTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=database.DB_PATH; database.DB_PATH=Path(self.tmp.name)/'test.db'
        self.app=create_app({'TESTING':True,'SECRET_KEY':'test-secret'}); self.client=self.app.test_client()
    def tearDown(self): database.DB_PATH=self.old; self.tmp.cleanup()
    def register(self,username='student',email='student@nu.edu.eg'):
        return self.client.post('/',data={'mode':'register','full_name':'Test Student','username':username,'email':email,'phone':'0100','password':'StrongPass1','confirm_password':'StrongPass1'},follow_redirects=True)
    def login(self,username='student'):
        return self.client.post('/',data={'mode':'login','username':username,'password':'StrongPass1'},follow_redirects=True)
    def test_register_rejects_non_nu_email(self):
        r=self.client.post('/',data={'mode':'register','full_name':'Test','username':'bad','email':'x@gmail.com','password':'StrongPass1','confirm_password':'StrongPass1'},follow_redirects=True)
        self.assertIn(b'@nu.edu.eg',r.data)
    def test_register_logs_user_in_automatically(self):
        r = self.register()
        self.assertIn(b'Find what', r.data)
        # Registration should establish an authenticated session without a second login.
        profile = self.client.get('/profile')
        self.assertEqual(profile.status_code, 200)
        self.assertIn(b'Account overview', profile.data)
    def test_weak_password_rejected(self):
        r=self.client.post('/',data={'mode':'register','full_name':'Test','username':'weak','email':'weak@nu.edu.eg','password':'password','confirm_password':'password'},follow_redirects=True)
        self.assertIn(b'Password must be',r.data)
    def test_report_and_filter(self):
        self.register(); self.login()
        self.client.post('/report',data={'item_type':'Lost','title':'Blue wallet','description':'Blue leather wallet','category':'Accessories','location':'Library','item_date':'2026-12-01'},follow_redirects=True)
        r=self.client.get('/dashboard?q=wallet'); self.assertIn(b'Blue wallet',r.data)
    def test_claim_duplicate_pending_blocked(self):
        self.register(); self.login()
        uid=database.query_one("SELECT id FROM users WHERE username='student'")['id']
        other=database.execute("INSERT INTO users(username,full_name,email,password_hash,role,is_active,created_at) VALUES('other','Other','other@nu.edu.eg','x','student',1,'now')")
        item=database.execute("INSERT INTO items(user_id,item_type,title,description,category,location,item_date,status,created_at) VALUES(?,?,?,?,?,?,?,'Open','now')",(other,'Found','Keys','Keys','Keys','Library','2026-12-01'))
        data={'item_id':item,'message':'These are mine'}
        self.client.post('/claims',data=data); r=self.client.post('/claims',data=data,follow_redirects=True)
        self.assertIn(b'already have a pending claim',r.data)
    def test_admin_route_requires_admin(self):
        self.register(); self.login(); r=self.client.get('/admin'); self.assertEqual(r.status_code,302)
    def test_profile_edit(self):
        self.register(); self.login()
        self.client.post('/profile',data={'full_name':'Updated Name','phone':'012345'},follow_redirects=True)
        self.assertEqual(database.query_one("SELECT full_name FROM users WHERE username='student'")['full_name'],'Updated Name')
    def test_report_status_update(self):
        self.register(); self.login()
        self.client.post('/report',data={'item_type':'Lost','title':'Umbrella','description':'Red umbrella','category':'Other','location':'Gate','item_date':'2026-12-01'})
        item=database.query_one("SELECT id FROM items WHERE title='Umbrella'")
        self.client.post(f"/reports/{item['id']}/status",data={'status':'Resolved'})
        self.assertEqual(database.query_one('SELECT status FROM items WHERE id=?',(item['id'],))['status'],'Resolved')
    def test_admin_approval_saves_note_and_audit(self):
        self.register(); self.login()
        uid=database.query_one("SELECT id FROM users WHERE username='student'")['id']
        other=database.execute("INSERT INTO users(username,full_name,email,password_hash,role,is_active,created_at) VALUES('owner','Owner','owner@nu.edu.eg','x','student',1,'now')")
        item=database.execute("INSERT INTO items(user_id,item_type,title,description,category,location,item_date,status,created_at) VALUES(?,?,?,?,?,?,?,'Open','now')",(other,'Found','Phone','Black phone','Electronics','Lab','2026-12-01'))
        claim=database.execute("INSERT INTO claims(item_id,claimant_id,message,status,created_at) VALUES(?,?,?,'Pending','now')",(item,uid,'It is mine'))
        admin=database.query_one("SELECT id FROM users WHERE username='admin'")['id']
        with self.client.session_transaction() as sess: sess['user_id']=admin
        self.client.post('/admin',data={'claim_id':claim,'decision':'Approved','admin_note':'Proof checked'})
        self.assertEqual(database.query_one('SELECT status,admin_note FROM claims WHERE id=?',(claim,))['status'],'Approved')
        self.assertEqual(database.query_one('SELECT status FROM items WHERE id=?',(item,))['status'],'Claimed')
        self.assertGreater(database.query_one("SELECT COUNT(*) n FROM admin_actions WHERE target_id=?",(claim,))['n'],0)

if __name__=='__main__': unittest.main()