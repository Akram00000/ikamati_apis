from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from routes.announcements import allowed_file
from supabase_client import supabase
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
UPLOAD_FOLDER = 'uploads/'
canteen_blueprint = Blueprint('canteen', __name__)

def validate_id(id_value):
    if not isinstance(id_value, str) or not id_value.strip():
        return False
    return True

@canteen_blueprint.route('/getMenu', methods=['GET'])
@jwt_required()
def get_menu():
    try:
        user_id = get_jwt_identity()
        if not validate_id(user_id):
            return jsonify({"error": "Invalid authentication token"}), 401

        user_response = supabase.table('users').select('residence_id').eq('id', user_id).single().execute()
        if not user_response.data:
            return jsonify({"error": "User not found"}), 404

        user_residence_id = user_response.data.get('residence_id')
        if not validate_id(user_residence_id):
            return jsonify({"error": "Invalid residence ID"}), 400

        day = request.json.get('day')
        if not day:
            return jsonify({"error": "Day parameter is required"}), 400

        query = supabase.table('canteen_menu').select(
            '''
            day,
            breakfast_main_meal, breakfast_cakes, breakfast_image,
            lunch_protein, lunch_salad, lunch_main_meal, lunch_dessert, lunch_image,
            dinner_protein, dinner_salad, dinner_main_meal, dinner_dessert, dinner_image,
            user_id
            '''
        ).eq('day', day).execute()

        if not query.data:
            return jsonify({"error": f"No menu found for the day: {day}"}), 404

        meals_for_residence = []
        for meal_data in query.data:
            posted_by_user_response = supabase.table('users').select('residence_id').eq('id', meal_data.get('user_id')).single().execute()
            if not posted_by_user_response.data:
                continue  

            posted_user_residence_id = posted_by_user_response.data.get('residence_id')

            if user_residence_id == posted_user_residence_id:
                meals_for_residence.append({
                    "day": meal_data.get("day"),
                    "breakfast": {
                        "main_meal": meal_data.get("breakfast_main_meal"),
                        "cakes": meal_data.get("breakfast_cakes"),
                        "image": meal_data.get("breakfast_image"),
                    },
                    "lunch": {
                        "protein": meal_data.get("lunch_protein"),
                        "salad": meal_data.get("lunch_salad"),
                        "main_meal": meal_data.get("lunch_main_meal"),
                        "dessert": meal_data.get("lunch_dessert"),
                        "image": meal_data.get("lunch_image"),
                    },
                    "dinner": {
                        "protein": meal_data.get("dinner_protein"),
                        "salad": meal_data.get("dinner_salad"),
                        "main_meal": meal_data.get("dinner_main_meal"),
                        "dessert": meal_data.get("dinner_dessert"),
                        "image": meal_data.get("dinner_image"),
                    }
                })
        
        if not meals_for_residence:
            return jsonify({"error": "No menu found for your residence for the selected day"}), 404

        return jsonify(meals_for_residence), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@canteen_blueprint.route('/addMenu', methods=['POST'])
@jwt_required()
def add_menu():
    try:
        user_id = get_jwt_identity()
        if not validate_id(user_id):
            return jsonify({"error": "Invalid authentication token"}), 401
        role_response = supabase.table('users').select('role').eq('id', str(user_id)).single().execute()
        if not role_response.data:
            return jsonify({"error": "User not found"}), 404
        
        user_role = role_response.data.get('role')
        if user_role != 'canteen' and user_role != 'director':
            return jsonify({"error": "Only canteen is allowed to add announcements"}), 403
        meal_data = request.get_json()

        required_fields = [
            "day", "lunch_protein", "lunch_salad", "lunch_main_meal", "lunch_dessert",
            "dinner_protein", "dinner_salad", "dinner_main_meal", "dinner_dessert",
            "breakfast_cakes", "breakfast_main_meal"
        ]

        for field in required_fields:
            if field not in meal_data:
                return jsonify({"error": f"{field} is required"}), 400

        lunch_image = request.files.get('lunch_image')
        dinner_image = request.files.get('dinner_image')
        breakfast_image = request.files.get('breakfast_image')

        lunch_image_url = None
        dinner_image_url = None
        breakfast_image_url = None

        if lunch_image and allowed_file(lunch_image.filename):
            lunch_image_url = upload_image_to_storage(lunch_image, 'canteen_images')
        if dinner_image and allowed_file(dinner_image.filename):
            dinner_image_url = upload_image_to_storage(dinner_image, 'canteen_images')
        if breakfast_image and allowed_file(breakfast_image.filename):
            breakfast_image_url = upload_image_to_storage(breakfast_image, 'canteen_images')

        meal_insert = {
            "day": meal_data["day"],
            "lunch_protein": meal_data["lunch_protein"],
            "lunch_salad": meal_data["lunch_salad"],
            "lunch_main_meal": meal_data["lunch_main_meal"],
            "lunch_dessert": meal_data["lunch_dessert"],
            "dinner_protein": meal_data["dinner_protein"],
            "dinner_salad": meal_data["dinner_salad"],
            "dinner_main_meal": meal_data["dinner_main_meal"],
            "dinner_dessert": meal_data["dinner_dessert"],
            "breakfast_cakes": meal_data["breakfast_cakes"],
            "breakfast_main_meal": meal_data["breakfast_main_meal"],
            "lunch_image": lunch_image_url,
            "dinner_image": dinner_image_url,
            "breakfast_image": breakfast_image_url,
            "user_id": user_id
        }

        response = supabase.table('canteen_menu').insert(meal_insert).execute()

        if not response.data:
            return jsonify({"error": "Failed to add menu"}), 500

        return jsonify({"message": "Menu added successfully!"}), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500



