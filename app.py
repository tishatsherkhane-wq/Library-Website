from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from datetime import date, timedelta
from functools import wraps

app = Flask(__name__)
app.secret_key = 'library_secret_key_2024'

# ── DB CONFIG ──────────────────────────────────────────────
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': 'tisha',
    'database': 'library_management'
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

# ── AUTH DECORATOR ─────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ── LOGIN / LOGOUT ─────────────────────────────────────────
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'admin' in session:
        return redirect(url_for('dashboard'))
    error = None
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()
        db = get_db()
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT * FROM admins WHERE username=%s AND password=%s", (username, password))
        admin = cur.fetchone()
        db.close()
        if admin:
            session['admin'] = admin['username']
            return redirect(url_for('dashboard'))
        else:
            error = 'Invalid credentials. Please try again.'
    return render_template('reports_login.html', error=error)

@app.route('/logout')
def logout():
    session.pop('admin', None)
    return redirect(url_for('login'))

# ── DASHBOARD ──────────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("SELECT COUNT(*) AS total FROM books")
    total_books = cur.fetchone()['total']

    cur.execute("SELECT COUNT(*) AS total FROM students")
    total_students = cur.fetchone()['total']

    cur.execute("SELECT COUNT(*) AS total FROM borrowed_books WHERE status='Borrowed'")
    total_borrowed = cur.fetchone()['total']

    cur.execute("SELECT COUNT(*) AS total FROM borrowed_books WHERE status='Borrowed' AND due_date < CURDATE()")
    total_overdue = cur.fetchone()['total']

    # Recent borrows
    cur.execute("""
        SELECT bb.id, b.book_name, s.student_name, bb.borrow_date, bb.due_date, bb.status,
               DATEDIFF(CURDATE(), bb.due_date) AS days_overdue
        FROM borrowed_books bb
        JOIN books b ON bb.book_id = b.id
        JOIN students s ON bb.student_id = s.id
        WHERE bb.status = 'Borrowed'
        ORDER BY bb.borrow_date DESC LIMIT 8
    """)
    recent = cur.fetchall()

    # Category distribution
    cur.execute("SELECT category, COUNT(*) AS cnt FROM books GROUP BY category ORDER BY cnt DESC")
    categories = cur.fetchall()

    db.close()
    return render_template('dashboard.html',
        total_books=total_books,
        total_students=total_students,
        total_borrowed=total_borrowed,
        total_overdue=total_overdue,
        recent=recent,
        categories=categories
    )

# ── BOOKS ──────────────────────────────────────────────────
@app.route('/books')
@login_required
def books():
    q = request.args.get('q', '').strip()
    db = get_db()
    cur = db.cursor(dictionary=True)
    if q:
        cur.execute("""
            SELECT * FROM books
            WHERE book_name LIKE %s OR author LIKE %s OR category LIKE %s
            ORDER BY book_name
        """, (f'%{q}%', f'%{q}%', f'%{q}%'))
    else:
        cur.execute("SELECT * FROM books ORDER BY book_name")
    all_books = cur.fetchall()
    db.close()
    return render_template('books.html', books=all_books, query=q)

@app.route('/books/add', methods=['POST'])
@login_required
def add_book():
    name = request.form['book_name'].strip()
    author = request.form['author'].strip()
    category = request.form['category'].strip()
    qty = int(request.form['quantity'])
    db = get_db()
    cur = db.cursor()
    cur.execute("""
        INSERT INTO books (book_name, author, category, quantity, available, status)
        VALUES (%s, %s, %s, %s, %s, 'Available')
    """, (name, author, category, qty, qty))
    db.commit()
    db.close()
    flash('Book added successfully!', 'success')
    return redirect(url_for('books'))

