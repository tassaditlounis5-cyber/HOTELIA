from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse, urlencode
from pathlib import Path
from datetime import date, timedelta
from html import escape
import sqlite3, secrets, hashlib, hmac, re, os
from http.cookies import SimpleCookie

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('HOTELIA_DB', str(ROOT / 'hotelia.db')))
PORT = int(os.environ.get('PORT', '8000'))
class ClosingConnection(sqlite3.Connection):
    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.close()

def db():
    c = sqlite3.connect(DB, timeout=15, factory=ClosingConnection)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c

def password_hash(p, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ':' + hashlib.pbkdf2_hmac('sha256', p.encode(), salt.encode(), 600000).hex()
def check_password(p, encoded):
    return hmac.compare_digest(password_hash(p, encoded.split(':')[0]), encoded)
def init():
    with db() as c:
        c.executescript((ROOT/'database.sql').read_text(encoding='utf-8'))
        if not c.execute('SELECT 1 FROM users WHERE email=?', ('admin@hotelia.test',)).fetchone():
            c.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)', ('Administration','admin@hotelia.test', password_hash('HoteliaDemo2026!'),'admin'))

def e(v): return escape(str(v), quote=True)
def money(v): return f'{v:,.0f}'.replace(',', ' ') + ' DA'
def field(label, name, typ='text', value='', extra=''):
    return f'<label>{e(label)}<input type="{typ}" name="{name}" value="{e(value)}" {extra}></label>'
def button(text, href, cls='btn'): return f'<a class="{cls}" href="{e(href)}">{e(text)}</a>'
def form_csrf(token): return f'<input type="hidden" name="csrf" value="{e(token)}">'
def valid_dates(a,b):
    try:
        x,y=date.fromisoformat(a),date.fromisoformat(b)
        if x<date.today() or y<=x or (y-x).days>60: return None
        return (y-x).days
    except ValueError: return None

def available(c, room, a,b):
    rows=c.execute("SELECT arrival,departure FROM bookings WHERE room_id=? AND status='confirmed' AND arrival < ? AND departure > ?", (room['id'],b,a)).fetchall()
    start,end=date.fromisoformat(a),date.fromisoformat(b)
    peak=max((sum(r['arrival'] <= (start+timedelta(days=i)).isoformat() < r['departure'] for r in rows) for i in range((end-start).days)),default=0)
    return room['quantity'] - peak