def upload_image_to_storage(image_file, bucket_name):
    try:
        filename = secure_filename(image_file.filename)

        file_path = f"{bucket_name}/{filename}"

        storage_response = supabase.storage.from_(bucket_name).upload(file_path, image_file)

        if storage_response.status_code != 200:
            raise Exception(f"Failed to upload image. {storage_response.text}")

        image_url = supabase.storage.from_(bucket_name).get_public_url(file_path)["publicURL"]

        return image_url

    except Exception as e:
        raise Exception(f"Image upload failed: {str(e)}")


@canteen_blueprint.route('/deleteMenu', methods=['POST'])
@jwt_required()
def delete_menu():
    try:
        user_id = str(get_jwt_identity())
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401
        
        meal_data = request.get_json()
        day = meal_data.get('day')
        if not day:
            return jsonify({"error": "Day parameter is required"}), 400

        menu_item = supabase.table('canteen_menu').select('*').eq('day', day).eq('is_deleted', False).single().execute()

        if not menu_item.data:
            return jsonify({"error": f"No menu found for the day: {day}"}), 404

        if menu_item.data.get('user_id') != user_id:
            return jsonify({"error": "You are not authorized to delete this menu"}), 403

        delete_response = supabase.table('canteen_menu').update({"is_deleted": True}).eq('day', day).execute()

        if not delete_response.data:
            return jsonify({"error": "Failed to delete menu"}), 500

        return jsonify({"message": "Menu deleted successfully!"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@canteen_blueprint.route('/editMenu', methods=['POST'])
@jwt_required()
def edit_menu():
    try:
        user_id = str(get_jwt_identity())
        if not user_id:
            return jsonify({"error": "Invalid authentication token"}), 401
        
        meal_data = request.get_json()
        day = meal_data.get('day')
        if not day:
            return jsonify({"error": "Day parameter is required"}), 400

        menu_item = supabase.table('canteen_menu').select('*').eq('day', day).eq('is_deleted', False).single().execute()

        if not menu_item.data:
            return jsonify({"error": f"No menu found for the day: {day}"}), 404

        if menu_item.data.get('user_id') != user_id:
            return jsonify({"error": "You are not authorized to edit this menu"}), 403

        updated_data = {key: meal_data[key] for key in meal_data if key != 'day'}

        lunch_image = request.files.get('lunch_image')
        dinner_image = request.files.get('dinner_image')
        breakfast_image = request.files.get('breakfast_image')

        if lunch_image and allowed_file(lunch_image.filename):
            updated_data['lunch_image'] = upload_image_to_storage(lunch_image, 'canteen_images')
        if dinner_image and allowed_file(dinner_image.filename):
            updated_data['dinner_image'] = upload_image_to_storage(dinner_image, 'canteen_images')
        if breakfast_image and allowed_file(breakfast_image.filename):
            updated_data['breakfast_image'] = upload_image_to_storage(breakfast_image, 'canteen_images')

        required_fields = [
            "lunch_protein", "lunch_salad", "lunch_main_meal", "lunch_dessert", 
            "dinner_protein", "dinner_salad", "dinner_main_meal", "dinner_dessert", 
            "breakfast_cakes", "breakfast_main_meal"
        ]

        for field in required_fields:
            if field not in updated_data:
                return jsonify({"error": f"{field} is required"}), 400

        updated_data["is_deleted"] = False
        update_response = supabase.table('canteen_menu').update(updated_data).eq('day', day).execute()

        if not update_response.data:
            return jsonify({"error": "Failed to update menu"}), 500

        return jsonify({"message": "Menu updated successfully!"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# def add_breakfast(meal_data):
#     try:
#         user_id = str(get_jwt_identity())
#         if not user_id:
#             return jsonify({"error": "Invalid authentication token"}), 401
        
#         day = meal_data.get('day')
#         breakfast_main_meal = meal_data.get('breakfast_main_meal')
#         breakfast_cakes = meal_data.get('breakfast_cakes')
#         breakfast_image = meal_data.get('breakfast_image')  # Updated to use meal_data
        
#         if not day or not breakfast_main_meal or not breakfast_cakes:
#             return jsonify({"error": "Day, breakfast main meal, and cakes are required"}), 400
        
#         existing_menu = supabase.table('canteen_menu').select('*').eq('day', day).eq('is_deleted', False).limit(1).execute()

#         breakfast_image_url = None
#         if breakfast_image:
#             filename = secure_filename(breakfast_image.filename)
#             file_path = f"canteen_images/{filename}"
#             storage_response = supabase.storage.from_("canteen_images").upload(file_path, breakfast_image)
#             if storage_response.status_code == 200:
#                 breakfast_image_url = supabase.storage.from_("canteen_images").get_public_url(file_path)["publicURL"]
#             else:
#                 return jsonify({"error": "Failed to upload image"}), 500

#         meal_insert = {
#             "day": day,
#             "breakfast_main_meal": breakfast_main_meal,
#             "breakfast_cakes": breakfast_cakes,
#             "breakfast_image": breakfast_image_url,
#             "user_id": user_id
#         }

#         if existing_menu.data:
#             update_response = supabase.table('canteen_menu').update(meal_insert).eq('day', day).execute()
#             if not update_response.data:
#                 return jsonify({"error": "Failed to update breakfast menu"}), 500
#             return jsonify({"message": "Breakfast menu updated successfully!"}), 200
#         else:
#             insert_response = supabase.table('canteen_menu').insert(meal_insert).execute()
#             if not insert_response.data:
#                 return jsonify({"error": "Failed to add breakfast menu"}), 500
#             return jsonify({"message": "Breakfast menu added successfully!"}), 201

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# def add_lunch(meal_data):
#     try:
#         user_id = str(get_jwt_identity())
#         if not user_id:
#             return jsonify({"error": "Invalid authentication token"}), 401

#         day = meal_data.get('day')
#         lunch_protein = meal_data.get('lunch_protein')
#         lunch_salad = meal_data.get('lunch_salad')
#         lunch_main_meal = meal_data.get('lunch_main_meal')
#         lunch_dessert = meal_data.get('lunch_dessert')
#         lunch_image = meal_data.get('lunch_image')  # Updated to use meal_data

#         if not day or not lunch_protein or not lunch_salad or not lunch_main_meal or not lunch_dessert:
#             return jsonify({"error": "Day, lunch protein, salad, main meal, and dessert are required"}), 400

#         existing_menu = supabase.table('canteen_menu').select('*').eq('day', day).eq('is_deleted', False).limit(1).execute()

#         lunch_image_url = None
#         if lunch_image:
#             filename = secure_filename(lunch_image.filename)
#             file_path = f"canteen_images/{filename}"
#             storage_response = supabase.storage.from_("canteen_images").upload(file_path, lunch_image)
#             if storage_response.status_code == 200:
#                 lunch_image_url = supabase.storage.from_("canteen_images").get_public_url(file_path)["publicURL"]
#             else:
#                 return jsonify({"error": "Failed to upload image"}), 500

#         meal_insert = {
#             "day": day,
#             "lunch_protein": lunch_protein,
#             "lunch_salad": lunch_salad,
#             "lunch_main_meal": lunch_main_meal,
#             "lunch_dessert": lunch_dessert,
#             "lunch_image": lunch_image_url,
#             "user_id": user_id
#         }

#         if existing_menu.data:
#             update_response = supabase.table('canteen_menu').update(meal_insert).eq('day', day).execute()
#             if not update_response.data:
#                 return jsonify({"error": "Failed to update lunch menu"}), 500
#             return jsonify({"message": "Lunch menu updated successfully!"}), 200
#         else:
#             insert_response = supabase.table('canteen_menu').insert(meal_insert).execute()
#             if not insert_response.data:
#                 return jsonify({"error": "Failed to add lunch menu"}), 500
#             return jsonify({"message": "Lunch menu added successfully!"}), 201

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# def add_dinner(meal_data):
#     try:
#         user_id = str(get_jwt_identity())
#         if not user_id:
#             return jsonify({"error": "Invalid authentication token"}), 401

#         day = meal_data.get('day')
#         dinner_protein = meal_data.get('dinner_protein')
#         dinner_salad = meal_data.get('dinner_salad')
#         dinner_main_meal = meal_data.get('dinner_main_meal')
#         dinner_dessert = meal_data.get('dinner_dessert')
#         dinner_image = meal_data.get('dinner_image')  

#         if not day or not dinner_protein or not dinner_salad or not dinner_main_meal or not dinner_dessert:
#             return jsonify({"error": "Day, dinner protein, salad, main meal, and dessert are required"}), 400

#         existing_menu = supabase.table('canteen_menu').select('*').eq('day', day).eq('is_deleted', False).limit(1).execute()

#         dinner_image_url = None
#         if dinner_image:
#             filename = secure_filename(dinner_image.filename)
#             file_path = f"canteen_images/{filename}"
#             storage_response = supabase.storage.from_("canteen_images").upload(file_path, dinner_image)
#             if storage_response.status_code == 200:
#                 dinner_image_url = supabase.storage.from_("canteen_images").get_public_url(file_path)["publicURL"]
#             else:
#                 return jsonify({"error": "Failed to upload image"}), 500

#         meal_insert = {
#             "day": day,
#             "dinner_protein": dinner_protein,
#             "dinner_salad": dinner_salad,
#             "dinner_main_meal": dinner_main_meal,
#             "dinner_dessert": dinner_dessert,
#             "dinner_image": dinner_image_url,
#             "user_id": user_id
#         }

#         if existing_menu.data:
#             update_response = supabase.table('canteen_menu').update(meal_insert).eq('day', day).execute()
#             if not update_response.data:
#                 return jsonify({"error": "Failed to update dinner menu"}), 500
#             return jsonify({"message": "Dinner menu updated successfully!"}), 200
#         else:
#             insert_response = supabase.table('canteen_menu').insert(meal_insert).execute()
#             if not insert_response.data:
#                 return jsonify({"error": "Failed to add dinner menu"}), 500
#             return jsonify({"message": "Dinner menu added successfully!"}), 201

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# def add_breakfast_helper(breakfast_data):
#     try:
#         response = add_breakfast(breakfast_data)  
#         return response
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# def add_lunch_helper(lunch_data):
#     try:
#         response = add_lunch(lunch_data)  
#         return response
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# def add_dinner_helper(dinner_data):
#     try:
#         response = add_dinner(dinner_data)  
#         return response
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @canteen_blueprint.route('/addWholeDayMenu', methods=['POST'])
# @jwt_required()
# def add_whole_day_menu():
#     try:
#         user_id = str(get_jwt_identity())
#         if not user_id:
#             return jsonify({"error": "Invalid authentication token"}), 401

#         menu_data = request.get_json()
#         if not menu_data:
#             return jsonify({"error": "Menu data is required"}), 400

#         breakfast_data = menu_data.get('breakfast')
#         lunch_data = menu_data.get('lunch')
#         dinner_data = menu_data.get('dinner')

#         if not breakfast_data or not lunch_data or not dinner_data:
#             return jsonify({"error": "Breakfast, lunch, and dinner data are required"}), 400

#         breakfast_response = add_breakfast_helper(breakfast_data)
#         if breakfast_response[1] != 200:
#             return breakfast_response

#         lunch_response = add_lunch_helper(lunch_data)
#         if lunch_response[1] != 200:
#             return lunch_response

#         dinner_response = add_dinner_helper(dinner_data)
#         if dinner_response[1] != 200:
#             return dinner_response

#         return jsonify({
#             "message": "Whole day menu added successfully!",
#             "breakfast": breakfast_response[0],
#             "lunch": lunch_response[0],
#             "dinner": dinner_response[0]
#         }), 201

#     except Exception as e:
#         return jsonify({"error": str(e)}), 500