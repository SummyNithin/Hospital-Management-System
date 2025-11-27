# app/auth.py
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from . import db
from .models import User
from .models import User, Doctor, Patient, Staff

auth_bp = Blueprint('auth', __name__, url_prefix='')

@auth_bp.route('/')
def root():
    # If already logged in redirect to role dashboard
    if current_user.is_authenticated:
        role = getattr(current_user, 'role', None)
        if role == 'admin':
            return redirect(url_for('main.admin_dashboard'))
        if role == 'doctor':
            return redirect(url_for('main.doctor_dashboard'))
        if role == 'patient':
            return redirect(url_for('main.patient_dashboard'))
        if role == 'staff':
            return redirect(url_for('main.staff_dashboard'))
    return redirect(url_for('auth.login'))

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email_or_username = request.form.get('email')  
        password = request.form.get('password')
        # Try find by email first, then username
        user = User.query.filter((User.email == email_or_username) | (User.username == email_or_username)).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Login successful", "success")
            # redirect by role
            if user.role == 'admin':
                return redirect(url_for('main.admin_dashboard'))
            if user.role == 'doctor':
                return redirect(url_for('main.doctor_dashboard'))
            if user.role == 'patient':
                return redirect(url_for('main.patient_dashboard'))
            if user.role == 'staff':
                return redirect(url_for('main.staff_dashboard'))
            return redirect(url_for('main.index'))
        else:
            flash("Invalid credentials", "danger")

    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role') or 'user'
        # get role-specific fields safely
        age = request.form.get('age')
        gender = request.form.get('gender')
        specialization = request.form.get('specialization')

        if User.query.filter_by(username=username).first():
            flash("Username already taken", "danger")
        elif User.query.filter_by(email=email).first():
            flash("Email already registered", "danger")
        else:
            user = User(username=username, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()  

            # --- ADD ROLE-SPECIFIC ENTRY ---
            if role == 'patient':
                patient = Patient(user_id=user.id, name=username, age=age, gender=gender)
                db.session.add(patient)
            elif role == 'doctor':
                doctor = Doctor(user_id=user.id, name=username, specialization=specialization)
                db.session.add(doctor)
            elif role == 'staff':
                staff = Staff(user_id=user.id, name=username, role='Staff')
                db.session.add(staff)
            db.session.commit()
            # -------------------------------

            flash("Registration successful — please log in", "success")
            return redirect(url_for('auth.login'))
    return render_template('register.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out", "info")
    return redirect(url_for('auth.login'))
