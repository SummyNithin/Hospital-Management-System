from flask import Blueprint, request, jsonify
from ..models import db, User

users_bp = Blueprint('users', __name__)

@users_bp.route('/', methods=['GET'])
def get_users():
    users = User.query.all()
    return jsonify([{'user_id': u.user_id, 'name': u.name, 'email': u.email, 'role': u.role} for u in users])

@users_bp.route('/', methods=['POST'])
def create_user():
    data = request.json
    user = User(name=data['name'], email=data['email'], password=data['password'], role=data['role'])
    db.session.add(user)
    db.session.commit()
    return jsonify({'message': 'User created', 'user_id': user.user_id}), 201
