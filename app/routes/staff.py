from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import db, Staff, Appointment

staff_bp = Blueprint('staff', __name__, url_prefix='/staff')

def staff_required(func):
    from functools import wraps
    from flask import abort
    @wraps(func)
    def decorated_view(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'staff':
            abort(403)
        return func(*args, **kwargs)
    return decorated_view

@staff_bp.route('/')
@login_required
@staff_required
def dashboard():
    staff_list = Staff.query.all()
    appointments = Appointment.query.all()
    return render_template('staff_dashboard.html', staff_list=staff_list, appointments=appointments)