def layout(title, body, user, msg=''):
    nav = '<a href="/">Explorer</a>'
    if user:
        nav += '<a href="/bookings">Mes réservations</a>'
        if user['role']=='admin': nav += '<a href="/admin">Administration</a>'
        nav += '<a href="/logout">Déconnexion</a>'
    else: nav += '<a href="/login">Connexion</a><a class="nav-cta" href="/register">Créer un compte</a>'
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} · Hotelia</title><link rel="stylesheet" href="/static/style.css"></head><body><header><a class="brand" href="/"><span class="logo">H</span>hotel<span>ia.</span></a><nav>{nav}</nav></header><main>{f'<div class="notice" role="status">{e(msg)}</div>' if msg else ''}{body}</main><footer><a class="brand" href="/">hotelia.</a><p>Réservez autrement. · Application de démonstration</p><span>© Hotelia 2026</span></footer></body></html>'''

class Handler(BaseHTTPRequestHandler):
    def send_html(self,title,body,status=200):
        data=layout(title,body,self.user,self.q.get('message','')).encode()
        self.send_response(status); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(data))); self.cookie_header(); self.end_headers(); self.wfile.write(data)
    def cookie_header(self):
        if self.new_cookie: self.send_header('Set-Cookie',f'hotelia={self.token}; HttpOnly; SameSite=Lax; Path=/; Max-Age=86400')
    def redirect(self,path,msg=''):
        if msg: path += ('&' if '?' in path else '?')+urlencode({'message':msg})
        self.send_response(303); self.send_header('Location',path); self.cookie_header(); self.end_headers()
    def setup_request(self):
        u=urlparse(self.path); self.path_only=u.path; self.q={k:v[0] for k,v in parse_qs(u.query).items()}
        ck=SimpleCookie(); self.new_cookie=False
        try: ck.load(self.headers.get('Cookie',''))
        except Exception: pass
        self.token=ck['hotelia'].value if 'hotelia' in ck else ''
        with db() as c:
            s=c.execute("SELECT * FROM sessions WHERE token=? AND expires > datetime('now')", (self.token,)).fetchone()
            if not s:
                self.token=secrets.token_urlsafe(32); self.new_cookie=True
                c.execute("INSERT INTO sessions(token,csrf,expires) VALUES(?,?,datetime('now','+1 day'))",(self.token,secrets.token_urlsafe(24)))
                s=c.execute('SELECT * FROM sessions WHERE token=?',(self.token,)).fetchone()
            self.csrf=s['csrf']; self.user=c.execute('SELECT * FROM users WHERE id=?',(s['user_id'],)).fetchone() if s['user_id'] else None
    def login_session(self,uid):
        old=self.token; self.token=secrets.token_urlsafe(32); self.new_cookie=True
        with db() as c:
            c.execute('DELETE FROM sessions WHERE token=?',(old,)); c.execute("INSERT INTO sessions(token,csrf,user_id,expires) VALUES(?,?,?,datetime('now','+1 day'))",(self.token,secrets.token_urlsafe(24),uid))
    def require(self,admin=False):
        if not self.user: self.redirect('/login','Connectez-vous pour continuer.'); return False
        if admin and self.user['role']!='admin': self.send_html('Accès refusé','<section class="panel"><h1>Accès refusé</h1></section>',403); return False
        return True
    def do_GET(self):
        p=urlparse(self.path).path
        if p in ('/static/style.css','/static/coast.svg','/static/city.svg','/static/desert.svg','/static/hero.svg'):
            data=(ROOT/p.lstrip('/')).read_bytes(); self.send_response(200); self.send_header('Content-Type','text/css' if p.endswith('.css') else 'image/svg+xml'); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data); return
        self.setup_request()
        if p=='/': return self.home()
        if p in ('/login','/register'): return self.auth(p=='/register')
        if p=='/logout':
            self.send_html('Déconnexion',f'<section class="panel narrow"><h1>Se déconnecter ?</h1><form method="post" action="/logout">{form_csrf(self.csrf)}<button>Déconnexion</button></form></section>'); return
        if p=='/room': return self.room()
        if p=='/bookings' and self.require(): return self.bookings()
        if p=='/admin' and self.require(True): return self.admin()
        if p in ('/bookings','/admin'): return
        self.send_html('Page introuvable','<section class="panel"><h1>Page introuvable</h1></section>',404)
    def home(self):
        city=self.q.get('city',''); a=self.q.get('arrival',date.today().isoformat()); b=self.q.get('departure',(date.today()+timedelta(days=1)).isoformat()); guests=self.q.get('guests','1')
        try: n=max(1,min(8,int(guests)))
        except ValueError: n=1
        with db() as c:
            rooms=c.execute('SELECT r.*, h.name hotel,h.city,h.description,h.theme FROM rooms r JOIN hotels h ON h.id=r.hotel_id WHERE h.active=1 AND r.active=1 AND h.city LIKE ? AND r.capacity>=? ORDER BY r.price',('%'+city+'%',n)).fetchall()
            if self.q and 'arrival' in self.q: rooms=[r for r in rooms if valid_dates(a,b) and available(c,r,a,b)>0]
        cards=''
        for r in rooms:
            link='/room?'+urlencode({'id':r['id'],'arrival':a,'departure':b,'guests':n})
            cards+=f'''<article class="room-card"><div class="photo {e(r['theme'])}"><span class="photo-tag">{e(r['city'])}</span><span class="photo-caption">ILLUSTRATION · HOTELIA</span></div><div class="room-content"><div class="eyebrow">{e(r['hotel'])}</div><h3>{e(r['name'])}</h3><p>{e(r['amenities'])}</p><div class="room-bottom"><div><strong>{money(r['price'])}</strong><small> / nuit</small></div>{button('Voir la chambre',link,'btn small')}</div></div></article>'''
        body=f'''<section class="hero"><div class="hero-inner"><span class="kicker">L’ART DE S’ÉVADER · ALGÉRIE</span><h1>Le monde commence<br>à votre porte<span>.</span></h1><p>Trois destinations, des adresses singulières. Trouvez votre prochaine escapade, à votre rythme.</p></div><div class="hero-mark" aria-hidden="true"></div></section><form class="search" action="/" method="get">{field('Destination','city',value=city,extra='placeholder="Alger, Oran…"')}{field('Arrivée','arrival','date',a,'required')}{field('Départ','departure','date',b,'required')}{field('Voyageurs','guests','number',n,'min="1" max="8" required')}<button>Rechercher</button></form><section class="listing"><div class="section-head"><div><span class="eyebrow">01 / LA COLLECTION</span><h2>Des adresses à découvrir</h2></div><span class="muted">{len(rooms)} offre(s)</span></div><div class="cards">{cards or '<p>Aucune chambre disponible pour ces critères.</p>'}</div></section><section class="benefits"><div><b>01 / Réservez simplement</b><p>Choisissez vos dates et votre chambre.</p></div><div><b>02 / Gardez le contrôle</b><p>Retrouvez vos réservations dans votre espace.</p></div><div><b>03 / Voyagez sereinement</b><p>Des tarifs affichés sans surprise.</p></div></section>'''
        self.send_html('Accueil',body)
    def auth(self,register):
        name=field('Nom complet','name',extra='required maxlength="100"') if register else ''
        action='/register' if register else '/login'; title='Créer un compte' if register else 'Bienvenue !'
        self.send_html(title,f'''<section class="panel narrow"><span class="eyebrow">ESPACE VOYAGEUR</span><h1>{title}</h1><p>Votre prochaine escapade commence ici.</p><form method="post" action="{action}">{form_csrf(self.csrf)}{name}{field('Adresse e-mail','email','email',extra='required maxlength="150"')}{field('Mot de passe','password','password',extra='required minlength="8" maxlength="128"')}<button>{'Créer mon compte' if register else 'Se connecter'}</button></form><p>{button('Déjà un compte ? Connexion' if register else 'Pas encore de compte ? Inscription','/login' if register else '/register','text-link')}</p></section>''')
    def get_room(self,c,rid):
        return c.execute('SELECT r.*, h.name hotel,h.city,h.description,h.theme FROM rooms r JOIN hotels h ON h.id=r.hotel_id WHERE r.id=? AND r.active=1 AND h.active=1',(rid,)).fetchone()
    def room(self):
        a=self.q.get('arrival',date.today().isoformat()); b=self.q.get('departure',(date.today()+timedelta(days=1)).isoformat()); g=self.q.get('guests','1')
        with db() as c: r=self.get_room(c,self.q.get('id',''))
        if not r: return self.send_html('Introuvable','<section class="panel">Chambre introuvable.</section>',404)
        nights=valid_dates(a,b); total=money(nights*r['price']) if nights else 'À calculer'
        self.send_html(r['name'],f'''<section class="detail"><div><div class="photo detail-photo {e(r['theme'])}"><span class="photo-tag">{e(r['city'])}</span></div><p class="eyebrow">{e(r['hotel'])}</p><h1>{e(r['name'])}</h1><p>{e(r['description'])}</p><p>Équipements : {e(r['amenities'])}</p><p>Capacité : {r['capacity']} personne(s)</p></div><div class="panel"><h2>{money(r['price'])}<small> / nuit</small></h2><p>Estimation pour les dates affichées : <b>{total}</b></p><form method="post" action="/reserve">{form_csrf(self.csrf)}<input type="hidden" name="room_id" value="{r['id']}">{field('Arrivée','arrival','date',a,'required')}{field('Départ','departure','date',b,'required')}{field('Voyageurs','guests','number',g,f'min="1" max="{r["capacity"]}" required')}<button>Réserver maintenant</button></form><p class="muted">Confirmation immédiate si disponible. Aucun paiement en ligne.</p></div></section>''')
    def bookings(self):
        with db() as c: rows=c.execute('SELECT b.*,r.name room,h.name hotel FROM bookings b JOIN rooms r ON r.id=b.room_id JOIN hotels h ON h.id=r.hotel_id WHERE b.user_id=? ORDER BY b.id DESC',(self.user['id'],)).fetchall()
        items=''.join(f'''<article class="booking"><div><span class="eyebrow">RÉSERVATION #{r['id']}</span><h3>{e(r['hotel'])} · {e(r['room'])}</h3><p>{e(r['arrival'])} → {e(r['departure'])} · {r['guests']} voyageur(s)</p></div><div><span class="status {e(r['status'])}">{'Confirmée' if r['status']=='confirmed' else 'Annulée'}</span><h3>{money(r['total'])}</h3>{f'<form method="post" action="/cancel">{form_csrf(self.csrf)}<input type="hidden" name="id" value="{r["id"]}"><button class="secondary">Annuler</button></form>' if r['status']=='confirmed' and r['arrival']>=date.today().isoformat() else ''}</div></article>''' for r in rows)
        self.send_html('Mes réservations',f'<section class="listing"><span class="eyebrow">MON ESPACE</span><h1>Bonjour, {e(self.user["name"])}</h1><h2>Mes réservations</h2>{items or "<p>Aucune réservation pour le moment.</p>"}{button("Explorer les chambres","/")}</section>')
    def admin(self):
        with db() as c:
            stats=[c.execute(x).fetchone()[0] for x in ("SELECT count(*) FROM hotels","SELECT count(*) FROM users WHERE role='client'","SELECT count(*) FROM bookings WHERE status='confirmed'","SELECT coalesce(sum(total),0) FROM bookings WHERE status='confirmed'")]
            hotels=c.execute('SELECT * FROM hotels ORDER BY id').fetchall(); rooms=c.execute('SELECT r.*,h.name hotel FROM rooms r JOIN hotels h ON h.id=r.hotel_id').fetchall(); bookings=c.execute('SELECT b.*,u.name client,h.name hotel,r.name room FROM bookings b JOIN users u ON u.id=b.user_id JOIN rooms r ON r.id=b.room_id JOIN hotels h ON h.id=r.hotel_id ORDER BY b.id DESC').fetchall()
        metrics=''.join(f'<div class="metric"><span>{label}</span><strong>{value}</strong></div>' for label,value in zip(['Hôtels','Clients','Réservations confirmées','Montant confirmé'],[*stats[:3],money(stats[3])]))
        opts=''.join(f'<option value="{h["id"]}">{e(h["name"])}</option>' for h in hotels)
        hrows=''.join(f'<tr><td>{e(h["name"])}</td><td>{e(h["city"])}</td><td>{"Actif" if h["active"] else "Inactif"}</td><td><form method="post" action="/admin/toggle">{form_csrf(self.csrf)}<input type="hidden" name="type" value="hotel"><input type="hidden" name="id" value="{h["id"]}"><button class="secondary">Basculer</button></form></td></tr>' for h in hotels)
        rrows=''.join(f'<tr><td>{e(r["hotel"])} / {e(r["name"])}</td><td>{money(r["price"])}</td><td>{r["quantity"]}</td><td>{"Active" if r["active"] else "Inactive"}</td><td><form method="post" action="/admin/toggle">{form_csrf(self.csrf)}<input type="hidden" name="type" value="room"><input type="hidden" name="id" value="{r["id"]}"><button class="secondary">Basculer</button></form></td></tr>' for r in rooms)
        brows=''.join(f'<tr><td>#{r["id"]} · {e(r["client"])}</td><td>{e(r["hotel"])} / {e(r["room"])}</td><td>{e(r["arrival"])} → {e(r["departure"])}</td><td>{money(r["total"])}</td><td>{"Confirmée" if r["status"]=="confirmed" else "Annulée"}</td></tr>' for r in bookings)
        self.send_html('Administration',f'''<section class="listing admin-page"><span class="eyebrow">PILOTAGE</span><h1>Tableau de bord</h1><div class="metrics">{metrics}</div><div class="admin-grid"><section class="panel"><h2>Ajouter un hôtel</h2><form method="post" action="/admin/hotel">{form_csrf(self.csrf)}{field('Nom','name',extra='required')}{field('Ville','city',extra='required')}{field('Description','description',extra='required')}<button>Ajouter</button></form></section><section class="panel"><h2>Ajouter une chambre</h2><form method="post" action="/admin/room">{form_csrf(self.csrf)}<label>Hôtel<select name="hotel_id">{opts}</select></label>{field('Nom','name',extra='required')}{field('Prix par nuit (DA)','price','number',extra='min="1" required')}{field('Capacité','capacity','number',extra='min="1" max="8" required')}{field('Nombre de chambres','quantity','number',extra='min="1" max="100" required')}{field('Équipements','amenities',extra='required')}<button>Ajouter</button></form></section></div><h2>Hôtels</h2><div class="table-wrap"><table><tr><th>Nom</th><th>Ville</th><th>État</th><th>Action</th></tr>{hrows}</table></div><h2>Chambres</h2><div class="table-wrap"><table><tr><th>Chambre</th><th>Tarif</th><th>Stock</th><th>État</th><th>Action</th></tr>{rrows}</table></div><h2>Réservations</h2><div class="table-wrap"><table><tr><th>Client</th><th>Chambre</th><th>Dates</th><th>Montant</th><th>État</th></tr>{brows}</table></div></section>''')
    def do_POST(self):
        self.setup_request(); p=self.path_only
        try: length=int(self.headers.get('Content-Length',0))
        except ValueError: length=0
        if not 0<length<=20000: return self.send_html('Erreur','<p>Requête invalide.</p>',400)
        d={k:v[0] for k,v in parse_qs(self.rfile.read(length).decode('utf-8',errors='replace')).items()}
        if not hmac.compare_digest(d.get('csrf',''),self.csrf): return self.send_html('Erreur','<section class="panel">Session expirée. Rechargez la page.</section>',403)
        if p in ('/register','/login'):
            email=d.get('email','').strip().lower(); pw=d.get('password',''); name=d.get('name','').strip()
            if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or len(email)>150 or not 8<=len(pw)<=128: return self.redirect(p,'Vérifiez votre e-mail et votre mot de passe (8 caractères minimum).')
            with db() as c:
                if p=='/register':
                    if not 1<=len(name)<=100: return self.redirect(p,'Nom invalide.')
                    try: uid=c.execute('INSERT INTO users(name,email,password) VALUES(?,?,?)',(name,email,password_hash(pw))).lastrowid
                    except sqlite3.IntegrityError: return self.redirect(p,'Cette adresse e-mail est déjà utilisée.')
                else:
                    u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
                    if not u or not check_password(pw,u['password']): return self.redirect(p,'Identifiants incorrects.')
                    uid=u['id']
            self.login_session(uid); return self.redirect('/','Bienvenue sur Hotelia !')
        if not self.require(p.startswith('/admin/')): return
        if p=='/logout': self.login_session(None); return self.redirect('/')
        if p=='/reserve':
            a,b=d.get('arrival',''),d.get('departure',''); nights=valid_dates(a,b)
            try: g=int(d.get('guests','0'))
            except ValueError: g=0
            link='/room?'+urlencode({'id':d.get('room_id',''),'arrival':a,'departure':b,'guests':g})
            with db() as c:
                c.execute('BEGIN IMMEDIATE'); r=self.get_room(c,d.get('room_id',''))
                if not r or not nights or not 1<=g<=r['capacity']: return self.redirect(link,'Vérifiez les dates et le nombre de voyageurs.')
                if available(c,r,a,b)<=0: return self.redirect(link,'Cette chambre est complète pour ces dates.')
                c.execute('INSERT INTO bookings(user_id,room_id,arrival,departure,guests,total) VALUES(?,?,?,?,?,?)',(self.user['id'],r['id'],a,b,g,nights*r['price']))
            return self.redirect('/bookings','Votre réservation est confirmée !')
        if p=='/cancel':
            with db() as c: cur=c.execute("UPDATE bookings SET status='cancelled' WHERE id=? AND user_id=? AND status='confirmed' AND arrival>=?",(d.get('id',''),self.user['id'],date.today().isoformat())); ok=cur.rowcount
            return self.redirect('/bookings','Réservation annulée.' if ok else 'Annulation impossible.')
        if p.startswith('/admin/'):
            try:
                with db() as c:
                    if p=='/admin/hotel':
                        vals=[d.get(k,'').strip() for k in ('name','city','description')]
                        if any(not v or len(v)>500 for v in vals): raise ValueError()
                        c.execute("INSERT INTO hotels(name,city,description,theme) VALUES(?,?,?,'coast')",vals)
                    elif p=='/admin/room':
                        price,cap,qty=[int(d.get(k,'0')) for k in ('price','capacity','quantity')]; name=d.get('name','').strip(); am=d.get('amenities','').strip()
                        if not (1<=price<=10000000 and 1<=cap<=8 and 1<=qty<=100 and 1<=len(name)<=150 and 1<=len(am)<=500): raise ValueError()
                        c.execute('INSERT INTO rooms(hotel_id,name,price,capacity,quantity,amenities) VALUES(?,?,?,?,?,?)',(d.get('hotel_id'),name,price,cap,qty,am))
                    elif p=='/admin/toggle':
                        table={'hotel':'hotels','room':'rooms'}.get(d.get('type'))
                        if not table: raise ValueError()
                        c.execute(f'UPDATE {table} SET active=1-active WHERE id=?',(d.get('id'),))
                    else: raise ValueError()
            except (ValueError,sqlite3.IntegrityError): return self.redirect('/admin','Données invalides.')
            return self.redirect('/admin','Modification enregistrée.')
        self.send_html('Introuvable','<p>Action inconnue.</p>',404)

if __name__=='__main__':
    init(); print(f'Hotelia : http://localhost:{PORT} (Ctrl+C pour arrêter)',flush=True); ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
