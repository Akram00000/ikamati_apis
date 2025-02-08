from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required
from supabase_client import supabase

room_swap_blueprint = Blueprint('room_swap', __name__)

@room_swap_blueprint.route('/request-room-swap', methods=['POST'])
@jwt_required()
def request_room_swap():
    try:
        requester_user_id = get_jwt_identity()
        if not requester_user_id:
            return jsonify({"error": "Invalid authentication token"}), 401

        data = request.json
        requested_bloc = data.get('bloc')
        requested_level = data.get('level')
        requested_room_number = data.get('room_number')

        if not requested_bloc or requested_level is None or requested_room_number is None:
            return jsonify({"error": "Missing required fields"}), 400

        requester_response = supabase.table('users')\
            .select('room_id')\
            .eq('id', requester_user_id)\
            .single()\
            .execute()

        if not requester_response.data or not requester_response.data.get('room_id'):
            return jsonify({"error": "Requester must have an assigned room"}), 400

        requester_room_id = requester_response.data['room_id']

        # Fetch the requested room with the availability status
        requested_room_response = supabase.table('rooms')\
            .select('id, available')\
            .eq('bloc', requested_bloc)\
            .eq('level', requested_level)\
            .eq('room_number', requested_room_number)\
            .single()\
            .execute()

        if not requested_room_response.data:
            return jsonify({"error": "Requested room not found"}), 404

        requested_room = requested_room_response.data
        requested_room_id = requested_room['id']
        if requested_room_id == None:
            supabase.table('users').update({'room_id': requested_room_id}).eq('id', requester_user_id).execute()
            update_room_availability()
            return jsonify({"message": "Room swap request submitted successfully", "data": room_swap_response.data[0]}), 201

        existing_request = supabase.table('room_swap_requests')\
            .select('id')\
            .eq('status', 'pending')\
            .eq('requester_user_id', requester_user_id)\
            .eq('requested_room_id', requested_room_id)\
            .execute()

        if existing_request.data:
            return jsonify({"error": "You already have a pending request for this room"}), 400

        room_swap_data = {
            "status": "pending",
            "requester_user_id": requester_user_id,
            "requester_room_id": requester_room_id,
            "requested_room_id": requested_room_id
        }

        room_swap_response = supabase.table('room_swap_requests')\
            .insert(room_swap_data)\
            .execute()

        if not room_swap_response.data:
            return jsonify({"error": "Failed to create room swap request"}), 500

        return jsonify({"message": "Room swap request submitted successfully", "data": room_swap_response.data[0]}), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@room_swap_blueprint.route('/accept-room-swap/<request_id>', methods=['POST'])
@jwt_required()
def accept_room_swap(request_id):
    try:
        user_id = get_jwt_identity()

        request_response = supabase.table('room_swap_requests').select('*').eq('id', request_id).single().execute()

        if not request_response.data:
            return jsonify({"error": "Room swap request not found"}), 404

        request_data = request_response.data
        requester_room_id = request_data['requester_room_id']
        requested_room_id = request_data['requested_room_id']

        # Swap room assignments
        swap_response_1 = supabase.table('users').update({'room_id': requested_room_id}).eq('id', request_data['requester_user_id']).execute()
        swap_response_2 = supabase.table('users').update({'room_id': requester_room_id}).eq('id', request_data['requested_user_id']).execute()

        if not swap_response_1.data or not swap_response_2.data:
            return jsonify({"error": "Failed to swap room assignments"}), 500

        # Update room availability status
        update_room_availability()

        return jsonify({"message": "Room swap request accepted and rooms swapped successfully"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

def update_room_availability():
    """
    Updates the `available` column in the `rooms` table based on occupancy.
    """
    supabase.rpc("update_room_availability").execute()


@room_swap_blueprint.route('/get-room-swap-requests', methods=['GET'])
@jwt_required()
def get_room_swap_requests():
    try:
        user_id = get_jwt_identity()

        user_response = supabase.table('users').select('role, room_id').eq('id', str(user_id)).single().execute()
        if not user_response.data:
            return jsonify({"error": "User not found"}), 404

        user_room_id = user_response.data.get('room_id')
        if not user_room_id:
            return jsonify({"message": "User does not have an assigned room"}), 404

        query = supabase.table('room_swap_requests').select(
            '*, requester_room:rooms!room_swap_requests_requester_room_id_fkey(room_number, bloc, level)'
        ).eq('requested_room_id', str(user_room_id)).eq("status", "pending")

        response = query.execute()
        if not response.data:
            return jsonify({"message": "No room swap requests found"}), 404

        return jsonify(response.data), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500






@room_swap_blueprint.route('/refuse-room-swap/<request_id>', methods=['POST'])
@jwt_required()
def refuse_room_swap(request_id):
    try:
        user_id = get_jwt_identity()

        user_response = supabase.table('users').select('role').eq('id', str(user_id)).single().execute()
        if not user_response.data:
            return jsonify({"error": "User not found"}), 404
        

        request_response = supabase.table('room_swap_requests').select('*').eq('id', request_id).single().execute()

        if not request_response.data:
            return jsonify({"error": "Room swap request not found"}), 404


        
        update_response = supabase.table('room_swap_requests').update({'status': 'rejected'}).eq('id', request_id).execute()

        if not update_response.data:
            return jsonify({"error": "Failed to refuse room swap request"}), 500

        return jsonify({"message": "Room swap request refused"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@room_swap_blueprint.route('/get_workers_requests', methods=['GET'])
@jwt_required()
def get_workers_requests():
    try:
        user_id = get_jwt_identity()

        user_response = supabase.table('users').select('role').eq('id', str(user_id)).single().execute()
        if not user_response.data:
            return jsonify({"error": "User not found"}), 404

        user_role = user_response.data.get('role')

        if user_role == "maintenance":
            response = supabase.table('maintenance_requests')\
                .select('*')\
                .eq('status', 'open').execute()

            if not response.data:
                return jsonify({"message": "No open maintenance requests found"}), 404

            return jsonify(response.data), 200

        elif user_role == "administration":
            response = supabase.table('room_swap_requests')\
                .select('*')\
                .eq('status', 'pending').execute()  

            if not response.data:
                return jsonify({"message": "No pending room swap requests found"}), 404

            return jsonify(response.data), 200

        else:
            return jsonify({"error": "Unauthorized access"}), 403

    except Exception as e:
        return jsonify({"error": str(e)}), 500
