import os
import random
import string
import uuid
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity, jwt_required
import bcrypt
from supabase_client import supabase
from cryptography.fernet import Fernet

ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY')

if not ENCRYPTION_KEY:
    raise ValueError("ENCRYPTION_KEY is required but not found.")

fernet = Fernet(ENCRYPTION_KEY)

auth_blueprint = Blueprint('auth', __name__)

def generate_random_password(length=12):
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

@auth_blueprint.route('/add-worker', methods=['POST'])
@jwt_required()
def add_worker():
    try:
        data = request.json
        first_name = data.get('first_name')
        last_name = data.get('last_name')
        role = data.get('role', 'worker')

        if not first_name or not last_name:
            return jsonify({"error": "First name and last name are required"}), 400

        password = generate_random_password()

        encrypted_password = fernet.encrypt(password.encode())

        user_response = supabase.table('users').insert({
            "id": str(uuid.uuid4()),
            "first_name": first_name,
            "last_name": last_name,
            "role": role,
            "encrypted_password": encrypted_password.decode()
        }).execute()

        if not user_response.data:
            return jsonify({"error": "Failed to create user"}), 500

        return jsonify({
            "message": "User created successfully",
            "initial_password": password
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@auth_blueprint.route('/get-all-users', methods=['GET'])
@jwt_required()
def get_all_users():
    try:
        current_user_id = get_jwt_identity()

        if not is_director(current_user_id):
            return jsonify({"error": "Access forbidden: You must be a director to view this data."}), 403

        response = supabase.table('users').select('id, first_name, last_name, role, encrypted_password').execute()

        if not response.data:
            return jsonify({"error": "No users found."}), 404

        users = []
        for user in response.data:
            try:
                decrypted_password = fernet.decrypt(user['encrypted_password'].encode()).decode() if user['encrypted_password'] else "Not available"
            except Exception as e:
                decrypted_password = "Decryption failed"

            users.append({
                "id": user['id'],
                "first_name": user['first_name'],
                "last_name": user['last_name'],
                "role": user['role'],
                "password": decrypted_password
            })

        return jsonify({"users": users}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500



# @auth_blueprint.route('/recover-password/<user_id>', methods=['GET'])
# @jwt_required()
# def recover_password(user_id):
#     try:
#         current_user_id = get_jwt_identity()

#         if not is_director(current_user_id):
#             return jsonify({"error": "Access forbidden"}), 403

#         response = supabase.table('users')\
#             .select('encrypted_password, first_name, last_name')\
#             .eq('id', user_id)\
#             .single()\
#             .execute()

#         if not response.data:
#             return jsonify({"error": "User not found"}), 404

#         try:
#             decrypted_password = fernet.decrypt(response.data['encrypted_password'].encode()).decode()
#         except:
#             return jsonify({"error": "Could not recover password"}), 500

#         return jsonify({
#             "user": {
#                 "first_name": response.data['first_name'],
#                 "last_name": response.data['last_name'],
#                 "password": decrypted_password
#             }
#         }), 200

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

@auth_blueprint.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json() 
        user_id = data.get('id')
        password = data.get('password')

        if not user_id or not password:
            return jsonify({"error": "ID and password are required"}), 400

        response = supabase.table('users').select('id, encrypted_password,role').eq('id', str(user_id)).single().execute()

        if not response.data:
            return jsonify({"error": "User not found"}), 404

        encrypted_password = response.data.get('encrypted_password')

        if not encrypted_password:
            return jsonify({"error": "Encrypted password not found for this user"}), 404

        try:
            decrypted_password = fernet.decrypt(encrypted_password.encode()).decode()
        except Exception as e:
            return jsonify({"error": "Error decrypting password"}), 500

        if password != decrypted_password:
            return jsonify({"error": "Invalid password"}), 401

        access_token = create_access_token(identity=str(user_id))
        refresh_token = create_refresh_token(identity=str(user_id))

        return jsonify({
            "access_token": access_token,
            "refresh_token": refresh_token,
            "role": response.data.get('role')
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


def is_director(user_id):
    response = supabase.table('users').select('role').eq('id', user_id).single().execute()
    if response.data and response.data.get('role') == 'director':
        return True
    return False

