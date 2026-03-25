from flask import Flask, render_template, redirect, url_for, request, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta, time
import calendar

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todo.db'
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

class Activity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    activities = db.Column(db.Text, nullable=False)  # List of (slot, desc)
    checked = db.Column(db.Text, nullable=False, default='[]')  # List of bools

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if User.query.filter_by(username=username).first():
            flash('Username already exists!')
            return redirect(url_for('register'))
        hashed_pw = generate_password_hash(password)
        user = User(username=username, password=hashed_pw)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please login.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            return redirect(url_for('dashboard'))
        flash('Invalid credentials!')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))

def get_week_dates():
    today = datetime.now().date()
    start = today - timedelta(days=today.weekday())
    return [start + timedelta(days=i) for i in range(7)]

DEFAULT_SCHEDULE = [
    ("6-8", "Wakeup and physical activity"),
    ("8-9", "Ready to office"),
    ("9-19", "Office"),
    ("19-20", "Dinner"),
    ("20-21", "Walk and talk"),
    ("21-23", "Develop at least one application and push to GitHub")
]

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']
    week_dates = get_week_dates()
    activities = {}
    checked_status = {}
    now = datetime.now()
    user_has_activities = False
    for day in week_dates:
        act = Activity.query.filter_by(user_id=user_id, date=day).first()
        if act:
            user_has_activities = True
            activities[day] = eval(act.activities)
            checked_status[day] = eval(act.checked) if act.checked else [False]*len(activities[day])
        else:
            activities[day] = []
            checked_status[day] = []
    current_date = now.date()
    editable = now.time() >= time(22, 0)

    # Check if the current day is already submitted (all checkboxes checked or a flag)
    submitted_days = {}
    for day in week_dates:
        act = Activity.query.filter_by(user_id=user_id, date=day).first()
        if act:
            checks = eval(act.checked) if act.checked else [False]*len(activities[day])
            submitted_days[day] = all(checks)
        else:
            submitted_days[day] = False

    # Handle activity edit, checkbox update, and new user activity creation
    if request.method == 'POST':
        if 'add_activities' in request.form:
            # Save new user's activities for all week days
            slots = []
            i = 0
            while True:
                slot = request.form.get(f'slot_{i}')
                desc = request.form.get(f'desc_{i}')
                if slot and desc:
                    slots.append((slot, desc))
                    i += 1
                else:
                    break
            for day in week_dates:
                act = Activity(user_id=user_id, date=day, activities=str(slots), checked=str([False]*len(slots)))
                db.session.add(act)
            db.session.commit()
            flash('Activities saved!')
            return redirect(url_for('dashboard'))
        if 'update_check' in request.form:
            day_str = request.form['day']
            day = datetime.strptime(day_str, '%Y-%m-%d').date()
            act = Activity.query.filter_by(user_id=user_id, date=day).first()
            if not act:
                act = Activity(user_id=user_id, date=day, activities=str(DEFAULT_SCHEDULE), checked=str([False]*len(DEFAULT_SCHEDULE)))
                db.session.add(act)
            checks = []
            for i in range(len(activities[day])):
                checks.append(f'check_{i}' in request.form)
            act.checked = str(checks)
            db.session.commit()
            # If submit button pressed, mark as submitted (all checked or a flag)
            if 'submit_day' in request.form:
                submitted_days[day] = True
                flash('Day submitted!')
            else:
                flash('Progress updated!')
            return redirect(url_for('dashboard'))

    # Progress filter
    filter_start = request.args.get('filter_start')
    filter_end = request.args.get('filter_end')
    progress = None
    if filter_start and filter_end:
        try:
            start_date = datetime.strptime(filter_start, '%Y-%m-%d').date()
            end_date = datetime.strptime(filter_end, '%Y-%m-%d').date()
            acts = Activity.query.filter(Activity.user_id==user_id, Activity.date>=start_date, Activity.date<=end_date).all()
            total = 0
            done = 0
            for act in acts:
                acts_list = eval(act.activities)
                checks = eval(act.checked) if act.checked else [False]*len(acts_list)
                total += len(acts_list)
                done += sum(1 for c in checks if c)
            progress = int((done/total)*100) if total > 0 else 0
        except Exception:
            progress = None

    return render_template('dashboard.html', week_dates=week_dates, activities=activities, checked_status=checked_status, editable=editable, progress=progress, current_date=current_date, user_has_activities=user_has_activities)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
