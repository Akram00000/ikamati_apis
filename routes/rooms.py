from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required
from supabase_client import supabase

rooms_blueprint = Blueprint('rooms', __name__)

@rooms_blueprint.route('/getRooms', methods=['GET'])
@jwt_required()
def get_rooms():
    try:
        residence_id = request.args.get('residence_id', type=str)
        room_id = supabase.table('users').select('room_id').eq('id', get_jwt_identity()).single().execute()
        query = supabase.table('rooms').select('*').order('created_at', desc=True).neq('id', room_id.data.get('room_id'))

        if residence_id:
            query = query.eq('residence_id', residence_id)

        response = query.execute()

        if not response.data:
            return jsonify({"message": "No rooms found"}), 404

        return jsonify({
            "data": response.data
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
