from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash

db = SQLAlchemy()

def init_db():
    db.create_all()
    #Check if an admin exists, if not, create a default admin
    admin = Administrator.query.first()
    if not admin:
        default_admin = Administrator(
            name='Admin',
            username='admin',
            password=generate_password_hash('admin123')
        )
        db.session.add(default_admin)
        db.session.commit()
    # Add default departments if none exist
    departments = Department.query.all()
    if not departments:
        dept1 = Department(name='Cardiology')
        dept2 = Department(name='Neurology')
        dept3 = Department(name='Pediatrics')
        db.session.add_all([dept1, dept2, dept3])
        db.session.commit()
    # Add sample rooms if none exist
    rooms = Room.query.all()
    if not rooms:
        room1 = Room(room_type='ICU', room_number='101', bed_number='1')
        room2 = Room(room_type='Operation Theater', room_number='201', bed_number='1')
        room3 = Room(room_type='Regular', room_number='301', bed_number='1')
        db.session.add_all([room1, room2, room3])
        db.session.commit()
    # Add sample nurses if none exist
    nurses = Nurse.query.all()
    if not nurses:
        nurse1 = Nurse(name='Nurse Joy', age=30, gender='Female', contact_number='555-1234', assigned_room_id=1)
        nurse2 = Nurse(name='Nurse Alex', age=28, gender='Male', contact_number='555-5678', assigned_room_id=2)
        db.session.add_all([nurse1, nurse2])
        db.session.commit()

class Patient(db.Model):
    __tablename__ = 'patients'
    patient_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))
    address = db.Column(db.String(200))
    contact_number = db.Column(db.String(20))
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    assigned_doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.doctor_id'))
    assigned_doctor = db.relationship('Doctor', backref='assigned_patients')
    consulting_doctor = db.relationship('Doctor', backref='consulting_patients')
    treatment_records = db.relationship('TreatmentRecord', backref='patient', lazy=True)
    medications = db.relationship('PatientMedication', backref='patient', lazy=True)
    test_results = db.relationship('TestResult', backref='patient', lazy=True)
    room = db.relationship('Room', back_populates='patient', uselist=False)

class Doctor(db.Model):
    __tablename__ = 'doctors'
    doctor_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))
    address = db.Column(db.String(200))
    contact_number = db.Column(db.String(20))
    department_id = db.Column(db.Integer, db.ForeignKey('departments.department_id'), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    verified = db.Column(db.Boolean, default=False)
    available = db.Column(db.Boolean, default=True)
    treatment_records = db.relationship('TreatmentRecord', backref='doctor', lazy=True)
    department = db.relationship('Department', back_populates='doctors')

class Department(db.Model):
    __tablename__ = 'departments'
    department_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    doctors = db.relationship('Doctor', back_populates='department', lazy=True)

class TreatmentRecord(db.Model):
    __tablename__ = 'treatment_records'
    record_id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.patient_id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.doctor_id'), nullable=False)
    treatment_details = db.Column(db.Text)
    date = db.Column(db.String(20), nullable=False)

class Medication(db.Model):
    __tablename__ = 'medications'
    medication_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    dosage = db.Column(db.String(100), nullable=False)
    patient_medications = db.relationship('PatientMedication', backref='medication', lazy=True)

class PatientMedication(db.Model):
    __tablename__ = 'patient_medications'
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.patient_id'), nullable=False)
    medication_id = db.Column(db.Integer, db.ForeignKey('medications.medication_id'), nullable=False)
    start_date = db.Column(db.String(20), nullable=False)
    end_date = db.Column(db.String(20))

class TestResult(db.Model):
    __tablename__ = 'test_results'
    test_id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.patient_id'), nullable=False)
    test_name = db.Column(db.String(100), nullable=False)
    result = db.Column(db.Text, nullable=False)
    date = db.Column(db.String(20), nullable=False)

class Room(db.Model):
    __tablename__ = 'rooms'
    room_id = db.Column(db.Integer, primary_key=True)
    room_type = db.Column(db.String(50), nullable=False)
    room_number = db.Column(db.String(20), nullable=False)
    bed_number = db.Column(db.String(20), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.patient_id'))
    patient = db.relationship('Patient', back_populates='room', uselist=False)
    nurses = db.relationship('Nurse', back_populates='room', lazy=True)

class Nurse(db.Model):
    __tablename__ = 'nurses'
    nurse_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))
    contact_number = db.Column(db.String(20))
    assigned_room_id = db.Column(db.Integer, db.ForeignKey('rooms.room_id'))
    room = db.relationship('Room', back_populates='nurses')

class Administrator(db.Model):
    __tablename__ = 'administrators'
    admin_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
