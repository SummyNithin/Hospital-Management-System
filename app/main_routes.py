from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask import render_template, request, redirect, url_for, flash
from datetime import date as dt_date
from flask_login import login_required, current_user
from app import db
from app.models import User, Appointment, Patient, Staff, EmergencyService, MedicalCode  # Added MedicalCode
from app.models import Doctor, Patient, Appointment
from datetime import datetime, timedelta, time  
from app.models import User, Appointment, Patient, Staff, EmergencyService, MedicalCode, Doctor, MedicalRecord
from flask_login import login_required, current_user
from flask import Blueprint, render_template, redirect, url_for, request, flash, send_file
from datetime import date as dt_date, datetime, timedelta, time
from flask_login import login_required, current_user
from sqlalchemy import or_
import io

from app import db
from app.models import (
    User,
    Appointment,
    Patient,
    Staff,
    EmergencyService,
    MedicalCode,
    Doctor,
    MedicalRecord,  
)

from fpdf import FPDF 

main_bp = Blueprint('main', __name__)

# ---------------- HOME ROUTE ---------------- #
@main_bp.route('/')
def home():
    if current_user.is_authenticated:
        if current_user.role == 'patient':
            return redirect(url_for('main.patient_dashboard'))
        elif current_user.role == 'doctor':
            return redirect(url_for('main.doctor_dashboard'))
        elif current_user.role == 'staff':
            return redirect(url_for('main.staff_dashboard'))
        elif current_user.role == 'admin':
            return redirect(url_for('main.admin_dashboard'))
    return render_template('home.html')


# ---------------- PATIENT ROUTES ---------------- #
@main_bp.route('/patient/dashboard')
@login_required
def patient_dashboard():
    if current_user.role != 'patient':
        return redirect(url_for('main.home'))

    patient = Patient.query.filter_by(user_id=current_user.id).first()
    return render_template('patient.html', patient=patient)


@main_bp.route('/book_appointment', methods=['GET', 'POST'])
@login_required
def book_appointment():
    if current_user.role != 'patient':
        return redirect(url_for('main.home'))

    patient = Patient.query.filter_by(user_id=current_user.id).first()
    doctors = Doctor.query.all()
    today = dt_date.today()

    if request.method == 'POST':
        doctor_id = request.form.get('doctor')
        date_str = request.form.get('date')
        start_time_str = request.form.get('start_time')

        if not doctor_id or not date_str or not start_time_str:
            flash("All fields are required!", "danger")
            return redirect(url_for('main.book_appointment'))

        date = datetime.strptime(date_str, '%Y-%m-%d').date()
        start_time = datetime.strptime(start_time_str, '%H:%M').time()
        end_time = (datetime.combine(date, start_time) + timedelta(minutes=30)).time()
        now = datetime.now()

        if date < now.date() or (date == now.date() and start_time <= now.time()):
            flash("Cannot book an appointment in the past!", "danger")
            return redirect(url_for('main.book_appointment'))

        existing_appointment = Appointment.query.filter_by(
            doctor_id=doctor_id,
            date=date,
            start_time=start_time
        ).first()

        if existing_appointment:
            flash("This slot is already booked for the selected doctor. Please choose another time.", "danger")
            return redirect(url_for('main.book_appointment'))

        new_appointment = Appointment(
            patient_id=patient.id,
            doctor_id=int(doctor_id),
            date=date,
            start_time=start_time,
            end_time=end_time,
            status='Requested'
        )
        db.session.add(new_appointment)
        db.session.commit()
        flash("Appointment booked successfully!", "success")
        return redirect(url_for('main.patient_dashboard'))

    return render_template('book_appointment.html', doctors=doctors, patient=patient, today=today)


@main_bp.route('/view_appointments')
@login_required
def view_appointments():
    if current_user.role != 'patient':
        return redirect(url_for('main.home'))

    patient = Patient.query.filter_by(user_id=current_user.id).first()
    appointments = Appointment.query.filter_by(patient_id=patient.id).all()
    return render_template('view_appointments.html', appointments=appointments, patient=patient)


