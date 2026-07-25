from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'mysecret123'


# =========================
#💠 DATABASE
# =========================

def init_db():

    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()

    # USERS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            password TEXT
        )
    """)

    # TRANSACTIONS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            type TEXT,
            amount INTEGER,
            category TEXT,
            date TEXT
        )
    """)

    conn.commit()
    conn.close()


init_db()


# =========================
#💠 HOME
# =========================

@app.route('/')
def home():
    return render_template('index.html')


# =========================
#💠 SIGNUP
# =========================

@app.route('/signup', methods=['GET', 'POST'])
def signup():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect('users.db')
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users(name, email, password) VALUES (?, ?, ?)",
            (name, email, password)
        )

        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template('signup.html')


# =========================
# 💠LOGIN
# =========================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect('users.db')
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )

        user = cursor.fetchone()

        conn.close()

        if user:

            session['user_id'] = user[0]

            return redirect('/dashboard')

        else:

            return "Invalid Login ❌"

    return render_template('login.html')


# =========================
#💠 LOGOUT
# =========================

@app.route('/logout')
def logout():

    session.pop('user_id', None)

    return redirect('/login')


# =========================
#💠 ADD TRANSACTION
# =========================

@app.route('/add', methods=['GET', 'POST'])
def add():

    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':

        type = request.form['type']
        amount = int(request.form['amount'])
        category = request.form['category']

        date = datetime.now().strftime('%Y-%m-%d')

        conn = sqlite3.connect('users.db')
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO transactions
            (user_id, type, amount, category, date)
            VALUES (?, ?, ?, ?, ?)
        """, (
            session['user_id'],
            type,
            amount,
            category,
            date
        ))

        conn.commit()
        conn.close()

        return redirect('/dashboard')

    return render_template('add.html')


# =========================
#💠 DASHBOARD
# =========================

@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect('/login')

    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()

    filter_type = request.args.get('filter')
    search = request.args.get('search')

    # FILTER + SEARCH

    if filter_type == 'today':

        cursor.execute("""
            SELECT * FROM transactions
            WHERE user_id=?
            AND date = DATE('now')
            ORDER BY id DESC
        """, (session['user_id'],))

    elif filter_type == 'month':

        cursor.execute("""
            SELECT * FROM transactions
            WHERE user_id=?
            AND strftime('%Y-%m', date)=strftime('%Y-%m', 'now')
            ORDER BY id DESC
        """, (session['user_id'],))

    else:

        if search:

            cursor.execute("""
                SELECT * FROM transactions
                WHERE user_id=?
                AND (
                    lower(type) LIKE ?
                    OR lower(category) LIKE ?
                )
                ORDER BY id DESC
            """, (
                session['user_id'],
                f'%{search.lower()}%',
                f'%{search.lower()}%'
            ))

        else:

            cursor.execute("""
                SELECT * FROM transactions
                WHERE user_id=?
                ORDER BY id DESC
            """, (session['user_id'],))

    data = cursor.fetchall()

    # TOTALS

    income = 0
    expense = 0

    for row in data:

        if row[2].lower() == 'income':
            income += row[3]

        elif row[2].lower() == 'expense':
         expense += row[3]

    total = income - expense

    # CATEGORY CHART

    cursor.execute("""
        SELECT category, SUM(amount)
        FROM transactions
        WHERE lower(type)='expense'
        AND user_id=?
        GROUP BY category
    """, (session['user_id'],))

    category_data = cursor.fetchall()

    categories = [row[0] for row in category_data]
    amounts = [row[1] for row in category_data]

    # MONTHLY CHART

    cursor.execute("""
        SELECT substr(date,1,7), SUM(amount)
        FROM transactions
        WHERE type='Expense'
        AND user_id=?
        GROUP BY substr(date,1,7)
    """, (session['user_id'],))

    monthly_data = cursor.fetchall()

    months = [row[0] for row in monthly_data]
    monthly_amounts = [row[1] for row in monthly_data]

    # SMART INSIGHT

    if amounts:

        max_amount = max(amounts)
        max_index = amounts.index(max_amount)

        top_category = categories[max_index]

        insight = f"You spend most on {top_category} 💸"

    else:

        insight = "No expenses yet"

    conn.close()

    return render_template(
        'dashboard.html',
        data=data,
        total=total,
        income=income,
        expense=expense,
        categories=categories,
        amounts=amounts,
        insight=insight,
        months=months,
        monthly_amounts=monthly_amounts
    )

# =========================
# 💠DELETE TRANSACTION
# =========================

@app.route('/delete/<int:id>')
def delete(id):

    if 'user_id' not in session:
        return redirect('/login')

    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM transactions
        WHERE id=? AND user_id=?
    """, (id, session['user_id']))

    conn.commit()
    conn.close()

    return redirect('/dashboard')


