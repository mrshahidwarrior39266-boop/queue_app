from flask import Flask, jsonify, request, render_template

app = Flask(__name__, template_folder='templates', static_folder='static')

# --- DATA & SETTINGS ---
queue = []
processed_count = 0
BATCH_SIZE = 5

# New Control Variables
queue_limit = 50       # Default max people
is_active = True       # Is registration open?

class User:
    def __init__(self, name, phone):
        self.name = name
        self.phone = phone
        self.id = len(queue) + 1
        self.status = "waiting"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/admin')
def admin():
    return render_template('admin.html')

# --- API ROUTES ---

@app.route('/api/register', methods=['POST'])
def register():
    global queue_limit, is_active

    # 1. Check if Registration is Stopped
    if not is_active:
        return jsonify({"status": "error", "message": "Registration is currently PAUSED by Admin."}), 403

    # 2. Check if Limit Reached
    if len(queue) >= queue_limit:
        return jsonify({"status": "error", "message": "Daily limit reached! Queue is full."}), 403

    data = request.json
    new_user = User(data['name'], data['phone'])
    queue.append(new_user)
    
    est_wait = (len(queue) - 1 - processed_count) * 5
    if est_wait < 0: est_wait = 0
    
    return jsonify({
        "status": "success", 
        "token": new_user.id, 
        "message": f"Registered! Wait: {est_wait} mins."
    })

@app.route('/api/status', methods=['GET'])
def get_status():
    global processed_count, queue_limit, is_active
    
    current_batch_start = (processed_count // BATCH_SIZE) * BATCH_SIZE
    current_batch = queue[current_batch_start : current_batch_start + BATCH_SIZE]
    next_batch = queue[current_batch_start + BATCH_SIZE : current_batch_start + (2*BATCH_SIZE)]
    
    return jsonify({
        "current_batch": [vars(u) for u in current_batch],
        "next_batch": [vars(u) for u in next_batch],
        "processed_count": processed_count,
        "total_waiting": len(queue) - processed_count,
        "total_in_queue": len(queue),
        # Send settings to UI
        "limit": queue_limit,
        "is_active": is_active
    })

@app.route('/api/complete', methods=['POST'])
def complete_user():
    global processed_count
    if processed_count < len(queue):
        queue[processed_count].status = "completed"
        processed_count += 1
        
        # Notify logic (3rd person in batch)
        if processed_count % BATCH_SIZE == 3:
            return jsonify({"status": "success", "message": "User done. ALERT NEXT BATCH!"})
            
        return jsonify({"status": "success", "message": "User marked as completed."})
    else:
        return jsonify({"status": "error", "message": "No one left in queue."})

# --- NEW: CONTROL ENDPOINT ---
@app.route('/api/control', methods=['POST'])
def control_queue():
    global queue, processed_count, queue_limit, is_active
    
    action = request.json.get('action')
    value = request.json.get('value')

    if action == 'toggle_active':
        is_active = not is_active
        status = "Open" if is_active else "Closed"
        return jsonify({"message": f"Queue is now {status}"})
    
    elif action == 'set_limit':
        queue_limit = int(value)
        return jsonify({"message": f"Limit set to {queue_limit}"})

    elif action == 'reset':
        queue = []
        processed_count = 0
        is_active = True
        return jsonify({"message": "SYSTEM RESET SUCCESSFUL"})

    return jsonify({"error": "Invalid action"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)