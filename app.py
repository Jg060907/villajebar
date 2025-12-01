from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
import sqlite3, os
from werkzeug.security import check_password_hash
from functools import wraps
from datetime import datetime

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, 'villaje.db')

app = Flask(__name__)
app.secret_key = os.environ.get('VILLAJE_SECRET', 'change_this_in_production')


# =========================
# BANCO DE DADOS
# =========================
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# =========================
# LIMPEZA AUTOMÁTICA
# =========================
def cleanup_old_shows():
    db = get_db()
    db.execute("DELETE FROM shows WHERE date(data_show) < date('now')")
    db.commit()
    db.close()

cleanup_old_shows()


# =========================
# LOGIN REQUIRED DECORATOR
# =========================
def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)
    return wrapped


# =========================
# FILTER: FORMATAR DATA
# =========================
@app.template_filter('format_date')
def format_date(value, format='%d/%m/%Y'):
    try:
        date_obj = datetime.strptime(value, '%Y-%m-%d')
        return date_obj.strftime(format)
    except Exception:
        return value


# =========================
# FUNÇÃO ÚTIL: LIMPAR SHOWS PASSADOS
# =========================
def limpar_shows_passados():
    db = get_db()
    db.execute("""
        DELETE FROM shows
        WHERE date(data_show) < date('now')
    """)
    db.commit()
    db.close()


# =========================
# ROTAS DO SITE
# =========================
@app.route('/')
def index():
    limpar_shows_passados()
    db = get_db()

    shows = db.execute("""
        SELECT * FROM shows
        WHERE date(data_show) >= date('now')
        ORDER BY date(data_show) ASC
    """).fetchall()

    db.close()
    return render_template('index.html', shows=shows)


@app.route('/shows')
def shows():
    limpar_shows_passados()
    db = get_db()

    shows = db.execute("""
        SELECT * FROM shows
        WHERE date(data_show) >= date('now')
        ORDER BY date(data_show) ASC
    """).fetchall()

    db.close()
    return render_template('shows.html', shows=shows)


@app.route('/reservar', methods=['POST'])
def reservar():

    show_id = request.form.get("show_id")
    nome = request.form.get('nome_cliente')
    telefone = request.form.get('telefone')
    quantidade = request.form.get('quantidade_pessoas') or 1
    observacao = request.form.get('observacao')

    if not show_id:
        flash("Selecione um show válido antes de reservar.", "danger")
        return redirect(url_for("index"))

    db = get_db()
    show = db.execute("SELECT id_show, data_show, artista FROM shows WHERE id_show = ?", (show_id,)).fetchone()

    if not show:
        db.close()
        flash("Show não encontrado.", "danger")
        return redirect(url_for("index"))

    try:
        show_date = datetime.strptime(show['data_show'], '%Y-%m-%d').date()
        today = datetime.utcnow().date()
    except Exception:
        db.close()
        flash("Data do show inválida no sistema. Contate o administrador.", "danger")
        return redirect(url_for("index"))

    if show_date < today:
        db.close()
        flash("Não é possível reservar para um show cuja data já passou.", "danger")
        return redirect(url_for("index"))

    db.execute("""
        INSERT INTO reservas (nome_cliente, telefone, data_reserva, quantidade_pessoas, observacao, show_id)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (nome, telefone, show['data_show'], quantidade, observacao, show_id))

    db.commit()
    db.close()

    flash("Reserva registrada com sucesso!", "success")
    return redirect(url_for('index'))


# =========================
# LOGIN / LOGOUT
# =========================
@app.route('/login', methods=['GET', 'POST'])
def login():
    next_page = request.args.get('next') or url_for('admin_dashboard')

    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']

        db = get_db()
        user = db.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
        db.close()

        if user and check_password_hash(user['senha_hash'], senha):
            session['admin_logged_in'] = True
            session['admin_email'] = user['email']
            return redirect(next_page)

        flash("Credenciais inválidas", "danger")

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


# =========================
# PAINEL ADMIN
# =========================
@app.route('/admin')
@login_required
def admin_dashboard():
    limpar_shows_passados()
    db = get_db()

    shows = db.execute("""
        SELECT * FROM shows
        ORDER BY date(data_show) ASC
    """).fetchall()

    reservas = db.execute("""
        SELECT r.*, s.artista AS artista_show, s.data_show AS data_do_show
        FROM reservas r
        LEFT JOIN shows s ON s.id_show = r.show_id
        WHERE date(r.data_reserva) >= date('now')
        ORDER BY date(r.data_reserva) ASC
        LIMIT 50
    """).fetchall()

    db.close()
    return render_template('admin.html', shows=shows, reservas=reservas)


@app.route('/admin/shows/new', methods=['GET', 'POST'])
@login_required
def admin_new_show():

    if request.method == 'POST':
        artista = request.form['artista']
        data_show = request.form['data_show']
        descricao = request.form['descricao']

        # =======================
        # UPLOAD DE IMAGEM
        # =======================
        imagem_file = request.files.get("imagem_file")

        if not imagem_file:
            flash("Envie uma imagem válida.", "danger")
            return redirect(url_for('admin_new_show'))

        upload_dir = os.path.join(BASE_DIR, "static", "img", "uploads")
        os.makedirs(upload_dir, exist_ok=True)

        filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{imagem_file.filename}"
        filepath = os.path.join(upload_dir, filename)

        imagem_file.save(filepath)

        imagem_url = f"/static/img/uploads/{filename}"

        # =======================

        try:
            _ = datetime.strptime(data_show, '%Y-%m-%d')
        except Exception:
            flash("Formato de data inválido. Use YYYY-MM-DD.", "danger")
            return redirect(url_for('admin_new_show'))

        db = get_db()
        db.execute("""
            INSERT INTO shows (data_show, artista, descricao, imagem_url)
            VALUES (?, ?, ?, ?)
        """, (data_show, artista, descricao, imagem_url))
        db.commit()
        db.close()

        flash("Show criado com sucesso!", "success")
        return redirect(url_for('admin_dashboard'))

    return render_template('admin_new_show.html')


@app.route('/admin/shows/delete/<int:id_show>', methods=['POST'])
@login_required
def admin_delete_show(id_show):
    db = get_db()
    db.execute("DELETE FROM shows WHERE id_show = ?", (id_show,))
    db.execute("DELETE FROM reservas WHERE show_id = ?", (id_show,))
    db.commit()
    db.close()

    flash("Show removido.", "success")
    return redirect(url_for('admin_dashboard'))


# =========================
# SERVIR IMAGENS
# =========================
@app.route('/uploads/<path:filename>')
def uploads(filename):
    return send_from_directory(os.path.join(BASE_DIR, 'static', 'img'), filename)


# =========================
# RUN
# =========================
if __name__ == '__main__':
    app.run(debug=True)