# =========================
#💠 ADMIN PANEL
# =========================

@app.route('/admin')
def admin():

    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()

    cursor.execute("SELECT * FROM transactions")
    transactions = cursor.fetchall()

    conn.close()

    return render_template(
        'admin.html',
        users=users,
        transactions=transactions
    )

#💠Edit option

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):

    if 'user_id' not in session:
        return redirect('/login')

    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()

    # UPDATE
    if request.method == 'POST':

        type = request.form['type']
        amount = request.form['amount']
        category = request.form['category']

        cursor.execute("""
            UPDATE transactions
            SET type=?, amount=?, category=?
            WHERE id=? AND user_id=?
        """, (
            type,
            amount,
            category,
            id,
            session['user_id']
        ))

        conn.commit()

        conn.close()

        return redirect('/dashboard')

    # FETCH OLD DATA
    cursor.execute("""
        SELECT * FROM transactions
        WHERE id=? AND user_id=?
    """, (
        id,
        session['user_id']
    ))

    transaction = cursor.fetchone()

    conn.close()

    return render_template(
        'edit.html',
        transaction=transaction
    )

# =========================
#💠 ADMIN DELETE
# =========================

@app.route('/admin_delete/<int:id>', methods=['POST'])
def admin_delete(id):

    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM transactions WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect('/admin')


# =========================
#💠 DOWNLOAD PDF
# =========================

@app.route('/download')
def download():

    from reportlab.platypus import (
        SimpleDocTemplate,
        Table,
        TableStyle,
        Paragraph,
        Spacer
    )

    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus.flowables import HRFlowable

    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()

    cursor.execute("""
        SELECT type, amount, category
        FROM transactions
        WHERE user_id=?
    """, (session['user_id'],))

    data = cursor.fetchall()

    income = sum(row[1] for row in data if row[0] == 'Income')

    expense = sum(row[1] for row in data if row[0] == 'Expense')

    balance = income - expense

    conn.close()

    pdf_file = "Expense_Report.pdf"

    doc = SimpleDocTemplate(pdf_file)

    styles = getSampleStyleSheet()

    elements = []

    # TITLE
    title = Paragraph(
        "<font size=24 color='darkblue'><b>Expense Report</b></font>",
        styles['Title']
    )

    elements.append(title)

    elements.append(Spacer(1, 20))

    elements.append(
        HRFlowable(width="100%", color=colors.grey)
    )

    elements.append(Spacer(1, 20))

    # TABLE DATA
    table_data = [['Type', 'Amount', 'Category']]

    for row in data:

        table_data.append([
            row[0],
            f"Rs. {row[1]}",
            row[2]
        ])

    # TABLE
    table = Table(
        table_data,
        colWidths=[150, 150, 150]
    )

    table.setStyle(TableStyle([

        ('BACKGROUND', (0,0), (-1,0), colors.darkblue),

        ('TEXTCOLOR', (0,0), (-1,0), colors.white),

        ('GRID', (0,0), (-1,-1), 1, colors.black),

        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),

        ('BOTTOMPADDING', (0,0), (-1,0), 12),

        ('BACKGROUND', (0,1), (-1,-1), colors.beige),

        ('ALIGN', (0,0), (-1,-1), 'CENTER'),

        ('FONTSIZE', (0,0), (-1,-1), 12)

    ]))

    elements.append(table)

    elements.append(Spacer(1, 30))

    # SUMMARY
    summary = Paragraph(
        f"""
        <font size=18 color='green'>
        <b>Total Income:</b> Rs.{income}
        </font><br/><br/>

        <font size=18 color='red'>
        <b>Total Expense:</b> Rs.{expense}
        </font><br/><br/>

        <font size=20 color='blue'>
        <b>Balance:</b> Rs.{balance}
        </font>
        """,
        styles['BodyText']
    )

    elements.append(summary)

    doc.build(elements)

    return send_file(
        pdf_file,
        as_attachment=True
    )


# =========================
# RUN APP
# =========================

if __name__ == '__main__':
    app.run(debug=True)