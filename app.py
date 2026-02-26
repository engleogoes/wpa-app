from flask import Flask, render_template, request, redirect, session, send_from_directory, send_file, Response
import sqlite3
from datetime import datetime
import os
from werkzeug.utils import secure_filename
import csv
import io

UPLOAD_FOLDER = "uploads"

app = Flask(__name__)
app.secret_key = 'super_secure_key'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# =========================
# DATABASE (MAIN)
# =========================
def create_database():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_name TEXT,
            business_id TEXT,
            processing_date TEXT,
            created_at TEXT,
            template TEXT,
            priority TEXT,
            edit_content INTEGER,
            edit_content_notes TEXT,
            edit_content_files TEXT,
            edit_products INTEGER,
            edit_products_notes TEXT,
            edit_products_files TEXT
        )
    ''')

    cursor.execute("PRAGMA table_info(records)")
    columns = [column[1] for column in cursor.fetchall()]
    if "priority" not in columns:
        cursor.execute("ALTER TABLE records ADD COLUMN priority TEXT")

    conn.commit()
    conn.close()

# =========================
# DATABASE (PROCESSED)
# =========================
def create_processed_database():
    conn = sqlite3.connect('processed.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY,
            business_name TEXT,
            business_id TEXT,
            processing_date TEXT,
            created_at TEXT,
            template TEXT,
            priority TEXT,
            edit_content INTEGER,
            edit_content_notes TEXT,
            edit_content_files TEXT,
            edit_products INTEGER,
            edit_products_notes TEXT,
            edit_products_files TEXT
        )
    ''')

    conn.commit()
    conn.close()

create_database()
create_processed_database()

# =========================
# LOGIN
# =========================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form['user'] == "admin" and request.form['password'] == "1234":
            session['logged'] = True
            return redirect('/')
        return "Invalid credentials"
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged', None)
    return redirect('/login')

# =========================
# HOME
# =========================
@app.route('/')
def index():
    if not session.get('logged'):
        return redirect('/login')

    today = datetime.now().strftime("%Y-%m-%d")
    return render_template('form.html', today=today, record=None)

# =========================
# EDIT RECORD  ✅ ADICIONADO
# =========================
@app.route('/edit/<int:record_id>', methods=['GET', 'POST'])
def edit(record_id):
    if not session.get('logged'):
        return redirect('/login')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    if request.method == 'POST':

        business_name = request.form['business_name']
        business_id = request.form['business_id']
        processing_date = request.form['processing_date']
        template = request.form['template']
        priority = request.form.get('priority')

        edit_content = 1 if request.form.get('edit_content') else 0
        edit_content_notes = request.form.get('edit_content_notes')

        edit_products = 1 if request.form.get('edit_products') else 0
        edit_products_notes = request.form.get('edit_products_notes')

        # Buscar arquivos antigos
        cursor.execute("SELECT edit_content_files, edit_products_files FROM records WHERE id=?", (record_id,))
        old_files = cursor.fetchone()

        old_content_files = old_files[0].split(",") if old_files[0] else []
        old_products_files = old_files[1].split(",") if old_files[1] else []

        # Upload novos arquivos
        for file in request.files.getlist('edit_content_files'):
            if file.filename:
                filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{secure_filename(file.filename)}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                old_content_files.append(filename)

        for file in request.files.getlist('edit_products_files'):
            if file.filename:
                filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{secure_filename(file.filename)}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                old_products_files.append(filename)

        cursor.execute('''
            UPDATE records SET
                business_name=?,
                business_id=?,
                processing_date=?,
                template=?,
                priority=?,
                edit_content=?,
                edit_content_notes=?,
                edit_content_files=?,
                edit_products=?,
                edit_products_notes=?,
                edit_products_files=?
            WHERE id=?
        ''', (
            business_name,
            business_id,
            processing_date,
            template,
            priority,
            edit_content,
            edit_content_notes,
            ",".join(old_content_files) if old_content_files else None,
            edit_products,
            edit_products_notes,
            ",".join(old_products_files) if old_products_files else None,
            record_id
        ))

        conn.commit()
        conn.close()

        return redirect('/records')

    # GET
    cursor.execute("SELECT * FROM records WHERE id=?", (record_id,))
    record = cursor.fetchone()
    conn.close()

    today = datetime.now().strftime("%Y-%m-%d")
    return render_template('form.html', record=record, today=today)

