from datetime import timedelta
import os
from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from routes.announcements import announcements_blueprint 
from routes.auth import auth_blueprint
from routes.events import events_blueprint
from routes.lost_items import lost_items_blueprint
from routes.profile import profile_blueprint
from routes.canteen import canteen_blueprint
from routes.maintenance import maintenance_blueprint
from routes.swap_room import room_swap_blueprint
from routes.rooms import rooms_blueprint

if os.path.exists('.env'):
    load_dotenv()

app = Flask(__name__)
CORS(app)

jwt_secret_key = os.getenv("JWT_SECRET_KEY", "your-jwt-secret-key")
app.config['JWT_SECRET_KEY'] = jwt_secret_key
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=1)
app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)
app.config['DEBUG'] = False

jwt = JWTManager(app)

app.register_blueprint(announcements_blueprint, url_prefix='/api/announcements')
app.register_blueprint(auth_blueprint, url_prefix='/api/auth')
app.register_blueprint(events_blueprint, url_prefix='/api/events')
app.register_blueprint(lost_items_blueprint, url_prefix='/api/lost_items')
app.register_blueprint(profile_blueprint, url_prefix='/api/profile')
app.register_blueprint(canteen_blueprint, url_prefix='/api/canteen')
app.register_blueprint(maintenance_blueprint, url_prefix='/api/maintenance')
app.register_blueprint(room_swap_blueprint, url_prefix='/api/room_swap')
app.register_blueprint(rooms_blueprint, url_prefix='/api/rooms')

@app.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    current_user = get_jwt_identity()
    new_access_token = create_access_token(identity=current_user)
    return jsonify(access_token=new_access_token)

@app.route('/protected', methods=['GET'])
@jwt_required()
def protected():
    current_user = get_jwt_identity()
    return jsonify(logged_in_as=current_user), 200

@app.route("/")
def home():
    return "Hello, World!"

if __name__ == '__main__':
    app.run(debug=True)