@main_bp.route('/cancel_appointment/<int:appointment_id>', methods=['POST'])
@login_required
def cancel_appointment(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    if current_user.role != 'patient' or appointment.patient.user_id != current_user.id:
        flash("You are not authorized to cancel this appointment.", "danger")
        return redirect(url_for('main.view_appointments'))

    if appointment.status != 'Cancelled':
        appointment.status = 'Cancelled'
        db.session.commit()
        flash("Appointment cancelled successfully!", "success")
    else:
        flash("Appointment is already cancelled.", "info")

    return redirect(url_for('main.view_appointments'))


@main_bp.route('/view_my_medical_records')
@login_required
def view_my_medical_records():
    if current_user.role != 'patient':
        return redirect(url_for('main.home'))

    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        flash("Patient profile not found.", "danger")
        return redirect(url_for('main.home'))

    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '', type=str)

    query = MedicalRecord.query.filter_by(patient_id=patient.id)

    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(MedicalRecord.title.ilike(like), MedicalRecord.description.ilike(like))
        )

    per_page = 5
    pagination = query.order_by(MedicalRecord.date_created.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    records = pagination.items

    return render_template(
        'medical_records.html',
        patient=patient,
        records=records,
        pagination=pagination,
        q=q,
        is_doctor=False,   # patient viewing their own records
    )



@main_bp.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if current_user.role != 'patient':
        return redirect(url_for('main.home'))

    patient = Patient.query.filter_by(user_id=current_user.id).first()

    if request.method == 'POST':
        current_user.username = request.form.get('username')
        current_user.email = request.form.get('email')
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('main.patient_dashboard'))

    return render_template('edit_profile.html', patient=patient)


# ---------------- DOCTOR ROUTES ---------------- #
@main_bp.route('/doctor/dashboard')
@login_required
def doctor_dashboard():
    if current_user.role != 'doctor':
        return redirect(url_for('main.home'))

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    now = datetime.now()
    appointments = Appointment.query.filter_by(doctor_id=doctor.id).all()

    upcoming_count = sum(
        1 for appt in appointments
        if datetime.combine(appt.date, appt.start_time) >= now and appt.status not in ['Cancelled', 'Rejected']
    )

    return render_template(
        'doctor.html',
        doctor=doctor,
        appointments=appointments,
        upcoming_count=upcoming_count
    )

@main_bp.route('/doctor/appointments')
@login_required
def doctor_appointments():
    if current_user.role != 'doctor':
        return redirect(url_for('main.home'))

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointments = Appointment.query.filter_by(doctor_id=doctor.id).order_by(Appointment.date).all()

    return render_template('appointments.html', appointments=appointments)


@main_bp.route('/doctor/view_appointments')
@login_required
def doctor_view_appointments():
    if current_user.role != 'doctor':
        return redirect(url_for('main.home'))

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointments = Appointment.query.filter_by(doctor_id=doctor.id).all()

    return render_template('appointments.html', doctor=doctor, appointments=appointments)


@main_bp.route('/view_patients')
@login_required
def view_patients():
    if current_user.role not in ['doctor', 'admin']:
        return redirect(url_for('main.home'))

    patients = Patient.query.all()
    return render_template('patients.html', patients=patients)



