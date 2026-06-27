from flask import Flask, render_template, request, jsonify
import json
from datetime import datetime, timedelta
import os

app = Flask(__name__)
DATA_FILE = 'data.json'

# הסדר הקבוע של הטיולים: 2 של ינאי, 1 של נויה
TURN_SEQUENCE = ['ינאי', 'נויה', 'ינאי']

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"walks": [], "turn_index": 0, "swap_request": None}
    
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
        # ודא שהנתונים החדשים קיימים גם אם הקובץ ישן
        if "turn_index" not in data: data["turn_index"] = 0
        if "swap_request" not in data: data["swap_request"] = None
        return data

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

@app.route('/')
def index():
    return render_template('index.html')

# שולח לטלפון את כל הנתונים, כולל של מי התור עכשיו ואם יש בקשת החלפה
@app.route('/api/get_state', methods=['GET'])
def get_state():
    db = load_data()
    next_user = TURN_SEQUENCE[db["turn_index"]]
    return jsonify({
        "walks": db['walks'],
        "next_user": next_user,
        "swap_request": db["swap_request"]
    })

# הוספת טיול
@app.route('/api/add_walk', methods=['POST'])
def add_walk():
    data = request.json
    db = load_data()
    now = datetime.now()
    next_walk_time = now + timedelta(hours=6)
    
    # הטיול הבא עובר לאדם הבא בתור
    db["turn_index"] = (db["turn_index"] + 1) % 3
    next_user_expected = TURN_SEQUENCE[db["turn_index"]]
    
    new_walk = {
        "user": data['user'],
        "time": now.strftime("%H:%M"),
        "date": now.strftime("%d/%m/%Y"),
        "pee": data['pee'],
        "poop": data['poop'],
        "next_expected": next_walk_time.strftime("%H:%M"),
        "next_user_expected": next_user_expected
    }
    
    db['walks'].insert(0, new_walk)
    db["swap_request"] = None # איפוס בקשות החלפה אם היו
    save_data(db)
    
    return jsonify({"status": "success"})

# יצירת בקשת החלפה
@app.route('/api/request_swap', methods=['POST'])
def request_swap():
    data = request.json
    db = load_data()
    db["swap_request"] = {
        "from_user": data["from_user"],
        "to_user": data["to_user"]
    }
    save_data(db)
    return jsonify({"status": "success"})

# אישור בקשת החלפה
@app.route('/api/approve_swap', methods=['POST'])
def approve_swap():
    db = load_data()
    if db["swap_request"]:
        to_user = db["swap_request"]["to_user"]
        # מעביר את התור למי שהסכים
        if to_user in TURN_SEQUENCE:
            db["turn_index"] = TURN_SEQUENCE.index(to_user)
        db["swap_request"] = None
        save_data(db)
    return jsonify({"status": "success"})

# ביטול/דחיית בקשת החלפה
@app.route('/api/cancel_swap', methods=['POST'])
def cancel_swap():
    db = load_data()
    db["swap_request"] = None
    save_data(db)
    return jsonify({"status": "success"})

if __name__ == '__main__':
    # Render מביאה לנו את הפורט כמשתנה סביבה, אם הוא לא קיים נשתמש ב-5000
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)

app.run(host='0.0.0.0', debug=True)