@app.route('/books/delete/<int:book_id>', methods=['POST'])
@login_required
def delete_book(book_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM books WHERE id=%s", (book_id,))
    db.commit()
    db.close()
    flash('Book removed.', 'info')
    return redirect(url_for('books'))

# ── STUDENTS / USERS ───────────────────────────────────────
@app.route('/students')
@login_required
def students():
    q = request.args.get('q', '').strip()
    db = get_db()
    cur = db.cursor(dictionary=True)
    if q:
        cur.execute("""
            SELECT s.*,
                   COUNT(bb.id) AS total_borrowed,
                   SUM(CASE WHEN bb.status='Borrowed' THEN 1 ELSE 0 END) AS currently_holding
            FROM students s
            LEFT JOIN borrowed_books bb ON s.id = bb.student_id
            WHERE s.student_name LIKE %s OR s.email LIKE %s OR s.department LIKE %s
            GROUP BY s.id
            ORDER BY s.student_name
        """, (f'%{q}%', f'%{q}%', f'%{q}%'))
    else:
        cur.execute("""
            SELECT s.*,
                   COUNT(bb.id) AS total_borrowed,
                   SUM(CASE WHEN bb.status='Borrowed' THEN 1 ELSE 0 END) AS currently_holding
            FROM students s
            LEFT JOIN borrowed_books bb ON s.id = bb.student_id
            GROUP BY s.id
            ORDER BY s.student_name
        """)
    all_students = cur.fetchall()
    db.close()
    return render_template('search_users.html', students=all_students, query=q)

@app.route('/students/add', methods=['POST'])
@login_required
def add_student():
    db = get_db()
    cur = db.cursor()
    cur.execute("""
        INSERT INTO students (student_name, email, phone, department)
        VALUES (%s, %s, %s, %s)
    """, (
        request.form['student_name'].strip(),
        request.form['email'].strip(),
        request.form['phone'].strip(),
        request.form['department'].strip()
    ))
    db.commit()
    db.close()
    flash('Student added!', 'success')
    return redirect(url_for('students'))

# ── BORROW ─────────────────────────────────────────────────
@app.route('/borrow', methods=['GET', 'POST'])
@login_required
def borrow():
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, book_name, author FROM books WHERE available > 0 ORDER BY book_name")
    available_books = cur.fetchall()
    cur.execute("SELECT id, student_name, department FROM students ORDER BY student_name")
    all_students = cur.fetchall()

    if request.method == 'POST':
        book_id = int(request.form['book_id'])
        student_id = int(request.form['student_id'])
        borrow_date = request.form['borrow_date']
        due_date = request.form['due_date']

        cur2 = db.cursor()
        cur2.execute("""
            INSERT INTO borrowed_books (book_id, student_id, borrow_date, due_date, status)
            VALUES (%s, %s, %s, %s, 'Borrowed')
        """, (book_id, student_id, borrow_date, due_date))
        cur2.execute("""
            UPDATE books SET available = available - 1,
            status = CASE WHEN available - 1 = 0 THEN 'Unavailable' ELSE 'Available' END
            WHERE id = %s
        """, (book_id,))
        db.commit()
        flash('Book issued successfully!', 'success')
        db.close()
        return redirect(url_for('borrowed_books'))

    db.close()
    today = date.today().isoformat()
    default_due = (date.today() + timedelta(days=14)).isoformat()
    return render_template('issue_return.html',
        books=available_books, students=all_students,
        today=today, default_due=default_due, mode='borrow'
    )

# ── RETURN ─────────────────────────────────────────────────
@app.route('/return/<int:borrow_id>', methods=['POST'])
@login_required
def return_book(borrow_id):
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM borrowed_books WHERE id=%s", (borrow_id,))
    record = cur.fetchone()
    if record and record['status'] == 'Borrowed':
        cur2 = db.cursor()
        cur2.execute("""
            UPDATE borrowed_books SET status='Returned', return_date=CURDATE()
            WHERE id=%s
        """, (borrow_id,))
        cur2.execute("""
            UPDATE books SET available = available + 1, status='Available'
            WHERE id=%s
        """, (record['book_id'],))
        db.commit()
        flash('Book returned successfully!', 'success')
    db.close()
    return redirect(url_for('borrowed_books'))

# ── BORROWED BOOKS LIST ────────────────────────────────────
@app.route('/borrowed')
@login_required
def borrowed_books():
    filter_type = request.args.get('filter', 'all')
    db = get_db()
    cur = db.cursor(dictionary=True)

    base_query = """
        SELECT bb.id, b.book_name, b.author, s.student_name, s.department,
               bb.borrow_date, bb.due_date, bb.return_date, bb.status,
               DATEDIFF(CURDATE(), bb.due_date) AS days_overdue
        FROM borrowed_books bb
        JOIN books b ON bb.book_id = b.id
        JOIN students s ON bb.student_id = s.id
    """

    if filter_type == 'overdue':
        cur.execute(base_query + " WHERE bb.status='Borrowed' AND bb.due_date < CURDATE() ORDER BY bb.due_date ASC")
    elif filter_type == 'active':
        cur.execute(base_query + " WHERE bb.status='Borrowed' ORDER BY bb.due_date ASC")
    elif filter_type == 'returned':
        cur.execute(base_query + " WHERE bb.status='Returned' ORDER BY bb.return_date DESC")
    else:
        cur.execute(base_query + " ORDER BY bb.borrow_date DESC")

    records = cur.fetchall()
    db.close()
    return render_template('edit_book.html', records=records, filter_type=filter_type)

# ── RUN ────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run(debug=True, port=5000)
