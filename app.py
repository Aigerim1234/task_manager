from flask import Flask, render_template, redirect, request, url_for, send_file
from models import db, User, Task, Category
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'

db.init_app(app)

with app.app_context():
    db.create_all()

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = generate_password_hash(request.form['password'])
        user = User(username=username, password=password)
        db.session.add(user)
        db.session.commit()
        return redirect('/login')
    return render_template('register.html')

# ---------------- LOGIN ----------------
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password, request.form['password']):
            login_user(user)
            return redirect('/dashboard')
    return render_template('login.html')

# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
@login_required
def dashboard():
    category_filter = request.args.get('category', type=int)
    if category_filter:
        tasks = Task.query.filter_by(user_id=current_user.id, category_id=category_filter).all()
    else:
        tasks = Task.query.filter_by(user_id=current_user.id).all()
    categories = Category.query.filter_by(user_id=current_user.id).all()
    return render_template('dashboard.html', tasks=tasks, categories=categories)

# ---------------- ADD TASK ----------------
@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_task():
    categories = Category.query.filter_by(user_id=current_user.id).all()
    if request.method == 'POST':
        title = request.form['title']
        category_id = request.form.get('category', type=int)
        priority = request.form['priority']
        due_date = datetime.strptime(request.form['due_date'], "%Y-%m-%d").date()
        task = Task(title=title, category_id=category_id, priority=priority, due_date=due_date, user_id=current_user.id)
        db.session.add(task)
        db.session.commit()
        return redirect('/dashboard')
    return render_template('add_task.html', categories=categories)

# ---------------- DELETE TASK ----------------
@app.route('/delete/<int:id>')
@login_required
def delete(id):
    task = Task.query.get(id)
    if task.user_id == current_user.id:
        db.session.delete(task)
        db.session.commit()
    return redirect('/dashboard')

# ---------------- EXPORT ----------------
@app.route('/export')
@login_required
def export():
    tasks = Task.query.filter_by(user_id=current_user.id).all()
    data = []
    for t in tasks:
        data.append({
            'Title': t.title,
            'Category': t.category.name if t.category else '',
            'Priority': t.priority,
            'Due Date': t.due_date
        })
    df = pd.DataFrame(data)
    file = 'tasks.xlsx'
    df.to_excel(file, index=False)
    return send_file(file, as_attachment=True)

# ---------------- LOGOUT ----------------
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/login')

# ---------------- ADD CATEGORY ----------------
@app.route('/add_category', methods=['POST'])
@login_required
def add_category():
    name = request.form['name']
    category = Category(name=name, user_id=current_user.id)
    db.session.add(category)
    db.session.commit()
    return redirect('/dashboard')

if __name__ == '__main__':
    app.run(host="127.0.0.1", port=5000, debug=True)

