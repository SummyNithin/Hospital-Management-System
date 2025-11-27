from flask import Blueprint, jsonify, request

# Create the blueprint
doctors_bp = Blueprint('doctors', __name__)

# Example route
@doctors_bp.route('/', methods=['GET'])
def get_doctors():
    return jsonify({"message": "List of doctors"}), 200
