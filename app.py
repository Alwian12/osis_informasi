import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

# ============ Setup App ============
app = Flask(__name__, static_folder="static", template_folder="templates")
app.config['SECRET_KEY'] = 'ganti_yang_lebih_aman'
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
os.makedirs(INSTANCE_DIR, exist_ok=True)
DB_PATH = os.path.join(INSTANCE_DIR, 'database.db')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + DB_PATH
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ============ Models ============
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=True)

    def set_password(self, pwd):
        self.password_hash = generate_password_hash(pwd)

    def check_password(self, pwd):
        return check_password_hash(self.password_hash, pwd)

class Berita(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    judul = db.Column(db.String(200), nullable=False)
    isi = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Kegiatan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    judul = db.Column(db.String(200), nullable=False)
    tanggal = db.Column(db.String(50), nullable=True)  # simpan string biar simpel (contoh: 17 Agustus 2025)
    deskripsi = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Galeri(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    judul = db.Column(db.String(200), nullable=False)
    image_url = db.Column(db.String(500), nullable=False)  # pakai URL saja biar simpel
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Surat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pengirim = db.Column(db.String(200), nullable=False)
    subjek = db.Column(db.String(200), nullable=False)
    isi = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ============ DB Init + Seed ============
with app.app_context():
    db.create_all()
    # Seed admin default
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', is_admin=True)
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()

# ============ Helpers ============
def login_required(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session or not session.get('is_admin'):
            flash('Silakan login sebagai admin.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapper

# ============ Public Routes ============
@app.route('/')
def index():
    berita = Berita.query.order_by(Berita.created_at.desc()).limit(3).all()
    kegiatan = Kegiatan.query.order_by(Kegiatan.created_at.desc()).limit(3).all()
    return render_template('index.html', berita=berita, kegiatan=kegiatan)

@app.route('/berita')
def public_berita():
    page = request.args.get('page', 1, type=int)
    berita_pagination = Berita.query.order_by(Berita.created_at.desc()).paginate(page=page, per_page=10)
    return render_template('berita.html', pagination=berita_pagination, berita=berita_pagination.items)

@app.route('/kegiatan')
def public_kegiatan():
    page = request.args.get('page', 1, type=int)
    kegiatan_pagination = Kegiatan.query.order_by(Kegiatan.created_at.desc()).paginate(page=page, per_page=10)
    return render_template('kegiatan.html', pagination=kegiatan_pagination, kegiatan=kegiatan_pagination.items)

@app.route('/galeri')
def public_galeri():
    items = Galeri.query.order_by(Galeri.created_at.desc()).all()
    return render_template('galeri.html', galeri=items)

@app.route('/surat', methods=['GET', 'POST'])
def public_surat():
    if request.method == 'POST':
        pengirim = request.form.get('pengirim', '').strip()
        subjek = request.form.get('subjek', '').strip()
        isi = request.form.get('isi', '').strip()
        if not pengirim or not subjek or not isi:
            flash('Semua field wajib diisi.', 'danger')
        else:
            s = Surat(pengirim=pengirim, subjek=subjek, isi=isi)
            db.session.add(s)
            db.session.commit()
            flash('Surat terkirim! Admin akan meninjau.', 'success')
            return redirect(url_for('public_surat'))
    # Tampilkan 10 surat terakhir (read-only publik)
    surat_list = Surat.query.order_by(Surat.created_at.desc()).limit(10).all()
    return render_template('surat.html', surat_list=surat_list)

@app.route('/search')
def search():
    q = request.args.get('q', '').strip()
    berita_hasil = []
    kegiatan_hasil = []
    if q:
        berita_hasil = Berita.query.filter(
            (Berita.judul.ilike(f'%{q}%')) | (Berita.isi.ilike(f'%{q}%'))
        ).order_by(Berita.created_at.desc()).all()
        kegiatan_hasil = Kegiatan.query.filter(
            (Kegiatan.judul.ilike(f'%{q}%')) | (Kegiatan.deskripsi.ilike(f'%{q}%'))
        ).order_by(Kegiatan.created_at.desc()).all()
    return render_template('search.html', q=q, berita_hasil=berita_hasil, kegiatan_hasil=kegiatan_hasil)

# ============ Auth ============
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        uname = request.form.get('username', '').strip()
        pwd = request.form.get('password', '').strip()
        u = User.query.filter_by(username=uname).first()
        if u and u.check_password(pwd):
            session['user_id'] = u.id
            session['username'] = u.username
            session['is_admin'] = bool(u.is_admin)
            flash('Login berhasil.', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Username atau password salah.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Kamu sudah logout.', 'info')
    return redirect(url_for('index'))

# ============ Admin ============
@app.route('/dashboard')
@login_required
def dashboard():
    total_berita = Berita.query.count()
    total_kegiatan = Kegiatan.query.count()
    total_galeri = Galeri.query.count()
    total_surat = Surat.query.count()
    return render_template('dashboard.html',
                           total_berita=total_berita,
                           total_kegiatan=total_kegiatan,
                           total_galeri=total_galeri,
                           total_surat=total_surat)

# ---- Berita (CRUD) ----
@app.route('/admin/berita')
@login_required
def admin_berita():
    items = Berita.query.order_by(Berita.created_at.desc()).all()
    return render_template('admin_berita_list.html', items=items)

@app.route('/admin/berita/add', methods=['GET', 'POST'])
@login_required
def admin_berita_add():
    if request.method == 'POST':
        judul = request.form.get('judul', '').strip()
        isi = request.form.get('isi', '').strip()
        if not judul or not isi:
            flash('Judul dan isi wajib.', 'danger')
        else:
            b = Berita(judul=judul, isi=isi)
            db.session.add(b)
            db.session.commit()
            flash('Berita ditambahkan.', 'success')
            return redirect(url_for('admin_berita'))
    return render_template('admin_berita_form.html', mode='add')

@app.route('/admin/berita/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
def admin_berita_edit(item_id):
    item = Berita.query.get_or_404(item_id)
    if request.method == 'POST':
        item.judul = request.form.get('judul', '').strip()
        item.isi = request.form.get('isi', '').strip()
        if not item.judul or not item.isi:
            flash('Judul dan isi wajib.', 'danger')
        else:
            db.session.commit()
            flash('Berita diupdate.', 'success')
            return redirect(url_for('admin_berita'))
    return render_template('admin_berita_form.html', mode='edit', item=item)

@app.route('/admin/berita/<int:item_id>/delete', methods=['POST'])
@login_required
def admin_berita_delete(item_id):
    item = Berita.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash('Berita dihapus.', 'success')
    return redirect(url_for('admin_berita'))

# ---- Kegiatan (CRUD) ----
@app.route('/admin/kegiatan')
@login_required
def admin_kegiatan():
    items = Kegiatan.query.order_by(Kegiatan.created_at.desc()).all()
    return render_template('admin_kegiatan_list.html', items=items)

@app.route('/admin/kegiatan/add', methods=['GET', 'POST'])
@login_required
def admin_kegiatan_add():
    if request.method == 'POST':
        judul = request.form.get('judul', '').strip()
        tanggal = request.form.get('tanggal', '').strip()
        deskripsi = request.form.get('deskripsi', '').strip()
        if not judul:
            flash('Judul wajib.', 'danger')
        else:
            k = Kegiatan(judul=judul, tanggal=tanggal, deskripsi=deskripsi)
            db.session.add(k)
            db.session.commit()
            flash('Kegiatan ditambahkan.', 'success')
            return redirect(url_for('admin_kegiatan'))
    return render_template('admin_kegiatan_form.html', mode='add')

@app.route('/admin/kegiatan/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
def admin_kegiatan_edit(item_id):
    item = Kegiatan.query.get_or_404(item_id)
    if request.method == 'POST':
        item.judul = request.form.get('judul', '').strip()
        item.tanggal = request.form.get('tanggal', '').strip()
        item.deskripsi = request.form.get('deskripsi', '').strip()
        if not item.judul:
            flash('Judul wajib.', 'danger')
        else:
            db.session.commit()
            flash('Kegiatan diupdate.', 'success')
            return redirect(url_for('admin_kegiatan'))
    return render_template('admin_kegiatan_form.html', mode='edit', item=item)

@app.route('/admin/kegiatan/<int:item_id>/delete', methods=['POST'])
@login_required
def admin_kegiatan_delete(item_id):
    item = Kegiatan.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash('Kegiatan dihapus.', 'success')
    return redirect(url_for('admin_kegiatan'))

# ---- Galeri (Admin sederhana) ----
@app.route('/admin/galeri', methods=['GET', 'POST'])
@login_required
def admin_galeri():
    if request.method == 'POST':
        judul = request.form.get('judul', '').strip()
        image_url = request.form.get('image_url', '').strip()
        if not judul or not image_url:
            flash('Judul dan URL gambar wajib.', 'danger')
        else:
            g = Galeri(judul=judul, image_url=image_url)
            db.session.add(g)
            db.session.commit()
            flash('Gambar ditambahkan ke galeri.', 'success')
            return redirect(url_for('admin_galeri'))
    items = Galeri.query.order_by(Galeri.created_at.desc()).all()
    return render_template('admin_galeri.html', items=items)

@app.route('/admin/galeri/<int:item_id>/delete', methods=['POST'])
@login_required
def admin_galeri_delete(item_id):
    item = Galeri.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash('Gambar dihapus.', 'success')
    return redirect(url_for('admin_galeri'))

# ---- Surat (Admin baca daftar) ----
@app.route('/admin/surat')
@login_required
def admin_surat():
    items = Surat.query.order_by(Surat.created_at.desc()).all()
    return render_template('admin_surat.html', items=items)

# ============ Run ============
if __name__ == '__main__':
    # Jalankan di 0.0.0.0 supaya bisa diakses dari LAN (opsional)
    app.run(host='0.0.0.0', port=5000, debug=True)

