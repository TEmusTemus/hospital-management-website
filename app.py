from flask import Flask, render_template, redirect, url_for, flash, request, session
from models import (
    db,
    init_db,
    Patient,
    Doctor,
    Administrator,
    Department,
    TreatmentRecord,
    TestResult,
    PatientMedication,
    Medication,
    Room,
    Nurse
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'TahaAwabTemus'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Create the database if it doesn't exist
with app.app_context():
    init_db()

@app.route('/')
def index():
    return render_template('index.html')

# Patient registration
@app.route('/register_patient', methods=['GET', 'POST'])
def register_patient():
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        address = request.form['address']
        contact_number = request.form['contact_number']
        username = request.form['username']
        password = generate_password_hash(request.form['password'])

        # Check if username already exists
        existing_user = Patient.query.filter_by(username=username).first()
        if existing_user:
            flash('Username already exists. Please choose a different one.')
            return redirect(url_for('register_patient'))

        new_patient = Patient(
            name=name,
            age=age,
            gender=gender,
            address=address,
            contact_number=contact_number,
            username=username,
            password=password
        )
        db.session.add(new_patient)
        db.session.commit()
        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))
    return render_template('register_patient.html')

# Route for doctor to set availability
@app.route('/set_availability', methods=['GET', 'POST'])
def set_availability():
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Please log in as doctor to access this page.')
        return redirect(url_for('login'))
    doctor = Doctor.query.get(session['user_id'])
    if request.method == 'POST':
        availability = request.form['availability']  # 'available' or 'unavailable'
        doctor.available = (availability == 'available')
        db.session.commit()
        flash('Availability status updated.')
        return redirect(url_for('doctor_dashboard'))
    return render_template('set_availability.html', doctor=doctor)

# Route for patient to choose department
@app.route('/choose_department', methods=['GET', 'POST'])
def choose_department():
    if 'user_type' not in session or session['user_type'] != 'patient':
        flash('Please log in as patient to access this page.')
        return redirect(url_for('login'))
    if request.method == 'POST':
        department_id = request.form['department_id']
        return redirect(url_for('choose_doctor', department_id=department_id))
    departments = Department.query.all()
    return render_template('choose_department.html', departments=departments)

# Route for patient to choose doctor
@app.route('/choose_doctor/<int:department_id>', methods=['GET', 'POST'])
def choose_doctor(department_id):
    if 'user_type' not in session or session['user_type'] != 'patient':
        flash('Please log in as patient to access this page.')
        return redirect(url_for('login'))
    patient = Patient.query.get(session['user_id'])
    department = Department.query.get(department_id)
    if not department:
        flash('Department not found.')
        return redirect(url_for('choose_department'))
    available_doctors = Doctor.query.filter_by(department_id=department_id, verified=True, available=True).all()
    if not available_doctors:
        flash('No doctors available in this department at the moment.')
        return redirect(url_for('choose_department'))
    if request.method == 'POST':
        doctor_id = request.form['doctor_id']
        doctor = Doctor.query.get(doctor_id)
        if not doctor or doctor.department_id != department_id or not doctor.available or not doctor.verified:
            flash('Invalid doctor selection.')
            return redirect(url_for('choose_doctor', department_id=department_id))
        # Assign doctor to patient
        patient.assigned_doctor_id = doctor_id
        db.session.commit()
        flash(f'Doctor {doctor.name} has been assigned to you.')
        return redirect(url_for('patient_dashboard'))
    return render_template('choose_doctor.html', department=department, doctors=available_doctors)

# Add treatment record
@app.route('/add_treatment_record/<int:patient_id>', methods=['GET', 'POST'])
def add_treatment_record(patient_id):
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Please log in as doctor to access this page.')
        return redirect(url_for('login'))
    doctor = Doctor.query.get(session['user_id'])
    patient = Patient.query.get(patient_id)
    if not patient:
        flash('Patient not found.')
        return redirect(url_for('doctor_dashboard'))
    if request.method == 'POST':
        treatment_details = request.form['treatment_details']
        date = datetime.now().strftime('%Y-%m-%d')
        new_record = TreatmentRecord(
            patient_id=patient_id,
            doctor_id=doctor.doctor_id,
            treatment_details=treatment_details,
            date=date
        )
        db.session.add(new_record)
        db.session.commit()
        flash('Treatment record added successfully.')
        return redirect(url_for('view_treatment_records', patient_id=patient_id))
    return render_template('add_treatment_record.html', patient=patient)

