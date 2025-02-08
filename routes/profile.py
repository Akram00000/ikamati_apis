import uuid
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from routes.announcements import allowed_file
from supabase_client import supabase

profile_blueprint = Blueprint('profile', __name__)
UPLOAD_FOLDER = 'uploads/profile_pictures'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import uuid
from supabase import create_client

@profile_blueprint.route('/editProfilePicture', methods=['POST'])
@jwt_required()
def edit_profile_picture():
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        if 'profile_picture' not in request.files:
            return jsonify({"error": "No file part in the request"}), 400

        file = request.files['profile_picture']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        if file and allowed_file(file.filename):
            file_extension = file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"profile_pictures/{user_id}_{uuid.uuid4()}.{file_extension}"

            # Read file as bytes
            file_bytes = file.read()

            try:
                # Upload file using raw bytes
                storage_response = supabase.storage.from_('avatars').upload(
                    unique_filename, file_bytes, file_options={"content-type": file.content_type}
                )
                
                # If we get here, the upload was successful
                file_url = supabase.storage.from_('avatars').get_public_url(unique_filename)

                # Update user's profile picture URL in the database
                db_response = supabase.table('users').update({"profilepic": file_url}).eq('id', user_id).execute()
                
                if hasattr(db_response, 'error') and db_response.error:
                    return jsonify({"error": "Failed to update profile picture in database"}), 500

                return jsonify({"message": "Profile picture updated successfully", "profilepic_url": file_url}), 200

            except Exception as upload_error:
                return jsonify({"error": f"Failed to upload file to storage: {str(upload_error)}"}), 500

        return jsonify({"error": "Invalid file type. Only PNG, JPG, and JPEG are allowed."}), 400

    except Exception as e:
        return jsonify({"error": str(e)}), 500




@profile_blueprint.route('/getProfile', methods=['GET'])
@jwt_required()
def get_profile():
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        user_query = supabase.table('users').select(
            '''
            id, first_name, last_name, profilepic, role,
            residence_id, room_id
            '''
        ).eq('id', user_id).single().execute()

        if not user_query.data:
            return jsonify({"error": "User not found"}), 404

        user_data = user_query.data

        residence_name = None
        if user_data.get("residence_id"):
            residence_query = supabase.table('residence').select('name').eq('id', user_data["residence_id"]).single().execute()
            residence_name = residence_query.data.get("name") if residence_query.data else None

        room_details = {}
        if user_data.get("room_id"):
            room_query = supabase.table('rooms').select('bloc, level, room_number').eq('id', user_data["room_id"]).single().execute()
            room_details = room_query.data if room_query.data else {}
        profile = {
            "id": user_data.get("id"),
            "type": str(type(user_data.get("id"))),
            "first_name": user_data.get("first_name"),
            "last_name": user_data.get("last_name"),
            "profilepic": user_data.get("profilepic"),
            "role": user_data.get("role"),
            "residence": residence_name,
            "room_bloc": room_details.get("bloc"),
            "room_level": room_details.get("level"),
            "room_number": room_details.get("room_number")
        }

        return jsonify(profile), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

