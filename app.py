
import os
from datetime import datetime, timedelta, time, date
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

DATABASE_URL = os.getenv('DATABASE_URL') or 'sqlite:///local.db'
SECRET = os.getenv('FLASK_SECRET') or 'dev-secret'

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = SECRET

db = SQLAlchemy(app)
migrate = Migrate(app, db)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    first_name = db.Column(db.String(100))
    middle_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    title = db.Column(db.String(50))
    profession = db.Column(db.String(100))
    role = db.Column(db.String(20), default='Viewer')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    @property
    def full_name(self):
        parts = [self.first_name, self.middle_name, self.last_name]
        return ' '.join([p for p in parts if p])

class WorkSchedule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    is_extended = db.Column(db.Boolean, default=False)

class DoctorUnavailability(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)
    is_indefinite = db.Column(db.Boolean, default=False)
    reason = db.Column(db.String(200))

class AdmittedPatient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    phone = db.Column(db.String(50))
    date_admitted = db.Column(db.Date, default=date.today)
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(10))
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    opd_patient_name = db.Column(db.String(200))
    opd_phone = db.Column(db.String(50))
    ipd_patient_id = db.Column(db.Integer, db.ForeignKey('admitted_patient.id'))
    start = db.Column(db.DateTime, nullable=False)
    end = db.Column(db.DateTime, nullable=False)
    notes = db.Column(db.String(300))
    is_recurring = db.Column(db.Boolean, default=False)
    recurrence = db.Column(db.String(200))

from flask import Markup

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def seed_data():
    if User.query.filter_by(username='eyosi@gize').first():
        return
    admin = User(username='eyosi@gize', first_name='Eyosi', last_name='Admin', profession='Administrator', role='Admin')
    admin.set_password('Admin@123')
    db.session.add(admin)
    d1 = User(username='jdoe@gize', first_name='John', last_name='Doe', profession='Psychiatrist', role='Editor'); d1.set_password('Doctor@123')
    d2 = User(username='msmith@gize', first_name='Mary', last_name='Smith', profession='Clinical Psychologist', role='Editor'); d2.set_password('Doctor@123')
    d3 = User(username='rresident@gize', first_name='Res', last_name='Ident', profession='Resident', role='Editor'); d3.set_password('Doctor@123')
    db.session.add_all([d1,d2,d3]); db.session.commit()
    p1 = AdmittedPatient(first_name='Patient', last_name='One', phone='0911000001', date_admitted=date.today()-timedelta(days=2))
    p2 = AdmittedPatient(first_name='Patient', last_name='Two', phone='0911000002', date_admitted=date.today()-timedelta(days=1))
    db.session.add_all([p1,p2]); db.session.commit()
    for dow in [0,1,2,3,4,5]:
        db.session.add(WorkSchedule(doctor_id=d1.id, day_of_week=dow, start_time=time(8,0), end_time=time(17,0)))
    db.session.add(WorkSchedule(doctor_id=d2.id, day_of_week=1, start_time=time(10,0), end_time=time(15,0)))
    db.session.add(WorkSchedule(doctor_id=d2.id, day_of_week=3, start_time=time(10,0), end_time=time(15,0)))
    db.session.add(WorkSchedule(doctor_id=d3.id, day_of_week=0, start_time=time(12,0), end_time=time(18,0)))
    db.session.add(WorkSchedule(doctor_id=d3.id, day_of_week=2, start_time=time(8,0), end_time=time(12,0)))
    db.session.commit()
    db.session.add(DoctorUnavailability(doctor_id=d1.id, start_date=date.today()+timedelta(days=7), end_date=date.today()+timedelta(days=10), reason='Conference'))
    db.session.commit()
    schedules = WorkSchedule.query.all()
    today = date.today()
    slots = []
    for d in range(0,14):
        day = today + timedelta(days=d)
        dow = day.weekday()
        for ws in schedules:
            if ws.day_of_week != dow: continue
            ua = DoctorUnavailability.query.filter(DoctorUnavailability.doctor_id==ws.doctor_id, DoctorUnavailability.start_date <= day).filter((DoctorUnavailability.end_date==None)|(DoctorUnavailability.end_date>=day)).first()
            if ua: continue
            start_dt = datetime.combine(day, ws.start_time)
            end_limit = datetime.combine(day, ws.end_time)
            cur = start_dt
            while cur + timedelta(hours=1) <= end_limit:
                slots.append(Appointment(type='OPD', doctor_id=ws.doctor_id, start=cur, end=cur+timedelta(hours=1), notes='SEED_SLOT'))
                cur += timedelta(hours=1)
            cur = start_dt
            while cur + timedelta(minutes=30) <= end_limit:
                slots.append(Appointment(type='IPD', doctor_id=ws.doctor_id, start=cur, end=cur+timedelta(minutes=30), notes='SEED_SLOT'))
                cur += timedelta(minutes=30)
    if slots: db.session.add_all(slots)
    db.session.commit()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid credentials','danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=current_user)

