from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user
from app.models import db, User, Doctor, Patient, Staff, Room, Appointment, EmergencyService

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# Decorator to restrict access to admin only
def admin_required(func):
    from functools import wraps
    @wraps(func)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            abort(403)
        return func(*args, **kwargs)
    return decorated_view

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    doctors = Doctor.query.all()
    patients = Patient.query.all()
    staff_list = Staff.query.all()
    rooms = Room.query.all()
    appointments = Appointment.query.all()
    emergency_services = EmergencyService.query.all()

    return render_template(
        'admin_dashboard.html',
        doctors=doctors,
        patients=patients,
        staff_list=staff_list,
        rooms=rooms,
        appointments=appointments,
        emergency_services=emergency_services
    )
