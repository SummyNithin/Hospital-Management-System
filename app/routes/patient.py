from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from ..models import db, Patient, Doctor, Appointment, Room, EmergencyService

patient_bp = Blueprint('patient', __name__, url_prefix='/patient')

def patient_required(func):
    from functools import wraps
    from flask import abort
    @wraps(func)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'patient':
            abort(403)
        return func(*args, **kwargs)
    return decorated_view

@patient_bp.route('/')
@login_required
@patient_required
def dashboard():
    patient = Patient.query.filter_by(name=current_user.username).first()
    appointments = Appointment.query.filter_by(patient_id=patient.id).all()
    doctors = Doctor.query.all()
    rooms = Room.query.filter_by(is_available=True).all()
    emergencies = EmergencyService.query.all()
    return render_template('patient_dashboard.html', patient=patient,
                           appointments=appointments, doctors=doctors,
                           rooms=rooms, emergencies=emergencies)

@patient_bp.route('/book_appointment', methods=['POST'])
@login_required
@patient_required
def book_appointment():
    doctor_id = request.form.get('doctor_id')
    appointment_time = request.form.get('appointment_time')  # format: YYYY-MM-DD HH:MM
    patient = Patient.query.filter_by(name=current_user.username).first()

    new_appointment = Appointment(
        patient_id=patient.id,
        doctor_id=doctor_id,
        appointment_time=appointment_time
    )
    db.session.add(new_appointment)
    db.session.commit()
    flash("Appointment booked successfully!", "success")
    return redirect(url_for('patient.dashboard'))
