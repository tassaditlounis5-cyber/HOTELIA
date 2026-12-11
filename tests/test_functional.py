"""Tests HTTP isolés, sans dépendances externes."""
import unittest, tempfile, threading, sys, re, urllib.request, urllib.parse, urllib.error, http.cookiejar
from pathlib import Path
from datetime import date,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
class Browser:
    def __init__(self,base):
        self.base=base; self.opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def get(self,path,data=None):
        try:
            with self.opener.open(self.base+path, None if data is None else urllib.parse.urlencode(data).encode(),timeout=5) as r: return r.status,r.read().decode()
        except urllib.error.HTTPError as r: return r.code,r.read().decode()
    def post(self,path,source,**data):
        _,html=self.get(source); data['csrf']=re.search(r'name="csrf" value="([^"]+)"',html)[1]; return self.get(path,data)
class FunctionalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.original=app.DB; app.DB=Path(cls.tmp.name)/'test.db'; app.init()
        class Quiet(app.Handler):
            def log_message(self,*args): pass
        cls.server=app.ThreadingHTTPServer(('127.0.0.1',0),Quiet); cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start(); cls.base='http://127.0.0.1:'+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(); app.DB=cls.original; cls.tmp.cleanup()
    def setUp(self):
        with app.db() as c:
            c.execute('DELETE FROM bookings'); c.execute('DELETE FROM sessions'); c.execute("DELETE FROM users WHERE role='client'"); c.execute('DELETE FROM rooms WHERE id>6'); c.execute('DELETE FROM hotels WHERE id>3'); c.execute('UPDATE rooms SET active=1'); c.execute('UPDATE hotels SET active=1')
        self.b=Browser(self.base); self.a=(date.today()+timedelta(days=4)).isoformat(); self.z=(date.today()+timedelta(days=6)).isoformat()
    def register(self,b=None,email='demo@example.test'):
        return (b or self.b).post('/register','/register',name='Client Test',email=email,password='TestPassword123!')
    def admin(self):
        b=Browser(self.base); b.post('/login','/login',email='admin@hotelia.test',password='HoteliaDemo2026!'); return b
    def reserve(self,b=None,room=1,guests=2,arrival=None,departure=None):
        return (b or self.b).post('/reserve',f'/room?id={room}',room_id=room,arrival=arrival or self.a,departure=departure or self.z,guests=guests)
    def test_01_home(self): self.assertIn('Maison Azur',self.b.get('/')[1])
    def test_02_search(self):
        _,html=self.b.get('/?'+urllib.parse.urlencode(dict(city='Oran',arrival=self.a,departure=self.z,guests=2))); self.assertIn('Dar Horizon',html); self.assertNotIn('Maison Azur',html)
    def test_03_registration(self):
        self.assertIn('Mes réservations',self.register()[1]);
        with app.db() as c: self.assertNotEqual(c.execute("SELECT password FROM users WHERE email='demo@example.test'").fetchone()[0],'TestPassword123!')
    def test_04_duplicate_email(self): self.register(); self.assertIn('déjà utilisée',self.register(Browser(self.base))[1])
    def test_05_bad_login(self): self.assertIn('Identifiants incorrects',self.b.post('/login','/login',email='demo@example.test',password='WrongPassword!')[1])
    def test_06_admin_forbidden(self): self.register(); self.assertEqual(self.b.get('/admin')[0],403)
    def test_07_booking_total(self):
        self.register(); self.assertIn('25 000 DA',self.reserve()[1]);
        with app.db() as c: self.assertEqual(c.execute('SELECT total FROM bookings').fetchone()[0],25000)
    def test_08_invalid_dates(self): self.register(); self.assertIn('Vérifiez les dates',self.reserve(departure=self.a)[1])
    def test_09_capacity(self): self.register(); self.assertIn('Vérifiez les dates',self.reserve(guests=5)[1])
    def test_10_stock(self): self.register(); [self.reserve() for _ in range(3)]; self.assertIn('complète',self.reserve()[1])
    def test_11_cancel(self):
        self.register(); self.reserve();
        with app.db() as c: rid=c.execute('SELECT id FROM bookings').fetchone()[0]
        self.assertIn('Réservation annulée',self.b.post('/cancel','/bookings',id=rid)[1]); self.assertIn('confirmée',self.reserve()[1])
    def test_12_csrf(self): self.register(); self.assertEqual(self.b.get('/reserve',{'csrf':'bad'})[0],403)
    def test_13_admin_create(self):
        b=self.admin(); self.assertIn('Tableau de bord',b.get('/admin')[1]); self.assertIn('Hôtel Test',b.post('/admin/hotel','/admin',name='Hôtel Test',city='Alger',description='Démo')[1])
    def test_14_admin_room(self):
        b=self.admin(); self.assertIn('Suite Test',b.post('/admin/room','/admin',hotel_id=1,name='Suite Test',price=8000,capacity=2,quantity=1,amenities='Wifi')[1])
    def test_15_ownership(self):
        self.register(); self.reserve(); other=Browser(self.base); self.register(other,'other@example.test');
        with app.db() as c: rid=c.execute('SELECT id FROM bookings').fetchone()[0]
        self.assertIn('Annulation impossible',other.post('/cancel','/room?id=1',id=rid)[1]);
        with app.db() as c: self.assertEqual(c.execute('SELECT status FROM bookings').fetchone()[0],'confirmed')
    def test_16_logout(self): self.register(); self.b.post('/logout','/logout'); self.assertIn('Connectez-vous',self.b.get('/bookings')[1])
if __name__=='__main__': unittest.main(verbosity=2)