@main_bp.route('/view_patient_medical_records/<int:patient_id>')
@login_required
def view_patient_medical_records(patient_id):
    # allow doctor (and optionally admin) to view
    if current_user.role not in ['doctor', 'admin']:
        return redirect(url_for('main.home'))

    patient = Patient.query.get_or_404(patient_id)

    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '', type=str)

    query = MedicalRecord.query.filter_by(patient_id=patient.id)

    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(MedicalRecord.title.ilike(like), MedicalRecord.description.ilike(like))
        )

    per_page = 5
    pagination = query.order_by(MedicalRecord.date_created.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    records = pagination.items

    return render_template(
        'medical_records.html',
        patient=patient,
        records=records,
        pagination=pagination,
        q=q,
        is_doctor=True,   # doctor/admin side, show edit/delete
    )

@main_bp.route('/medical_record/edit/<int:record_id>', methods=['GET', 'POST'])
@login_required
def edit_medical_record(record_id):
    record = MedicalRecord.query.get_or_404(record_id)

    # --- simple authorization ---
    # patient can only edit their own; doctor/admin can edit anything
    if current_user.role == 'patient':
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        if not patient or patient.id != record.patient_id:
            flash("You are not authorized to edit this record.", "danger")
            return redirect(url_for('main.home'))

    if request.method == 'POST':
        record.title = request.form.get('title') or record.title
        record.description = request.form.get('description') or record.description
        db.session.commit()
        flash("Medical record updated successfully.", "success")

        if current_user.role == 'doctor':
            return redirect(url_for('main.view_patient_medical_records', patient_id=record.patient_id))
        elif current_user.role == 'patient':
            return redirect(url_for('main.view_my_medical_records'))
        else:  # admin
            return redirect(url_for('main.view_patient_medical_records', patient_id=record.patient_id))

    return render_template('edit_medical_record.html', record=record)


@main_bp.route('/medical_record/delete/<int:record_id>', methods=['POST'])
@login_required
def delete_medical_record(record_id):
    record = MedicalRecord.query.get_or_404(record_id)
    patient_id = record.patient_id

    if current_user.role == 'patient':
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        if not patient or patient.id != patient_id:
            flash("You are not authorized to delete this record.", "danger")
            return redirect(url_for('main.home'))

    db.session.delete(record)
    db.session.commit()
    flash("Medical record deleted.", "success")

    if current_user.role == 'doctor':
        return redirect(url_for('main.view_patient_medical_records', patient_id=patient_id))
    elif current_user.role == 'patient':
        return redirect(url_for('main.view_my_medical_records'))
    else:
        return redirect(url_for('main.view_patient_medical_records', patient_id=patient_id))


@main_bp.route('/medical_record/<int:record_id>/pdf')
@login_required
def generate_prescription_pdf(record_id):
    record = MedicalRecord.query.get_or_404(record_id)
    patient = Patient.query.get_or_404(record.patient_id)

    doctor = None
    if current_user.role == 'doctor':
        doctor = Doctor.query.filter_by(user_id=current_user.id).first()

    pdf = FPDF()
    pdf.add_page()

    # Header / Clinic info
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Hospital Prescription", ln=True, align="C")
    pdf.ln(4)

    pdf.set_font("Arial", size=11)
    if doctor:
        pdf.cell(0, 6, f"Doctor: {doctor.name}", ln=True)
        if doctor.specialization:
            pdf.cell(0, 6, f"Specialization: {doctor.specialization}", ln=True)
    pdf.cell(0, 6, f"Patient: {patient.name}", ln=True)
    pdf.cell(0, 6, f"Date: {record.date_created.strftime('%Y-%m-%d')}", ln=True)

    pdf.ln(8)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 6, record.title or "Prescription Details", ln=True)

    pdf.ln(4)
    pdf.set_font("Arial", size=11)
    pdf.multi_cell(0, 6, record.description or "")

    pdf.ln(20)
    pdf.cell(0, 6, "Doctor Signature: __________________________", ln=True)

    pdf_bytes = pdf.output(dest="S").encode("latin1")
    buffer = io.BytesIO(pdf_bytes)

    filename = f"prescription_patient_{patient.id}_record_{record.id}.pdf"
    return send_file(buffer, as_attachment=True, download_name=filename, mimetype="application/pdf")



@main_bp.route('/add_prescription/<int:patient_id>', methods=['GET', 'POST'])
@login_required
def add_prescription(patient_id):
    if current_user.role != 'doctor':
        return redirect(url_for('main.home'))

    
    patient = Patient.query.get_or_404(patient_id)

    if request.method == 'POST':
        prescription_text = request.form.get('prescription')

        if prescription_text:
            new_record = MedicalRecord(
                patient_id=patient.id,
                title="Prescription",
                description=prescription_text
            )
            db.session.add(new_record)
            db.session.commit()

            flash('Prescription added successfully!', 'success')
            return redirect(url_for('main.view_patient_medical_records', patient_id=patient_id))

        else:
            flash('Please enter a prescription.', 'warning')

    return render_template('add_prescription.html', patient=patient)



# ---------------- DOCTOR ROUTES ---------------- #

