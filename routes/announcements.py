import os
import uuid
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from supabase_client import supabase
from datetime import datetime

UPLOAD_FOLDER = 'uploads/'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

announcements_blueprint = Blueprint('announcements', __name__)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@announcements_blueprint.route('/getAll', methods=['GET'])
@jwt_required()
def getAnnouncements():
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        user_response = supabase.table('users').select('residence_id, first_name, last_name, role, profilepic').eq('id', str(user_id)).execute()
        
        if not user_response.data:
            return jsonify({"error": "User not found"}), 404
        
        user_data = user_response.data[0]
        residence_id = user_data.get('residence_id')
        if not residence_id:
            return jsonify({"error": "User has no associated residence"}), 400

        offset = request.args.get('offset', default=1, type=int)
        limit = request.args.get('limit', default=10, type=int)
        start_index = offset - 1

        query = supabase.table('announcements')\
            .select('*, users!inner(id, first_name, last_name, role, profilepic, residence_id)')\
            .eq('deleted', False)\
            .eq('users.residence_id', residence_id)\
            .order('created_at', desc=True)\
            .range(start_index, start_index + limit - 1)

        response = query.execute()

        if not response.data:
            return jsonify({
                "data": [],
                "user": {
                    "first_name": user_data.get('first_name'),
                    "last_name": user_data.get('last_name'),
                    "role": user_data.get('role'),
                    "profile_picture": user_data.get('profilepic')
                },
                "pagination": {
                    "current_page": offset,
                    "per_page": limit,
                    "total": 0
                }
            })

        cleaned_data = []
        for item in response.data:
            announcement = dict(item)
            if 'users' in announcement:
                user_details = announcement.pop('users')
                announcement['user'] = {
                    "id": user_details['id'],
                    "first_name": user_details['first_name'],
                    "last_name": user_details['last_name'],
                    "role": user_details['role'],
                    "profile_picture": user_details['profilepic']
                }
            cleaned_data.append(announcement)

        return jsonify({
            "data": cleaned_data,
            "user": {
                "first_name": user_data.get('first_name'),
                "last_name": user_data.get('last_name'),
                "role": user_data.get('role'),
                "profile_picture": user_data.get('profilepic')
            },
            "pagination": {
                "current_page": offset,
                "per_page": limit,
                "total": len(cleaned_data)
            }
        })

    except Exception as e:
        return jsonify({"error": "Internal server error", "details": str(e)}), 500


@announcements_blueprint.route('/add', methods=['POST'])
@jwt_required()
def add_announcement():
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401
        
        text = request.form.get('text', '').strip()
        image = request.files.get('image')
        
        if not text:
            return jsonify({"error": "Text field is required and cannot be empty"}), 400
        
        image_url = None
        if image and allowed_file(image.filename):
            try:
                file_extension = image.filename.rsplit('.', 1)[1].lower()
                unique_filename = f"{uuid.uuid4()}.{file_extension}"
                
                temp_dir = "/tmp"
                if not os.path.exists(temp_dir):
                    os.makedirs(temp_dir)  # Ensure the directory exists

                temp_path = os.path.join(temp_dir, unique_filename)
                image.save(temp_path)
                
                with open(temp_path, 'rb') as file:
                    storage_client = supabase.storage.from_('announcements')
                    storage_client.upload(
                        path=f"announcements/{unique_filename}",
                        file=file,
                        file_options={"content-type": image.content_type}
                    )
                
                os.remove(temp_path)
                
                image_url = storage_client.get_public_url(f"announcements/{unique_filename}")
            
            except Exception as upload_error:
                return jsonify({"error": f"Failed to upload image: {str(upload_error)}"}), 500
        
        current_time = datetime.now()
        current_day = current_time.strftime("%Y-%m-%d")
        current_time_str = current_time.strftime("%H:%M:%S")
        formatted_time = current_time.isoformat()
        
        announcement_data = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "text": text,
            "image": image_url,
            "date": current_day,
            "time": current_time_str,
            "created_at": formatted_time,
            "deleted": False
        }
        
        response = supabase.table('announcements').insert(announcement_data).execute()
        
        if not response.data:
            return jsonify({"error": "Failed to add announcement"}), 500
        
        return jsonify(response.data[0]), 201
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@announcements_blueprint.route('/edit', methods=['POST'])
@jwt_required()
def edit_announcement():
    try:
        user_id = get_jwt_identity()
        user_role = supabase.table('users').select('role').eq('id', str(user_id)).single().execute().data.get('role')
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        text = request.form.get('text', '').strip()
        image = request.files.get('image')  
        announcement_id = request.form.get('id')

        if not text:
            return jsonify({"error": "Text field is required and cannot be empty"}), 400

        if not announcement_id:
            return jsonify({"error": "Announcement ID is required"}), 400

        response = supabase.table('announcements').select('*').eq('id', str(announcement_id)).execute()
        if not response.data:
            return jsonify({"error": "Announcement not found"}), 404

        announcement = response.data[0]

        if announcement['user_id'] != str(user_id) and user_role != 'administration':
            return jsonify({"error": "You are not authorized to edit this announcement"}), 403

        current_time = datetime.now()
        current_day = current_time.strftime("%Y-%m-%d")
        current_time_str = current_time.strftime("%H:%M:%S")

        updated_data = {
            "text": text,
            "date": current_day,
            "time": current_time_str
        }

        if image and allowed_file(image.filename):
            try:
                file_extension = image.filename.rsplit('.', 1)[1].lower()
                unique_filename = f"{uuid.uuid4()}.{file_extension}"
                
                temp_dir = "/tmp"
                if not os.path.exists(temp_dir):
                    os.makedirs(temp_dir)
                
                temp_path = os.path.join(temp_dir, unique_filename)
                image.save(temp_path)
                
                with open(temp_path, 'rb') as file:
                    storage_client = supabase.storage.from_('announcements')
                    storage_client.upload(
                        path=f"announcements/{unique_filename}",
                        file=file,
                        file_options={"content-type": image.content_type}
                    )
                
                os.remove(temp_path)
                
                image_url = storage_client.get_public_url(f"announcements/{unique_filename}")
                updated_data["image"] = image_url
            
            except Exception as upload_error:
                return jsonify({"error": f"Failed to upload image: {str(upload_error)}"}), 500
        
        update_response = supabase.table('announcements').update(updated_data).eq('id', str(announcement_id)).execute()

        if not update_response.data:
            return jsonify({"error": "Failed to update announcement"}), 500

        return jsonify({"message": "Announcement updated successfully"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@announcements_blueprint.route('/delete', methods=['DELETE'])
@jwt_required()
def delete_announcement():
    try:
        user_id = get_jwt_identity()
        user_role = supabase.table('users').select('role').eq('id', str(user_id)).single().execute().data.get('role')
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401
        data = request.get_json()
        announcement_id = data.get('id')

        response = supabase.table('announcements').select('*').eq('id', str(announcement_id)).execute()
        
        if not response.data:
            return jsonify({"error": "Announcement not found"}), 404
        
        announcement = response.data[0]
        
        if announcement['user_id'] != str(user_id) and user_role != 'administration':
            return jsonify({"error": "You are not authorized to delete this announcement"}), 403
        
        response = supabase.table('announcements').update({"deleted": True}).eq('id', str(announcement_id)).execute()

        if 'error' in response.data:
            return jsonify({"error": response.data['error']}), 500

        return jsonify({"message": "Announcement deleted successfully"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