# =========================
# SUBMIT
# =========================
@app.route('/submit', methods=['POST'])
def submit():
    if not session.get('logged'):
        return redirect('/login')

    business_name = request.form['business_name']
    business_id = request.form['business_id']
    processing_date = request.form['processing_date']
    template = request.form['template']
    priority = request.form.get('priority')

    edit_content = 1 if request.form.get('edit_content') else 0
    edit_content_notes = request.form.get('edit_content_notes')

    edit_products = 1 if request.form.get('edit_products') else 0
    edit_products_notes = request.form.get('edit_products_notes')

    edit_content_files_list = []
    for file in request.files.getlist('edit_content_files'):
        if file.filename:
            filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{secure_filename(file.filename)}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            edit_content_files_list.append(filename)

    edit_products_files_list = []
    for file in request.files.getlist('edit_products_files'):
        if file.filename:
            filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{secure_filename(file.filename)}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            edit_products_files_list.append(filename)

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO records
        (business_name, business_id, processing_date, created_at, template, priority,
         edit_content, edit_content_notes, edit_content_files,
         edit_products, edit_products_notes, edit_products_files)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        business_name, business_id, processing_date, created_at, template, priority,
        edit_content, edit_content_notes,
        ",".join(edit_content_files_list) if edit_content_files_list else None,
        edit_products, edit_products_notes,
        ",".join(edit_products_files_list) if edit_products_files_list else None
    ))

    conn.commit()
    conn.close()

    return redirect('/records')

# =========================
# RESTANTE DO SEU CÓDIGO
# (processed_records, records, done, download, details, delete)
# =========================

# =========================
# PROCESSED RECORDS PAGE
# =========================
@app.route('/processed_records')
def processed_records():
    if not session.get('logged'):
        return redirect('/login')

    search = request.args.get('search')

    conn = sqlite3.connect('processed.db')
    cursor = conn.cursor()

    base_query = "SELECT * FROM records"

    order_clause = """
        ORDER BY 
        date(processing_date) ASC,
        CASE priority
            WHEN 'High' THEN 1
            WHEN 'Medium' THEN 2
            WHEN 'Low' THEN 3
            ELSE 4
        END ASC
    """

    if search:
        cursor.execute(f"""
            {base_query}
            WHERE business_name LIKE ?
            OR business_id LIKE ?
            OR processing_date LIKE ?
            OR template LIKE ?
            OR priority LIKE ?
            {order_clause}
        """, (f"%{search}%",)*5)
    else:
        cursor.execute(f"{base_query} {order_clause}")

    data = cursor.fetchall()
    conn.close()

    return render_template('processed_records.html', data=data, search=search)

# =========================
# RECORDS + ORDERING
# =========================
@app.route('/records')
def records():
    if not session.get('logged'):
        return redirect('/login')

    search = request.args.get('search')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    base_query = "SELECT * FROM records"

    order_clause = """
        ORDER BY 
        date(processing_date) ASC,
        CASE priority
            WHEN 'High' THEN 1
            WHEN 'Medium' THEN 2
            WHEN 'Low' THEN 3
            ELSE 4
        END ASC
    """

    if search:
        cursor.execute(f"""
            {base_query}
            WHERE business_name LIKE ?
            OR business_id LIKE ?
            OR processing_date LIKE ?
            OR template LIKE ?
            OR priority LIKE ?
            {order_clause}
        """, (f"%{search}%",)*5)
    else:
        cursor.execute(f"{base_query} {order_clause}")

    data = cursor.fetchall()
    conn.close()

    return render_template('lista.html', data=data, search=search)