@main_bp.route('/doctor/approve_appointment/<int:appointment_id>', methods=['POST'])
@login_required
def approve_appointment(appointment_id):
    if current_user.role != 'doctor':
        return redirect(url_for('main.home'))

    appointment = Appointment.query.get_or_404(appointment_id)

    if appointment.status == 'Requested':
        appointment.status = 'Confirmed'
        db.session.commit()
        flash("Appointment approved successfully!", "success")
    else:
        flash("Cannot approve this appointment.", "warning")

    return redirect(url_for('main.doctor_appointments'))


@main_bp.route('/doctor/reject_appointment/<int:appointment_id>', methods=['POST'])
@login_required
def reject_appointment(appointment_id):
    if current_user.role != 'doctor':
        return redirect(url_for('main.home'))

    appointment = Appointment.query.get_or_404(appointment_id)

    if appointment.status == 'Requested':
        appointment.status = 'Rejected'
        db.session.commit()
        flash("Appointment rejected successfully!", "success")
    else:
        flash("Cannot reject this appointment.", "warning")

    return redirect(url_for('main.doctor_appointments'))



@main_bp.route('/doctor/patient_history/<int:patient_id>')
@login_required
def doctor_patient_history(patient_id):
    if current_user.role != 'doctor':
        return redirect(url_for('main.home'))

    patient = Patient.query.get_or_404(patient_id)
    appointments = Appointment.query.filter_by(patient_id=patient_id).all()
    return render_template('patient_history.html', patient=patient, appointments=appointments)


# ---------------- STAFF ROUTES ---------------- #
@main_bp.route('/staff/dashboard')
@login_required
def staff_dashboard():
    if current_user.role != 'staff':
        return redirect(url_for('main.home'))
    return render_template('staff_dashboard.html')


@main_bp.route('/staff/appointments')
@login_required
def staff_appointments():
    if current_user.role != 'staff':
        return redirect(url_for('main.home'))

    appointments = Appointment.query.order_by(Appointment.date, Appointment.start_time).all()

    return render_template('staff_appointments.html', appointments=appointments)

# ---------------- STAFF: VIEW PATIENTS ---------------- #
@main_bp.route('/staff/view_patients')
@login_required
def staff_view_patients():
    if current_user.role != 'staff':
        return redirect(url_for('main.home'))

    # Get all Patient objects
    patients = Patient.query.all()
    return render_template('patients.html', patients=patients)


@main_bp.route('/staff/update_appointment/<int:appointment_id>/<action>')
@login_required
def staff_update_appointment(appointment_id, action):
    if current_user.role != 'staff':
        return redirect(url_for('main.home'))

    appointment = Appointment.query.get_or_404(appointment_id)

    if action == "approve":
        appointment.status = "Approved"
    elif action == "reject":
        appointment.status = "Rejected"
    elif action == "cancel":
        appointment.status = "Cancelled"

    db.session.commit()
    flash(f"Appointment {action}d successfully!", "success")
    return redirect(url_for('main.staff_appointments'))

@main_bp.route('/staff/view_patient_medical_records/<int:patient_id>')
@login_required
def staff_view_patient_medical_records(patient_id):
    if current_user.role != 'staff':
        return redirect(url_for('main.home'))

    patient = Patient.query.get_or_404(patient_id)

    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '', type=str)

    query = MedicalRecord.query.filter_by(patient_id=patient.id)

    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(MedicalRecord.title.ilike(like), MedicalRecord.description.ilike(like))
        )

    pagination = query.order_by(MedicalRecord.date_created.desc()).paginate(
        page=page, per_page=5, error_out=False
    )

    return render_template(
        'medical_records.html',
        patient=patient,
        records=pagination.items,
        pagination=pagination,
        q=q,
        is_doctor=False   # staff cannot edit/delete
    )


# -------- EMERGENCY SERVICES -------- #
@main_bp.route('/emergency_services', methods=['GET', 'POST'])
@login_required
def emergency_services():
    if current_user.role != 'staff':
        return redirect('/')

    if request.method == 'POST':
        name = request.form.get('name')
        contact_number = request.form.get('contact_number')
        available = True if request.form.get('available') == 'on' else False

        new_service = EmergencyService(
            name=name,
            contact_number=contact_number,
            available=available
        )

        db.session.add(new_service)
        db.session.commit()
        flash("Emergency service added!", "success")
        return redirect('/emergency_services')

    services = EmergencyService.query.all()
    return render_template('emergency_services.html', services=services)


