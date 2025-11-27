from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app.models import db, Doctor, Appointment
from datetime import datetime

doctor_bp = Blueprint('doctor', __name__, url_prefix='/doctor')

# Decorator to restrict access to doctors only
def doctor_required(func):
    from functools import wraps
    @wraps(func)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'doctor':
            abort(403)
        return func(*args, **kwargs)
    return decorated_view

@doctor_bp.route('/dashboard')
@login_required
@doctor_required
def dashboard():
    # Get doctor record linked to logged-in user
    doctor = Doctor.query.filter_by(user_id=current_user.user_id).first()
    if not doctor:
        flash("Doctor profile not found", "danger")
        return redirect(url_for('auth.login'))

    appointments = Appointment.query.filter_by(doctor_id=doctor.doctor_id).all()

    return render_template('doctor_dashboard.html', doctor=doctor, appointments=appointments)

@doctor_bp.route('/update_appointment/<int:appointment_id>', methods=['POST'])
@login_required
@doctor_required
def update_appointment(appointment_id):
    status = request.form.get('status')
    appointment = Appointment.query.get_or_404(appointment_id)
    appointment.status = status
    db.session.commit()
    flash("Appointment updated", "success")
    return redirect(url_for('doctor.dashboard'))
