from flask import Blueprint, request, jsonify
from ..models import db, Appointment, Doctor, User
from datetime import datetime, time

appointments_bp = Blueprint('appointments', __name__)

# Helper function to check conflicts
def check_conflict(doctor_id, room_id, date, start_time, end_time):
    conflict = Appointment.query.filter(
        Appointment.date == date,
        ((Appointment.start_time < end_time) & (Appointment.end_time > start_time)),
        ((Appointment.doctor_id == doctor_id) | (Appointment.room_id == room_id))
    ).first()
    return conflict is not None

# Create appointment
@appointments_bp.route('/', methods=['POST'])
def create_appointment():
    data = request.json
    patient_id = data['patient_id']
    doctor_id = data['doctor_id']
    room_id = data.get('room_id', None)
    date_str = data['date']
    start_time_str = data['start_time']
    end_time_str = data['end_time']

    # Convert strings to date/time objects
    date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
    start_time_obj = datetime.strptime(start_time_str, '%H:%M').time()
    end_time_obj = datetime.strptime(end_time_str, '%H:%M').time()

    # Check for conflicts
    if check_conflict(doctor_id, room_id, date_obj, start_time_obj, end_time_obj):
        return jsonify({'message': 'Conflict detected: doctor or room already booked'}), 400

    # Create appointment
    appointment = Appointment(
        patient_id=patient_id,
        doctor_id=doctor_id,
        room_id=room_id,
        date=date_obj,
        start_time=start_time_obj,
        end_time=end_time_obj,
        status='scheduled'
    )
    db.session.add(appointment)
    db.session.commit()

    return jsonify({
        'message': 'Appointment scheduled successfully',
        'appointment_id': appointment.appointment_id
    }), 201

# View all appointments
@appointments_bp.route('/', methods=['GET'])
def get_appointments():
    appointments = Appointment.query.all()
    result = []
    for a in appointments:
        result.append({
            'appointment_id': a.appointment_id,
            'patient_id': a.patient_id,
            'doctor_id': a.doctor_id,
            'room_id': a.room_id,
            'date': a.date.isoformat(),
            'start_time': a.start_time.strftime('%H:%M'),
            'end_time': a.end_time.strftime('%H:%M'),
            'status': a.status
        })
    return jsonify(result)