# -------- UPDATE EMERGENCY SERVICE -------- #
@main_bp.route('/emergency_service/edit/<int:service_id>', methods=['GET', 'POST'])
@login_required
def edit_emergency_service(service_id):
    if current_user.role != 'staff':
        return redirect(url_for('main.home'))

    service = EmergencyService.query.get_or_404(service_id)

    if request.method == 'POST':
        service.name = request.form.get('name')
        service.contact_number = request.form.get('contact_number')
        service.available = True if request.form.get('available') == 'on' else False

        db.session.commit()
        flash("Service updated successfully!", "success")
        return redirect(url_for('main.emergency_services'))

    return render_template('edit_emergency_service.html', service=service)


# -------- DELETE EMERGENCY SERVICE -------- #
@main_bp.route('/emergency_service/delete/<int:service_id>')
@login_required
def delete_emergency_service(service_id):
    if current_user.role != 'staff':
        return redirect(url_for('main.home'))

    service = EmergencyService.query.get_or_404(service_id)
    db.session.delete(service)
    db.session.commit()

    flash("Service deleted!", "success")
    return redirect(url_for('main.emergency_services'))

# Toggle emergency service availability
@main_bp.route('/emergency_service/toggle/<int:service_id>')
@login_required
def toggle_emergency_service(service_id):
    if current_user.role != 'staff':
        return redirect(url_for('main.home'))

    service = EmergencyService.query.get_or_404(service_id)
    service.available = not service.available
    db.session.commit()
    flash(f"Service '{service.name}' availability updated!", "success")
    return redirect(url_for('main.emergency_services'))


# ---------------- ADMIN ROUTES ---------------- #
@main_bp.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))
    return render_template('admin_dashboard.html')


# ------- MANAGE STAFF (view / edit / delete) ------- #
@main_bp.route('/manage_staff', methods=['GET'])
@login_required
def manage_staff():
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))

    # Use Staff table, and access linked User via staff.user
    staff_members = Staff.query.all()
    return render_template('manage_staff.html', staff=staff_members)


@main_bp.route('/admin/staff/<int:staff_id>/edit', methods=['GET', 'POST'])
@login_required
def admin_edit_staff(staff_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))

    staff_member = Staff.query.get_or_404(staff_id)
    user = staff_member.user  # linked User

    if request.method == 'POST':
        staff_member.name = request.form.get('name') or staff_member.name
        user.username = request.form.get('username') or user.username
        user.email = request.form.get('email') or user.email

        db.session.commit()
        flash("Staff member updated successfully!", "success")
        return redirect(url_for('main.manage_staff'))

    return render_template('edit_staff.html', staff=staff_member)


@main_bp.route('/admin/staff/<int:staff_id>/delete', methods=['POST'])
@login_required
def admin_delete_staff(staff_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))

    staff_member = Staff.query.get_or_404(staff_id)
    user = staff_member.user

    db.session.delete(staff_member)
    db.session.delete(user)
    db.session.commit()

    flash("Staff member deleted successfully!", "success")
    return redirect(url_for('main.manage_staff'))


