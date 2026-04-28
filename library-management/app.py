from flask import Flask, render_template, redirect, request, session, flash
from models import db, User, Book, IssuedBook
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

def is_admin():
    return 'role' in session and session['role'] == 'admin'
app = Flask(__name__)
app.secret_key = "secret123"

@app.route('/users')
def users():
    if not is_admin():
        return redirect('/dashboard')

    users = User.query.all()
    return render_template('users.html', users=users)

@app.route('/delete_user/<int:id>')
def delete_user(id):
    if not is_admin():
        return redirect('/dashboard')

    user = User.query.get(id)
    db.session.delete(user)
    db.session.commit()
    
    flash("User deleted")
    return redirect('/users')

@app.route('/admin_issue', methods=['POST'])
def admin_issue():
    if not is_admin():
        return redirect('/dashboard')

    user_id = request.form['user_id']
    book_id = request.form['book_id']

    book = Book.query.get(book_id)

    if book.quantity > 0:
        book.quantity -= 1

        issue = IssuedBook(
            user_id=user_id,
            book_id=book_id
        )

        db.session.add(issue)
        db.session.commit()
        flash("Book issued to user")
    else:
        flash("Book not available")

    return redirect('/dashboard')

@app.route('/issued_books')
def issued_books():
    if not is_admin():
        return redirect('/dashboard')

    issues = IssuedBook.query.all()
    return render_template('issued.html', issues=issues)

# Database Config
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///library.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Create DB
with app.app_context():
    db.create_all()

# ---------------- AUTH ----------------

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email']).first()
        
        if user and check_password_hash(user.password, request.form['password']):
            session['user_id'] = user.id
            session['role'] = user.role
            return redirect('/dashboard')
        else:
            flash("Invalid credentials")
    
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        hashed = generate_password_hash(request.form['password'])
        
        user = User(
            name=request.form['name'],
            email=request.form['email'],
            password=hashed,
            role='user'
        )
        
        db.session.add(user)
        db.session.commit()
        flash("Registered successfully")
        return redirect('/')
    
    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ---------------- DASHBOARD ----------------

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/')
    
    books = Book.query.all()
    return render_template('dashboard.html', books=books)

# ---------------- BOOKS ----------------

@app.route('/books', methods=['GET', 'POST'])
def books():
    if session['role'] != 'admin':
        return redirect('/dashboard')

    if request.method == 'POST':
        book = Book(
            title=request.form['title'],
            author=request.form['author'],
            quantity=request.form['quantity']
        )
        db.session.add(book)
        db.session.commit()
        flash("Book added")

    books = Book.query.all()
    return render_template('books.html', books=books)

@app.route('/delete_book/<int:id>')
def delete_book(id):
    book = Book.query.get(id)
    db.session.delete(book)
    db.session.commit()
    flash("Book deleted")
    return redirect('/books')

# ---------------- ISSUE BOOK ----------------

@app.route('/issue/<int:book_id>')
def issue(book_id):
    book = Book.query.get(book_id)

    if book.quantity > 0:
        book.quantity -= 1

        issue = IssuedBook(
            user_id=session['user_id'],
            book_id=book_id
        )

        db.session.add(issue)
        db.session.commit()
        flash("Book issued")
    else:
        flash("Out of stock")

    return redirect('/dashboard')

# ---------------- RETURN BOOK ----------------

@app.route('/return/<int:id>')
def return_book(id):
    issue = IssuedBook.query.get(id)
    book = Book.query.get(issue.book_id)

    book.quantity += 1
    issue.return_date = datetime.utcnow()

    db.session.commit()
    flash("Book returned")
    return redirect('/dashboard')

# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)