# =========================
# MARK AS DONE
# =========================
@app.route('/done/<int:record_id>')
def mark_done(record_id):
    if not session.get('logged'):
        return redirect('/login')

    conn_main = sqlite3.connect('database.db')
    cursor_main = conn_main.cursor()

    cursor_main.execute("SELECT * FROM records WHERE id=?", (record_id,))
    record = cursor_main.fetchone()

    if record:
        conn_processed = sqlite3.connect('processed.db')
        cursor_processed = conn_processed.cursor()

        cursor_processed.execute('''
            INSERT INTO records VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', record)

        conn_processed.commit()
        conn_processed.close()

        cursor_main.execute("DELETE FROM records WHERE id=?", (record_id,))
        conn_main.commit()

    conn_main.close()
    return redirect('/records')

# =========================
# DOWNLOAD PROCESSED AS CSV
# =========================
@app.route('/download_processed')
def download_processed():
    if not session.get('logged'):
        return redirect('/login')

    conn = sqlite3.connect('processed.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM records")
    rows = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "ID",
        "Business Name",
        "Business ID",
        "Processing Date",
        "Created At",
        "Template",
        "Priority",
        "Edit Content",
        "Edit Content Notes",
        "Edit Content Files",
        "Edit Products",
        "Edit Products Notes",
        "Edit Products Files"
    ])

    writer.writerows(rows)

    output.seek(0)

    return Response(
        output,
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=processed_records.csv"
        }
    )

# =========================
# DETAILS
# =========================
#@app.route('/details/<int:record_id>')
#def details(record_id):
#    if not session.get('logged'):
#        return redirect('/login')
#
#    conn = sqlite3.connect('database.db')
#    cursor = conn.cursor()
#    cursor.execute("SELECT * FROM records WHERE id=?", (record_id,))
#    record = cursor.fetchone()
#    conn.close()
#
#    return render_template('details.html', record=record)

# =========================
# DETAILS (MAIN + PROCESSED)
# =========================
@app.route('/details/<int:record_id>')
def details(record_id):
    if not session.get('logged'):
        return redirect('/login')

    record = None

    # 🔎 Primeiro tenta no banco principal
    conn_main = sqlite3.connect('database.db')
    cursor_main = conn_main.cursor()
    cursor_main.execute("SELECT * FROM records WHERE id=?", (record_id,))
    record = cursor_main.fetchone()
    conn_main.close()

    # 🔎 Se não encontrar, procura no processed.db
    if not record:
        conn_processed = sqlite3.connect('processed.db')
        cursor_processed = conn_processed.cursor()
        cursor_processed.execute("SELECT * FROM records WHERE id=?", (record_id,))
        record = cursor_processed.fetchone()
        conn_processed.close()

    return render_template('details.html', record=record)

# =========================
# DELETE RECORD
# =========================
@app.route('/delete/<int:record_id>')
def delete(record_id):
    if not session.get('logged'):
        return redirect('/login')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM records WHERE id=?", (record_id,))
    conn.commit()
    conn.close()

    return redirect('/records')

# =========================
# DOWNLOAD FILE
# =========================
@app.route('/download/<filename>')
def download(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

# =========================
# DELETE ATTACHED FILE
# =========================
@app.route('/delete_file/<int:record_id>/<file_type>/<filename>')
def delete_file(record_id, file_type, filename):
    if not session.get('logged'):
        return redirect('/login')

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    # Determinar qual campo atualizar
    if file_type == "edit_content":
        field_name = "edit_content_files"
    elif file_type == "edit_products":
        field_name = "edit_products_files"
    else:
        conn.close()
        return redirect(f'/edit/{record_id}')

    # Buscar arquivos atuais
    cursor.execute(f"SELECT {field_name} FROM records WHERE id=?", (record_id,))
    result = cursor.fetchone()

    if result and result[0]:
        files = result[0].split(",")

        if filename in files:
            files.remove(filename)

            # Atualizar banco
            updated_files = ",".join(files) if files else None
            cursor.execute(
                f"UPDATE records SET {field_name}=? WHERE id=?",
                (updated_files, record_id)
            )
            conn.commit()

    conn.close()

    # Remover arquivo físico
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(file_path):
        os.remove(file_path)

    return redirect(f'/edit/{record_id}')

if __name__ == '__main__':
    app.run()