# View treatment records
@app.route('/view_treatment_records/<int:patient_id>')
def view_treatment_records(patient_id):
    if 'user_type' not in session or session['user_type'] not in ['doctor', 'administrator']:
        flash('Access denied.')
        return redirect(url_for('login'))
    patient = Patient.query.get(patient_id)
    if not patient:
        flash('Patient not found.')
        return redirect(url_for('doctor_dashboard'))
    treatment_records = TreatmentRecord.query.filter_by(patient_id=patient_id).all()
    return render_template('view_treatment_records.html', patient=patient, treatment_records=treatment_records)

# View patient details
@app.route('/patient_details/<int:patient_id>')
def patient_details(patient_id):
    if 'user_type' not in session or session['user_type'] not in ['doctor', 'administrator']:
        flash('Access denied.')
        return redirect(url_for('login'))

    patient = Patient.query.get(patient_id)
    if not patient:
        flash('Patient not found.')
        if session['user_type'] == 'administrator':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('doctor_dashboard'))

    medications = PatientMedication.query.filter_by(patient_id=patient_id).all()
    test_results = TestResult.query.filter_by(patient_id=patient_id).all()
    room = Room.query.filter_by(patient_id=patient_id).first()
    nurses = []
    if room:
        nurses = Nurse.query.filter_by(assigned_room_id=room.room_id).all()

    return render_template(
        'patient_details.html',
        patient=patient,
        medications=medications,
        test_results=test_results,
        room=room,
        nurses=nurses
    )

