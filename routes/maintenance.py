
import uuid
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from supabase_client import supabase

maintenance_blueprint = Blueprint('maintenance', __name__)

@maintenance_blueprint.route('/submit', methods=['POST'])
@jwt_required()  
def submit_maintenance_request():
    try:
        data = request.json
        issue_title = data.get('issue_title')
        location = data.get('location')
        description = data.get('description')
        contact_information = data.get('contact_information', None)  
        user_id = get_jwt_identity() 

        if not issue_title or not location or not description:
            return jsonify({"error": "Issue title, location, and description are required"}), 400

        response = supabase.table('maintenance_requests').insert({
            "id": str(uuid.uuid4()),
            "issue_title": issue_title,
            "location": location,
            "description": description,
            "contact_information": contact_information,
            "user_id": user_id,
            "status": 'open', 
        }).execute()

        if not response.data:
            return jsonify({"error": "Failed to submit maintenance request"}), 500

        return jsonify({"message": "Maintenance request submitted successfully"}), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@maintenance_blueprint.route('/getAll', methods=['GET'])
@jwt_required()
def get_maintenance_requests():
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401
        
        user_response = supabase.table('users').select('residence_id').eq('id', str(user_id)).single().execute()
        if not user_response.data:
            return jsonify({"error": "User not found"}), 404

        residence_id = user_response.data.get('residence_id')

        query = supabase.table('maintenance_requests')\
            .select('*, users!inner(*)')\
            .eq('users.residence_id', residence_id).eq('status', 'open')


        response = query.order('created_at.desc').execute()

        for item in response.data:
            if 'users' in item:
                del item['users']

        return jsonify(response.data), 200 

    except Exception as e:
        return jsonify({"error": str(e)}), 500