from flask import render_template, request, redirect, url_for
from . import db
from .models import Doctor, Patient, Appointment
from flask import current_app as app
from datetime import datetime

@app.route('/')
def home():
    doctors = Doctor.query.all()
    patients = Patient.query.all()
    return render_template('index.html', doctors=doctors, patients=patients)

@app.route('/book', methods=['POST'])
def book():
    doctor_id = request.form.get('doctor_id')
    patient_id = request.form.get('patient_id')
    date_time = request.form.get('date_time')

    new_appointment = Appointment(
        doctor_id=doctor_id,
        patient_id=patient_id,
        date_time=datetime.strptime(date_time, '%Y-%m-%dT%H:%M')
    )
    db.session.add(new_appointment)
    db.session.commit()
    return redirect(url_for('home'))

@app.route('/appointments')
def appointments():
    appointments = Appointment.query.all()
    return render_template('appointments.html', appointments=appointments)
