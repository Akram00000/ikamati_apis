from io import BytesIO
import uuid
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from supabase_client import supabase
from datetime import datetime
import os

lost_items_blueprint = Blueprint('lost_items', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@lost_items_blueprint.route('/add', methods=['POST'])
@jwt_required()
def add_lost_item():
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401
        
        text = request.form.get('text', '').strip()
        image = request.files.get('image')
        
        if not text:
            return jsonify({"error": "Text description is required"}), 400
        
        image_url = None
        if image and allowed_file(image.filename):
            try:
                file_extension = image.filename.rsplit('.', 1)[1].lower()
                unique_filename = f"{uuid.uuid4()}.{file_extension}"
                
                temp_path = f"/tmp/{unique_filename}"
                image.save(temp_path)
                
                with open(temp_path, 'rb') as file:
                    storage_client = supabase.storage.from_('lost-items')
                    storage_client.upload(
                        path=f"lost_items/{unique_filename}",
                        file=file,
                        file_options={"content-type": image.content_type}
                    )
                
                os.remove(temp_path)
                
                image_url = storage_client.get_public_url(f"lost_items/{unique_filename}")
            
            except Exception as upload_error:
                return jsonify({"error": f"Failed to upload image: {str(upload_error)}"}), 500
        
        current_time = datetime.now()
        current_day = current_time.strftime("%Y-%m-%d")
        current_time_str = current_time.strftime("%H:%M:%S")
        formatted_time = current_time.isoformat()
        
        lost_item_data = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "text": text,
            "image": image_url,
            "date": current_day,
            "time": current_time_str,
            "created_at": formatted_time,
            "deleted": False
        }
        
        response = supabase.table('lost_items').insert(lost_item_data).execute()
        
        if not response.data:
            return jsonify({"error": "Failed to add lost item"}), 500
        
        return jsonify(response.data[0]), 201
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@lost_items_blueprint.route('/getAll', methods=['GET'])
@jwt_required()
def get_lost_items():
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        # Fetch the current user's residence ID
        user_response = supabase.table('users').select('residence_id').eq('id', str(user_id)).execute()
        
        if not user_response.data:
            return jsonify({"error": "User not found"}), 404
        
        user_data = user_response.data[0]
        residence_id = user_data.get('residence_id')
        if not residence_id:
            return jsonify({"error": "User has no associated residence"}), 400

        # Pagination parameters
        offset = request.args.get('offset', default=1, type=int)
        limit = request.args.get('limit', default=10, type=int)
        start_index = offset - 1

        # Fetch lost items with user details in a single query
        query = supabase.table('lost_items')\
            .select('*, users!inner(id, first_name, last_name, role, profilepic, residence_id)')\
            .eq('deleted', False)\
            .eq('users.residence_id', residence_id)\
            .order('created_at', desc=True)\
            .range(start_index, start_index + limit - 1)

        response = query.execute()
        if not response.data:
            return jsonify({"data": [], "pagination": {"current_page": offset, "per_page": limit, "total": 0}})

        cleaned_data = []
        for item in response.data:
            lost_item = dict(item)
            if 'users' in lost_item:
                user_details = lost_item.pop('users')
                lost_item['user'] = {
                    "id": user_details['id'],
                    "first_name": user_details['first_name'],
                    "last_name": user_details['last_name'],
                    "role": user_details['role'],
                    "profile_picture": user_details['profilepic']
                }
            cleaned_data.append(lost_item)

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



@lost_items_blueprint.route('/edit', methods=['POST'])
@jwt_required()
def edit_lost_item():
    try:
        user_id = str(get_jwt_identity())
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        if request.is_json:
            data = request.get_json()
            text = data.get('text', '').strip()
            item_id = str(data.get('id'))
            image = None
        else:
            text = request.form.get('text', '').strip()
            item_id = str(request.form.get('id'))
            image = request.files.get('image')

        if not text:
            return jsonify({"error": "Text description is required"}), 400

        if not item_id:
            return jsonify({"error": "Lost item ID is required"}), 400

        response = supabase.table('lost_items').select('*').eq('id', item_id).execute()
        if not response.data:
            return jsonify({"error": "Lost item not found"}), 404

        item = response.data[0]

        if str(item['user_id']) != user_id:
            return jsonify({"error": "You are not authorized to edit this lost item"}), 403

        current_time = datetime.now()
        current_day = current_time.strftime("%Y-%m-%d")
        current_time_str = current_time.strftime("%H:%M:%S")

        updated_data = {
            "text": text,
            "date": current_day,
            "time": current_time_str,
        }

        if image:
            if not allowed_file(image.filename):
                return jsonify({"error": "Unsupported file type"}), 400

            try:
                # Read file into memory and upload
                file_content = image.read()
                file_stream = BytesIO(file_content)
                
                # Upload to Supabase storage
                storage_client = supabase.storage.from_('lost-items')
                storage_client.upload(
                    path=f"lost_items/{image.filename}",
                    file=file_stream,
                    file_options={"content-type": image.content_type}
                )
                
                # Get public URL
                image_url = storage_client.get_public_url(f"lost_items/{image.filename}")
                updated_data["image"] = image_url
                
            except Exception as upload_error:
                return jsonify({"error": f"Failed to upload image: {str(upload_error)}"}), 500

        update_response = supabase.table('lost_items').update(updated_data).eq('id', item_id).execute()

        if not update_response.data:
            return jsonify({"error": "Failed to update lost item"}), 500

        return jsonify({"message": "Lost item updated successfully"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@lost_items_blueprint.route('/delete', methods=['DELETE'])
@jwt_required()
def delete_lost_item():
    try:
        user_id = str(get_jwt_identity())
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        data = request.get_json()
        item_id = str(data.get('id'))

        response = supabase.table('lost_items').select('*').eq('id', item_id).execute()
        
        if not response.data:
            return jsonify({"error": "Lost item not found"}), 404
        
        item = response.data[0]
        
        if str(item['user_id']) != user_id:
            return jsonify({"error": "You are not authorized to delete this lost item"}), 403
        
        response = supabase.table('lost_items').update({"deleted": True}).eq('id', item_id).execute()

        if not response.data:
            return jsonify({"error": "Failed to delete lost item"}), 500

        return jsonify({"message": "Lost item marked as deleted successfully"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500