@app.route('/doctors/<int:doctor_id>')
@login_required
def doctor_detail(doctor_id):
    return render_template('doctor_detail.html', doctor_id=doctor_id)

@app.route('/patients')
@login_required
def patients():
    return render_template('patients.html')

@app.route('/api/appointments/available')
@login_required
def api_available():
    doctor_id = request.args.get('doctorId', type=int)
    date_str = request.args.get('date')
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d').date()
    except:
        return jsonify([])
    slots = Appointment.query.filter(Appointment.doctor_id==doctor_id, db.func.date(Appointment.start)==dt, Appointment.notes=='SEED_SLOT').all()
    booked_ids = [a.id for a in Appointment.query.filter(Appointment.doctor_id==doctor_id, db.func.date(Appointment.start)==dt, db.or_(Appointment.opd_patient_name != None, Appointment.ipd_patient_id != None)).all()]
    out = []
    for s in slots:
        if s.id in booked_ids: continue
        out.append({'id': s.id, 'start': s.start.isoformat(), 'end': s.end.isoformat(), 'type': s.type})
    return jsonify(out)

@app.route('/api/appointments/book', methods=['POST'])
@login_required
def api_book():
    data = request.json
    slot_id = data.get('id')
    slot = Appointment.query.get(slot_id)
    if not slot: return jsonify({'error':'slot not found'}), 404
    overlapping = Appointment.query.filter(Appointment.doctor_id==slot.doctor_id, Appointment.id!=slot.id, Appointment.start < slot.end, slot.start < Appointment.end, db.or_(Appointment.opd_patient_name != None, Appointment.ipd_patient_id != None)).first()
    if overlapping:
        return jsonify({'error':'doctor has conflict'}), 400
    slot.opd_patient_name = data.get('opd_patient_name')
    slot.opd_phone = data.get('opd_phone')
    slot.ipd_patient_id = data.get('ipd_patient_id')
    slot.notes = data.get('notes')
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/appointments/search')
@login_required
def api_search():
    term = request.args.get('term','').strip()
    if not term: return jsonify([])
    q = Appointment.query.filter(db.or_(Appointment.opd_patient_name.ilike(f'%{term}%'), Appointment.opd_phone.ilike(f'%{term}%'))).all()
    out = [{'id':a.id, 'patient': a.opd_patient_name, 'phone':a.opd_phone, 'start':a.start.isoformat(), 'end':a.end.isoformat(), 'doctor_id':a.doctor_id} for a in q]
    return jsonify(out)

@app.route('/api/appointments/today')
@login_required
def api_today():
    doctor = request.args.get('doctorId', type=int)
    today = date.today()
    q = Appointment.query.filter(db.func.date(Appointment.start)==today)
    if doctor: q = q.filter(Appointment.doctor_id==doctor)
    res = [{'id':a.id,'type':a.type,'start':a.start.isoformat(),'end':a.end.isoformat(),'opd_patient_name':a.opd_patient_name,'ipd_patient_id':a.ipd_patient_id,'doctor_id':a.doctor_id} for a in q.all()]
    return jsonify(res)

@app.before_first_request
def create_and_seed():
    db.create_all()
    seed_data()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