# Assign room to patient
@app.route('/assign_room/<int:patient_id>', methods=['GET', 'POST'])
def assign_room(patient_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    patient = Patient.query.get(patient_id)
    if not patient:
        flash('Patient not found.')
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        room_id = request.form['room_id']
        room = Room.query.get(room_id)
        if room:
            room.patient_id = patient_id
            db.session.commit()
            flash('Room assigned to patient.')
        else:
            flash('Room not found.')
        return redirect(url_for('patient_details', patient_id=patient_id))
    # Get available rooms
    rooms = Room.query.filter(Room.patient_id == None).all()
    return render_template('assign_room.html', patient=patient, rooms=rooms)

# View patients assigned to doctor
@app.route('/doctor_patients')
def doctor_patients():
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Access denied.')
        return redirect(url_for('login'))
    doctor = Doctor.query.get(session['user_id'])
    # Get patients assigned to the doctor
    patients = Patient.query.filter_by(assigned_doctor_id=doctor.doctor_id).all()
    return render_template('doctor_patients.html', doctor=doctor, patients=patients)

# Add medication to patient
@app.route('/add_medication/<int:patient_id>', methods=['GET', 'POST'])
def add_medication(patient_id):
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Access denied.')
        return redirect(url_for('login'))
    patient = Patient.query.get(patient_id)
    if not patient:
        flash('Patient not found.')
        return redirect(url_for('doctor_dashboard'))
    if request.method == 'POST':
        medication_name = request.form['medication_name']
        dosage = request.form['dosage']
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        # Check if medication exists
        medication = Medication.query.filter_by(name=medication_name, dosage=dosage).first()
        if not medication:
            medication = Medication(name=medication_name, dosage=dosage)
            db.session.add(medication)
            db.session.commit()
        patient_medication = PatientMedication(
            patient_id=patient_id,
            medication_id=medication.medication_id,
            start_date=start_date,
            end_date=end_date
        )
        db.session.add(patient_medication)
        db.session.commit()
        flash('Medication added to patient.')
        return redirect(url_for('patient_details', patient_id=patient_id))
    return render_template('add_medication.html', patient=patient)

# Add test result to patient
@app.route('/add_test_result/<int:patient_id>', methods=['GET', 'POST'])
def add_test_result(patient_id):
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Access denied.')
        return redirect(url_for('login'))
    patient = Patient.query.get(patient_id)
    if not patient:
        flash('Patient not found.')
        return redirect(url_for('doctor_dashboard'))
    if request.method == 'POST':
        test_name = request.form['test_name']
        result = request.form['result']
        date = request.form['date']
        test_result = TestResult(
            patient_id=patient_id,
            test_name=test_name,
            result=result,
            date=date
        )
        db.session.add(test_result)
        db.session.commit()
        flash('Test result added to patient.')
        return redirect(url_for('patient_details', patient_id=patient_id))
    return render_template('add_test_result.html', patient=patient)

# Doctor registration
@app.route('/register_doctor', methods=['GET', 'POST'])
def register_doctor():
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        address = request.form['address']
        contact_number = request.form['contact_number']
        department_id = request.form['department_id']
        username = request.form['username']
        password = generate_password_hash(request.form['password'])

        # Check if username already exists
        existing_user = Doctor.query.filter_by(username=username).first()
        if existing_user:
            flash('Username already exists. Please choose a different one.')
            return redirect(url_for('register_doctor'))

        new_doctor = Doctor(
            name=name,
            age=age,
            gender=gender,
            address=address,
            contact_number=contact_number,
            department_id=department_id,
            username=username,
            password=password,
            verified=False
        )
        db.session.add(new_doctor)
        db.session.commit()
        flash('Registration successful! Please wait for admin verification.')
        return redirect(url_for('login'))
    # Get list of departments for the form
    departments = Department.query.all()
    return render_template('register_doctor.html', departments=departments)

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # First, check if user is an administrator
        user = Administrator.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_type'] = 'administrator'
            session['user_id'] = user.admin_id  # Use admin_id instead of id
            flash('Logged in successfully as administrator.')
            return redirect(url_for('admin_dashboard'))

        # Then check if user is a doctor
        user = Doctor.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            if not user.verified:
                flash('Your account is not yet verified by the administrator.')
                return redirect(url_for('login'))
            session['user_type'] = 'doctor'
            session['user_id'] = user.doctor_id
            flash('Logged in successfully as doctor.')
            return redirect(url_for('doctor_dashboard'))

        # Then check if user is a patient
        user = Patient.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_type'] = 'patient'
            session['user_id'] = user.patient_id
            flash('Logged in successfully as patient.')
            return redirect(url_for('patient_dashboard'))

        flash('Invalid username or password.')
        return redirect(url_for('login'))
    return render_template('login.html')

# Patient dashboard
@app.route('/patient_dashboard')
def patient_dashboard():
    if 'user_type' not in session or session['user_type'] != 'patient':
        flash('Please log in as patient to access this page.')
        return redirect(url_for('login'))
    patient = Patient.query.get(session['user_id'])
    return render_template('patient_dashboard.html', patient=patient)

# Doctor dashboard
@app.route('/doctor_dashboard')
def doctor_dashboard():
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Please log in as doctor to access this page.', 'danger')
        return redirect(url_for('login'))

    doctor_id = session['user_id']
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        flash('Doctor not found.', 'danger')
        return redirect(url_for('login'))

    # Fetch patients assigned to this doctor
    patients = Patient.query.filter_by(assigned_doctor_id=doctor_id).all()

    return render_template('doctor_dashboard.html', doctor=doctor, patients=patients)

# Assign a patient to a doctor
def assign_doctor_to_patient(patient_id, doctor_id):
    patient = Patient.query.get(patient_id)
    doctor = Doctor.query.get(doctor_id)
    if patient and doctor:
        patient.assigned_doctor_id = doctor_id
        db.session.commit()
        flash(f'Patient {patient.name} has been assigned to Dr. {doctor.name}.', 'success')
    else:
        flash('Patient or Doctor not found.', 'danger')

# Admin dashboard
@app.route('/admin_dashboard')
def admin_dashboard():
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Please log in as administrator to access this page.', 'danger')
        return redirect(url_for('login'))

    unverified_doctors = Doctor.query.filter_by(verified=False).all()
    verified_doctors = Doctor.query.filter_by(verified=True).all()
    patients = Patient.query.all()
    rooms = Room.query.all()
    departments = Department.query.all()
    nurses = Nurse.query.all()

    return render_template(
        'admin_dashboard.html',
        unverified_doctors=unverified_doctors,
        verified_doctors=verified_doctors,
        patients=patients,
        rooms=rooms,
        departments=departments,
        nurses=nurses
    )

@app.route('/create_department', methods=['GET', 'POST'])
def create_department():
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        # Check if department already exists
        if Department.query.filter_by(name=name).first():
            flash('Department already exists.')
            return redirect(url_for('create_department'))
        new_department = Department(name=name)
        db.session.add(new_department)
        db.session.commit()
        flash('Department created successfully.')
        return redirect(url_for('admin_dashboard'))
    return render_template('create_department.html')

@app.route('/edit_department/<int:department_id>', methods=['GET', 'POST'])
def edit_department(department_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    department = Department.query.get(department_id)
    if not department:
        flash('Department not found.')
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        department.name = request.form['name']
        db.session.commit()
        flash('Department updated successfully.')
        return redirect(url_for('admin_dashboard'))
    return render_template('edit_department.html', department=department)

@app.route('/delete_department/<int:department_id>', methods=['POST'])
def delete_department(department_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    department = Department.query.get(department_id)
    if department:
        if department.doctors:
            flash('Cannot delete department with assigned doctors. Reassign or delete doctors first.')
            return redirect(url_for('admin_dashboard'))
        db.session.delete(department)
        db.session.commit()
        flash('Department deleted.')
    else:
        flash('Department not found.')
    return redirect(url_for('admin_dashboard'))

@app.route('/create_nurse', methods=['GET', 'POST'])
def create_nurse():
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        contact_number = request.form['contact_number']
        assigned_room_id = request.form['assigned_room_id'] or None
        new_nurse = Nurse(
            name=name,
            age=age,
            gender=gender,
            contact_number=contact_number,
            assigned_room_id=assigned_room_id
        )
        db.session.add(new_nurse)
        db.session.commit()
        flash('Nurse added successfully.')
        return redirect(url_for('admin_dashboard'))
    rooms = Room.query.all()
    return render_template('create_nurse.html', rooms=rooms)

@app.route('/edit_nurse/<int:nurse_id>', methods=['GET', 'POST'])
def edit_nurse(nurse_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    nurse = Nurse.query.get(nurse_id)
    if not nurse:
        flash('Nurse not found.')
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        nurse.name = request.form['name']
        nurse.age = request.form['age']
        nurse.gender = request.form['gender']
        nurse.contact_number = request.form['contact_number']
        nurse.assigned_room_id = request.form['assigned_room_id'] or None
        db.session.commit()
        flash('Nurse information updated.')
        return redirect(url_for('admin_dashboard'))
    rooms = Room.query.all()
    return render_template('edit_nurse.html', nurse=nurse, rooms=rooms)

@app.route('/delete_nurse/<int:nurse_id>', methods=['POST'])
def delete_nurse(nurse_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    nurse = Nurse.query.get(nurse_id)
    if nurse:
        db.session.delete(nurse)
        db.session.commit()
        flash('Nurse deleted.')
    else:
        flash('Nurse not found.')
    return redirect(url_for('admin_dashboard'))

# Edit treatment record
@app.route('/edit_treatment_record/<int:record_id>', methods=['GET', 'POST'])
def edit_treatment_record(record_id):
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Access denied.')
        return redirect(url_for('login'))
    record = TreatmentRecord.query.get(record_id)
    if not record:
        flash('Treatment record not found.')
        return redirect(url_for('doctor_dashboard'))
    if request.method == 'POST':
        record.treatment_details = request.form['treatment_details']
        db.session.commit()
        flash('Treatment record updated.')
        return redirect(url_for('view_treatment_records', patient_id=record.patient_id))
    return render_template('edit_treatment_record.html', record=record)

# Edit patient medication
@app.route('/edit_medication/<int:patient_medication_id>', methods=['GET', 'POST'])
def edit_medication(patient_medication_id):
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Access denied.')
        return redirect(url_for('login'))
    patient_medication = PatientMedication.query.get(patient_medication_id)
    if not patient_medication:
        flash('Patient medication not found.')
        return redirect(url_for('doctor_dashboard'))
    if request.method == 'POST':
        medication_name = request.form['medication_name']
        dosage = request.form['dosage']
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        # Update medication if necessary
        medication = Medication.query.filter_by(name=medication_name, dosage=dosage).first()
        if not medication:
            medication = Medication(name=medication_name, dosage=dosage)
            db.session.add(medication)
            db.session.commit()
        patient_medication.medication_id = medication.medication_id
        patient_medication.start_date = start_date
        patient_medication.end_date = end_date
        db.session.commit()
        flash('Medication updated.')
        return redirect(url_for('patient_details', patient_id=patient_medication.patient_id))
    return render_template('edit_medication.html', patient_medication=patient_medication)

# Edit patient details
@app.route('/edit_patient_details/<int:patient_id>', methods=['GET', 'POST'])
def edit_patient_details(patient_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    patient = Patient.query.get(patient_id)
    if not patient:
        flash('Patient not found.')
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        patient.name = request.form['name']
        patient.age = request.form['age']
        patient.gender = request.form['gender']
        patient.address = request.form['address']
        patient.contact_number = request.form['contact_number']
        db.session.commit()
        flash('Patient details updated.')
        return redirect(url_for('patient_details', patient_id=patient_id))
    return render_template('edit_patient_details.html', patient=patient)

# Edit test result
@app.route('/edit_test_result/<int:test_id>', methods=['GET', 'POST'])
def edit_test_result(test_id):
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Access denied.')
        return redirect(url_for('login'))
    test_result = TestResult.query.get(test_id)
    if not test_result:
        flash('Test result not found.')
        return redirect(url_for('doctor_dashboard'))
    if request.method == 'POST':
        test_result.test_name = request.form['test_name']
        test_result.result = request.form['result']
        test_result.date = request.form['date']
        db.session.commit()
        flash('Test result updated.')
        return redirect(url_for('patient_details', patient_id=test_result.patient_id))
    return render_template('edit_test_result.html', test_result=test_result)

# Edit room assignment
@app.route('/edit_room_assignment/<int:patient_id>', methods=['GET', 'POST'])
def edit_room_assignment(patient_id):
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Access denied.')
        return redirect(url_for('login'))

    patient = Patient.query.get(patient_id)
    if not patient:
        flash('Patient not found.')
        return redirect(url_for('doctor_dashboard'))

    if request.method == 'POST':
        new_room_id = request.form['room_id']
        new_room = Room.query.get(new_room_id)
        if not new_room:
            flash('Selected room not found.')
            return redirect(url_for('edit_room_assignment', patient_id=patient_id))

        # Unassign patient from the current room (if any)
        if patient.room:
            old_room = patient.room
            old_room.patient_id = None

        # Unassign any patient currently assigned to the new room
        if new_room.patient_id and new_room.patient_id != patient.patient_id:
            flash('Room is already occupied by another patient.')
            return redirect(url_for('edit_room_assignment', patient_id=patient_id))

        # Assign patient to the new room
        new_room.patient_id = patient_id

        db.session.commit()
        flash('Room assignment updated.')
        return redirect(url_for('patient_details', patient_id=patient_id))

    # Get all rooms (including currently assigned room)
    rooms = Room.query.all()
    return render_template('edit_room_assignment.html', patient=patient, rooms=rooms)

# Create a new room
@app.route('/create_room', methods=['GET', 'POST'])
def create_room():
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    if request.method == 'POST':
        room_type = request.form['room_type']
        room_number = request.form['room_number']
        bed_number = request.form['bed_number']
        new_room = Room(
            room_type=room_type,
            room_number=room_number,
            bed_number=bed_number
        )
        db.session.add(new_room)
        db.session.commit()
        flash('Room created successfully.')
        return redirect(url_for('admin_dashboard'))
    return render_template('create_room.html')

# Edit doctor
@app.route('/edit_doctor/<int:doctor_id>', methods=['GET', 'POST'])
def edit_doctor(doctor_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))

    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        flash('Doctor not found.', 'danger')
        return redirect(url_for('admin_dashboard'))

    departments = Department.query.all()

    if request.method == 'POST':
        doctor.name = request.form['name']
        doctor.age = request.form['age']
        doctor.gender = request.form['gender']
        doctor.address = request.form['address']
        doctor.contact_number = request.form['contact_number']
        doctor.department_id = request.form['department_id']
        db.session.commit()
        flash(f'Doctor {doctor.name} has been updated.', 'success')
        return redirect(url_for('admin_dashboard'))

    return render_template('edit_doctor.html', doctor=doctor, departments=departments)

# Delete doctor
@app.route('/delete_doctor/<int:doctor_id>', methods=['POST'])
def delete_doctor(doctor_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))

    doctor = Doctor.query.get(doctor_id)
    if doctor:
        db.session.delete(doctor)
        db.session.commit()
        flash(f'Doctor {doctor.name} has been deleted.', 'success')
    else:
        flash('Doctor not found.', 'danger')
    return redirect(url_for('admin_dashboard'))

# Edit patient
@app.route('/edit_patient/<int:patient_id>', methods=['GET', 'POST'])
def edit_patient(patient_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    patient = Patient.query.get(patient_id)
    if not patient:
        flash('Patient not found.')
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        patient.name = request.form['name']
        patient.age = request.form['age']
        patient.gender = request.form['gender']
        patient.address = request.form['address']
        patient.contact_number = request.form['contact_number']
        db.session.commit()
        flash('Patient information updated.')
        return redirect(url_for('admin_dashboard'))
    return render_template('edit_patient.html', patient=patient)

# Delete patient
@app.route('/delete_patient/<int:patient_id>', methods=['POST'])
def delete_patient(patient_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    patient = Patient.query.get(patient_id)
    if patient:
        db.session.delete(patient)
        db.session.commit()
        flash('Patient deleted.')
    else:
        flash('Patient not found.')
    return redirect(url_for('admin_dashboard'))

# Edit room
@app.route('/edit_room/<int:room_id>', methods=['GET', 'POST'])
def edit_room(room_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    room = Room.query.get(room_id)
    if not room:
        flash('Room not found.')
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        room.room_type = request.form['room_type']
        room.room_number = request.form['room_number']
        room.bed_number = request.form['bed_number']
        db.session.commit()
        flash('Room information updated.')
        return redirect(url_for('admin_dashboard'))
    return render_template('edit_room.html', room=room)

# Delete room
@app.route('/delete_room/<int:room_id>', methods=['POST'])
def delete_room(room_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.')
        return redirect(url_for('login'))
    room = Room.query.get(room_id)
    if room:
        db.session.delete(room)
        db.session.commit()
        flash('Room deleted.')
    else:
        flash('Room not found.')
    return redirect(url_for('admin_dashboard'))

# Verify doctor
@app.route('/verify_doctor/<int:doctor_id>', methods=['POST'])
def verify_doctor(doctor_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))

    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        flash('Doctor not found.', 'danger')
        return redirect(url_for('admin_dashboard'))

    doctor.verified = True
    db.session.commit()
    flash(f'Doctor {doctor.name} has been verified.', 'success')
    return redirect(url_for('admin_dashboard'))

# Unverify doctor
@app.route('/unverify_doctor/<int:doctor_id>', methods=['POST'])
def unverify_doctor(doctor_id):
    if 'user_type' not in session or session['user_type'] != 'administrator':
        flash('Access denied.', 'danger')
        return redirect(url_for('login'))

    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        flash('Doctor not found.', 'danger')
        return redirect(url_for('admin_dashboard'))

    doctor.verified = False
    db.session.commit()
    flash(f'Doctor {doctor.name} has been unverified.', 'success')
    return redirect(url_for('admin_dashboard'))

# Update patient info
@app.route('/update_patient_info', methods=['GET', 'POST'])
def update_patient_info():
    if 'user_type' not in session or session['user_type'] != 'patient':
        flash('Please log in as patient to access this page.')
        return redirect(url_for('login'))
    patient = Patient.query.get(session['user_id'])
    if request.method == 'POST':
        patient.contact_number = request.form['contact_number']
        patient.address = request.form['address']
        db.session.commit()
        flash('Information updated successfully.')
        return redirect(url_for('patient_dashboard'))
    return render_template('update_patient_info.html', patient=patient)

# Update doctor info
@app.route('/update_doctor_info', methods=['GET', 'POST'])
def update_doctor_info():
    if 'user_type' not in session or session['user_type'] != 'doctor':
        flash('Please log in as doctor to access this page.')
        return redirect(url_for('login'))
    doctor = Doctor.query.get(session['user_id'])
    if request.method == 'POST':
        doctor.contact_number = request.form['contact_number']
        doctor.address = request.form['address']
        db.session.commit()
        flash('Information updated successfully.')
        return redirect(url_for('doctor_dashboard'))
    return render_template('update_doctor_info.html', doctor=doctor)

# Logout route
@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
