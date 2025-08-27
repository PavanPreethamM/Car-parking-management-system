from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from datetime import datetime
import pymongo
import os

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this to a secure secret key

# MongoDB connection
MONGODB_URI = "mongodb://localhost:27017/"
client = pymongo.MongoClient(MONGODB_URI)
db = client['parking_system']
vehicles = db['vehicles']

# Admin password
ADMIN_PASSWORD = "1234"

@app.route('/')
def index():
    if 'authenticated' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        password = request.form.get('password')
        if password == ADMIN_PASSWORD:
            session['authenticated'] = True
            return redirect(url_for('index'))
        return render_template('login.html', error="Invalid password")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('authenticated', None)
    return redirect(url_for('login'))

@app.route('/api/vehicles', methods=['GET'])
def get_vehicles():
    if 'authenticated' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    parked_vehicles = list(vehicles.find({"exit_time": None}))
    for vehicle in parked_vehicles:
        vehicle['_id'] = str(vehicle['_id'])
        vehicle['entry_time'] = vehicle['entry_time'].strftime("%Y-%m-%d %H:%M:%S")
    return jsonify(parked_vehicles)

@app.route('/api/vehicles', methods=['POST'])
def add_vehicle():
    if 'authenticated' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    vehicle_no = request.json.get('vehicle_no').upper()
    
    # Check if vehicle already exists
    existing_vehicle = vehicles.find_one({
        "vehicle_no": vehicle_no,
        "exit_time": None
    })
    
    if existing_vehicle:
        return jsonify({"error": "Vehicle already parked"}), 400
    
    vehicle_data = {
        "vehicle_no": vehicle_no,
        "entry_time": datetime.now(),
        "exit_time": None
    }
    
    vehicles.insert_one(vehicle_data)
    return jsonify({"message": "Vehicle added successfully"})

@app.route('/api/vehicles/<vehicle_no>/exit', methods=['POST'])
def record_exit(vehicle_no):
    if 'authenticated' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    vehicle = vehicles.find_one({
        "vehicle_no": vehicle_no.upper(),
        "exit_time": None
    })
    
    if not vehicle:
        return jsonify({"error": "Vehicle not found or already exited"}), 404
    
    exit_time = datetime.now()
    duration = exit_time - vehicle['entry_time']
    hours = duration.total_seconds() / 3600
    
    vehicles.update_one(
        {"_id": vehicle['_id']},
        {"$set": {"exit_time": exit_time}}
    )
    
    return jsonify({
        "message": "Exit recorded successfully",
        "duration": f"{hours:.2f} hours"
    })

if __name__ == '__main__':
    app.run(debug=True) 