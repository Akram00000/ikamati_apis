import os
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from supabase_client import supabase
from datetime import datetime

UPLOAD_FOLDER = 'uploads/'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

events_blueprint = Blueprint('events', __name__)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@events_blueprint.route('/getAll', methods=['GET'])
@jwt_required()
def get_events():
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        user_response = supabase.table('users').select('residence_id').eq('id', str(user_id)).execute()
        
        if not user_response.data:
            return jsonify({"error": "User not found"}), 404
        
        user_data = user_response.data[0] if isinstance(user_response.data, list) else user_response.data
        
        if not user_data:
            return jsonify({"error": "Invalid user data"}), 400
        
        residence_id = user_data.get('residence_id')
        if not residence_id:
            return jsonify({"error": "User has no associated residence"}), 400

        offset = request.args.get('offset', default=1, type=int)
        limit = request.args.get('limit', default=10, type=int)
        start_index = offset - 1
        
        category = request.args.get('category', None)
        
        query = supabase.table('events')\
            .select('*, users!inner(*)')\
            .eq('deleted', False)\
            .eq('users.residence_id', residence_id)
        
        if category:
            query = query.eq('category', category)
            
        query = query.order('created_at', desc=True)\
            .range(start_index, start_index + limit - 1)
        
        response = query.execute()
        
        cleaned_data = []
        for item in response.data:
            event = dict(item)
            if 'users' in event:
                del event['users']
            cleaned_data.append(event)

        return jsonify({
            "data": cleaned_data,
            "pagination": {
                "current_page": offset,
                "per_page": limit,
                "total": len(cleaned_data)
            }
        })
        
    except Exception as e:
        return jsonify({"error": "Internal server error", "details": str(e)}), 500


@events_blueprint.route('/add', methods=['POST'])
@jwt_required()
def add_event():
    try:
        user_id = str(get_jwt_identity())
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401
        
        role_response = supabase.table('users').select('role').eq('id', user_id).single().execute()
        if not role_response.data:
            return jsonify({"error": "User not found"}), 404
        
        user_role = role_response.data.get('role')
        if user_role != 'administration' and user_role != 'director':
            return jsonify({"error": "Only administration is allowed to add events"}), 403

        if request.is_json:
            data = request.get_json()
            name = data.get('name', '').strip()
            description = data.get('description', '')
            category = data.get('category', '').strip()
            image = None
        else:
            name = request.json.get('name', '').strip()
            description = request.json.get('description', '')
            category = request.json.get('category', '').strip()
            image = request.files.get('image')

        if not name or not category:
            return jsonify({"error": "Name and category are required"}), 400

        image_url = None
        if image:
            if not allowed_file(image.filename):
                return jsonify({"error": "Unsupported file type"}), 400
            
            file_path = os.path.join(UPLOAD_FOLDER, image.filename)
            image.save(file_path)

            with open(file_path, 'rb') as f:
                upload_response = supabase.storage().from_('events').upload(f"events/{image.filename}", f)

            os.remove(file_path)

            if upload_response.get('error'):
                return jsonify({"error": "Image upload failed"}), 500

            image_url = supabase.storage().from_('events').get_public_url(f"events/{image.filename}")

        current_time = datetime.now()
        current_day = current_time.strftime("%Y-%m-%d")
        current_time_str = current_time.strftime("%H:%M:%S")

        formatted_time = current_time.isoformat()

        event_data = {
            "user_id": user_id,
            "name": name,
            "description": description,
            "category": category,
            "image": image_url,
            "date": current_day,
            "time": current_time_str,
            "created_at": formatted_time,
            "updated_at": formatted_time,
            "deleted": False
        }

        response = supabase.table('events').insert(event_data).execute()

        if not response.data:
            return jsonify({"error": "Failed to add event"}), 500

        return jsonify(response.data[0]), 201
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@events_blueprint.route('/edit', methods=['POST'])
@jwt_required()
def edit_event():
    try:
        user_id = str(get_jwt_identity())
        user_role = supabase.table('users').select('role').eq('id', str(user_id)).single().execute().data.get('role')
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        if request.content_type == "application/json":
            data = request.get_json()
            event_id = data.get('id')
            name = data.get('name')
            description = data.get('description')
            category = data.get('category')
            image = None  
        else:
            event_id = request.form.get('id')
            name = request.form.get('name')
            description = request.form.get('description')
            category = request.form.get('category')
            image = request.files.get('image')

        if not event_id:
            return jsonify({"error": "Event ID is required"}), 400

        response = supabase.table('events').select('*').eq('id', event_id).single().execute()
        if not response.data:
            return jsonify({"error": "Event not found"}), 404

        event = response.data

        if str(event['user_id']) != user_id and user_role != 'administration':
            return jsonify({"error": "You are not authorized to edit this event"}), 403

        updated_data = {
            "name": name.strip() if name else event['name'],
            "description": description if description is not None else event['description'],
            "category": category.strip() if category else event['category'],
            "image": event['image'],
            "updated_at": datetime.now().isoformat()
        }

        if image:
            if not allowed_file(image.filename):
                return jsonify({"error": "Unsupported file type"}), 400

            file_path = os.path.join(UPLOAD_FOLDER, image.filename)
            image.save(file_path)

            try:
                with open(file_path, 'rb') as f:
                    supabase.storage.from_('events').upload(f"events/{image.filename}", f)
                
                updated_data["image"] = supabase.storage.from_('events').get_public_url(f"events/{image.filename}")

            except Exception as upload_error:
                os.remove(file_path)  # Clean up file if upload fails
                return jsonify({"error": f"Image upload failed: {str(upload_error)}"}), 500

            os.remove(file_path)  # Clean up after successful upload

        update_response = supabase.table('events').update(updated_data).eq('id', event_id).execute()

        if not update_response.data:
            return jsonify({"error": "Failed to update event"}), 500

        return jsonify({"message": "Event updated successfully"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500



@events_blueprint.route('/delete', methods=['DELETE'])
@jwt_required()
def delete_event():
    try:
        user_id = str(get_jwt_identity())
        user_role = supabase.table('users').select('role').eq('id', str(user_id)).single().execute().data.get('role')
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        data = request.get_json()
        id = data.get('id')

        response = supabase.table('events').select('*').eq('id', id).execute()
        
        if not response.data:
            return jsonify({"error": "Event not found"}), 404
        
        event = response.data[0]
        
        if str(event['user_id']) != user_id and user_role != 'administration':
            return jsonify({"error": "You are not authorized to delete this event"}), 403
        
        response = supabase.table('events').update({"deleted": True}).eq('id', id).execute()

        if 'error' in response.data:
            return jsonify({"error": response.data['error']}), 500

        return jsonify({"message": "Event marked as deleted successfully"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
