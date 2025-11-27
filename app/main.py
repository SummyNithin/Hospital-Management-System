import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from app.config import Config

# -------------------- Initialize Extensions --------------------
db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
login_manager.login_view = "auth.auth_login"  # redirect to login page if not logged in

# -------------------- Create App --------------------
def create_app():
    # Ensure templates folder is correctly located
    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    app = Flask(__name__, template_folder=template_dir)
    app.config.from_object(Config)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # Import models so migrations can detect them
    from app.models import User, Doctor, Patient, Staff, Appointment, Room, EmergencyService

    # Flask-Login user loader
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Import blueprints
    from app.auth import auth_bp
    from app.routes.admin import admin_bp
    from app.routes.doctor import doctor_bp
    from app.routes.patient import patient_bp
    from app.routes.staff import staff_bp
    from app.routes.appointments import appointments_bp

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(appointments_bp)

    # -------------------- Home Route --------------------
    @app.route("/")
    def home():
        return "<h2>Welcome to the Hospital Management System!</h2><p><a href='/auth/login'>Login</a> | <a href='/auth/register'>Register</a></p>"

    return app