# ------- REGISTER USER ------- #
@main_bp.route('/register_user', methods=['GET', 'POST'])
@login_required
def register_user():
    if current_user.role != 'admin':
        flash("Only admin can register new users.", 'danger')
        return redirect(url_for('main.home'))

    if request.method == 'POST':
        username = request.form.get('username').strip()
        email = request.form.get('email').strip()
        password = request.form.get('password').strip()
        role = request.form.get('role').strip().lower()

        if not (username and email and password and role):
            flash("All fields are required!", 'danger')
            return redirect(url_for('main.register_user'))

        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash("Username or email already exists!", 'danger')
            return redirect(url_for('main.register_user'))

        try:
            # Create the base user
            new_user = User(username=username, email=email, role=role)
            new_user.set_password(password)
            db.session.add(new_user)

            # Add role-specific record
            if role == 'patient':
                age = int(request.form.get('age') or 0)
                gender = request.form.get('gender') or 'Other'
                patient_entry = Patient(user=new_user, name=username, age=age, gender=gender)
                db.session.add(patient_entry)

            elif role == 'doctor':
                specialization = request.form.get('specialization') or None
                doctor_entry = Doctor(user=new_user, name=username, specialization=specialization)
                db.session.add(doctor_entry)

            elif role == 'staff':
                staff_entry = Staff(user=new_user, name=username, role='Staff')
                db.session.add(staff_entry)

            db.session.commit()
            flash(f"{role.capitalize()} registered successfully!", "success")
            return redirect(url_for('main.admin_dashboard'))

        except Exception as e:
            db.session.rollback()
            flash(f"Error registering user: {str(e)}", "danger")
            return redirect(url_for('main.register_user'))

    return render_template('register.html')


# ------- ADMIN VIEW / MANAGE PATIENTS ------- #
@main_bp.route('/admin/patients')
@login_required
def admin_view_patients():
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))

    patients = Patient.query.all()
    return render_template('admin_patients.html', patients=patients)


@main_bp.route('/admin/patient/<int:patient_id>/edit', methods=['GET', 'POST'])
@login_required
def admin_edit_patient(patient_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))

    patient = Patient.query.get_or_404(patient_id)
    user = patient.user

    if request.method == 'POST':
        patient.name = request.form.get('name') or patient.name
        patient.age = int(request.form.get('age') or (patient.age or 0))
        patient.gender = request.form.get('gender') or patient.gender
        user.email = request.form.get('email') or user.email

        db.session.commit()
        flash("Patient updated successfully!", "success")
        return redirect(url_for('main.admin_view_patients'))

    return render_template('edit_patient.html', patient=patient)


@main_bp.route('/admin/patient/<int:patient_id>/delete', methods=['POST'])
@login_required
def admin_delete_patient(patient_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))

    patient = Patient.query.get_or_404(patient_id)
    user = patient.user

    # Delete appointments + medical records for this patient
    Appointment.query.filter_by(patient_id=patient.id).delete()
    MedicalRecord.query.filter_by(patient_id=patient.id).delete()

    db.session.delete(patient)
    db.session.delete(user)
    db.session.commit()

    flash("Patient deleted successfully!", "success")
    return redirect(url_for('main.admin_view_patients'))


# ------- ADMIN APPOINTMENTS (VIEW / CANCEL / DELETE) ------- #
@main_bp.route('/admin/appointments')
@login_required
def admin_appointments():
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))

    appointments = Appointment.query.order_by(Appointment.date, Appointment.start_time).all()
    return render_template('admin_appointments.html', appointments=appointments)


@main_bp.route('/admin/appointment/<int:appointment_id>/cancel')
@login_required
def admin_cancel_appointment(appointment_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))

    appointment = Appointment.query.get_or_404(appointment_id)
    appointment.status = 'Cancelled'
    db.session.commit()
    flash("Appointment cancelled successfully!", "success")
    return redirect(url_for('main.admin_appointments'))


@main_bp.route('/admin/appointment/<int:appointment_id>/delete', methods=['POST', 'GET'])
@login_required
def admin_delete_appointment(appointment_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))

    appointment = Appointment.query.get_or_404(appointment_id)
    db.session.delete(appointment)
    db.session.commit()
    flash("Appointment deleted successfully!", "success")
    return redirect(url_for('main.admin_appointments'))


# ------- MANAGE MEDICAL CODES ------- #
@main_bp.route('/manage_medical_codes', methods=['GET', 'POST'])
@login_required
def manage_medical_codes():
    if current_user.role != 'admin':
        return redirect(url_for('main.home'))

    if request.method == 'POST':
        code = request.form.get('code')
        description = request.form.get('description')
        new_code = MedicalCode(code=code, description=description)
        db.session.add(new_code)
        db.session.commit()
        flash('Medical code added successfully!', 'success')

    codes = MedicalCode.query.all()
    return render_template('manage_medical_codes.html', medical_codes=codes)
