from flask import Flask, render_template, request, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_socketio import SocketIO, emit, join_room, leave_room
import sqlite3
import hashlib
import requests
import random
import string
import os

app = Flask(__name__)
# IMPORTANT: secret key is needed for session
app.secret_key = "your_strong_secret_key_here"

# Initialize SocketIO
socketio = SocketIO(app)

# ---------------- GAME SETTINGS ----------------
choices = ["rock", "paper", "scissors"]
emojis = {"rock": "🪨", "paper": "📄", "scissors": "✂️"}

# ---------------- STATE MANAGEMENT ----------------
# In a production app, use Redis. For this simple local/demo, memory is fine.
# Structure:
# ROOMS = {
#     "ABCD": {
#         "p1": "username1",
#         "p2": "username2",
#         "p1_sid": "socket_id_1",
#         "p2_sid": "socket_id_2",
#         "p1_move": None,
#         "p2_move": None,
#         "score_p1": 0,
#         "score_p2": 0,
#         "ties": 0,
#         "current_round": 1
#     }
# }
ROOMS = {}

# ---------------- DATABASE ----------------
def init_db():
    with sqlite3.connect("users.db") as conn:
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                high_score INTEGER DEFAULT 0,
                best_streak INTEGER DEFAULT 0
            )
        """)
        conn.commit()

def get_user(username):
    with sqlite3.connect("users.db") as conn:
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=?", (username,))
        return c.fetchone()

def update_streak_db(username, streak):
    if not username: return
    with sqlite3.connect("users.db") as conn:
        # Only update if new streak is higher than stored best_streak
        conn.execute("UPDATE users SET best_streak = ? WHERE username = ? AND best_streak < ?", (streak, username, streak))

def get_badge(streak):
    if streak >= 10: return "💎 Diamond"
    if streak >= 5: return "🥇 Gold"
    if streak >= 3: return "🥈 Silver"
    return "🪵 Rookie"

# ---------------- AUTH & BREACH CHECK (No Changes) ----------------
def check_password_breach(password):
    sha1 = hashlib.sha1(password.encode()).hexdigest().upper()
    prefix, suffix = sha1[:5], sha1[5:]
    try:
        res = requests.get(f"https://api.pwnedpasswords.com/range/{prefix}", timeout=2)
        if res.status_code != 200: return 0
        for line in res.text.splitlines():
            h, count = line.split(":")
            if h == suffix: return int(count)
    except:
        return 0
    return 0

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        if not username or not password:
            flash("Username and password are required!", "error")
            return render_template("signup.html")
        if check_password_breach(password) > 0:
            flash("Password found in data breach!", "error")
            return render_template("signup.html")
        hashed = generate_password_hash(password)
        try:
            with sqlite3.connect("users.db") as conn:
                conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed))
            flash("Signup successful!", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username already exists!", "error")
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        user = get_user(username)
        if user and check_password_hash(user[2], password):
            session.clear()
            session["username"] = username
            return redirect(url_for("index"))
        flash("Invalid credentials", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/profile")
def profile():
    if "username" not in session: return redirect(url_for("login"))
    user = get_user(session["username"])
    # Note: Stats in DB are "Offline/Overall" stats. Online session stats are ephemeral in room.
    return render_template("profile.html", 
        username=user[1], high_score=user[3], best_streak=user[4], 
        badge=get_badge(user[4]),
        wins=0, losses=0, ties=0, current_streak=0) # Reset session stats for now

# ----------------- SOCKET.IO GAME LOGIC -----------------

@app.route("/", methods=["GET"])
def index():
    if "username" not in session: return redirect(url_for("login"))
    user = get_user(session["username"])
    # user[3] = high_score, user[4] = best_streak
    return render_template("index.html", 
        username=session["username"],
        high_score=user[3],
        best_streak=user[4],
        badge=get_badge(user[4])
    )

def generate_room_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))

@socketio.on('create_game')
def handle_create_game(data):
    username = session.get('username')
    if not username: return
    
    room_code = generate_room_code()
    while room_code in ROOMS:
        room_code = generate_room_code()
        
    ROOMS[room_code] = {
        'p1': username, 'p2': None,
        'p1_sid': request.sid, 'p2_sid': None,
        'p1_move': None, 'p2_move': None,
        'score_p1': 0, 'score_p2': 0, 'ties': 0,
        'p1_streak': 0, 'p2_streak': 0
    }
    
    join_room(room_code)
    emit('game_created', {'room': room_code})

@socketio.on('join_game')
def handle_join_game(data):
    username = session.get('username')
    room = data.get('room').upper().strip()
    
    if not username: return
    
    if room not in ROOMS:
        emit('error_message', {'msg': 'Room not found!'})
        return
        
    game = ROOMS[room]
    
    # Check if already full
    if game['p2'] and game['p2'] != username:
        emit('error_message', {'msg': 'Room is full!'})
        return
        
    # Join logic
    if game['p1'] == username:
        # Re-joining as host (refresh)
        game['p1_sid'] = request.sid
        join_room(room)
        emit('player_joined', {'p1': game['p1'], 'p2': game['p2'], 'room': room}, room=room)
        
    elif not game['p2'] or game['p2'] == username:
        # Joining as P2
        game['p2'] = username
        game['p2_sid'] = request.sid
        join_room(room)
        emit('player_joined', {'p1': game['p1'], 'p2': game['p2'], 'room': room}, room=room)
        emit('game_ready', {'msg': 'Both players connected!'}, room=room)

@socketio.on('make_move')
def handle_move(data):
    room = data.get('room')
    move = data.get('move')
    username = session.get('username')
    
    print(f"DEBUG: Move received from {username} in room {room}: {move}")

    if room not in ROOMS: 
        print(f"DEBUG: Room {room} not found in ROOMS: {list(ROOMS.keys())}")
        return
    game = ROOMS[room]
    
    if move not in choices: return
    
    is_p1 = (username == game['p1'])
    is_p2 = (username == game['p2'])
    
    print(f"DEBUG: Player check - User: {username}, P1: {game['p1']}, P2: {game['p2']}")
    
    if is_p1:
        game['p1_move'] = move
        print(f"DEBUG: P1 moved. State: {game}")
        emit('opponent_moved', {'player': 'p1'}, room=room, include_self=False)
        emit('wait_opponent', {'msg': 'Waiting for opponent...'}, to=request.sid)
        
    elif is_p2:
        game['p2_move'] = move
        print(f"DEBUG: P2 moved. State: {game}")
        emit('opponent_moved', {'player': 'p2'}, room=room, include_self=False)
        emit('wait_opponent', {'msg': 'Waiting for opponent...'}, to=request.sid)

    # Check if both moved
    if game['p1_move'] and game['p2_move']:
        print("DEBUG: Both players moved! Evaluating round.")
        evaluate_round(room)

def evaluate_round(room):
    game = ROOMS[room]
    p1m = game['p1_move']
    p2m = game['p2_move']
    
    result = ""
    winner = None
    
    if p1m == p2m:
        result = "It's a Tie!"
        game['ties'] += 1
    elif (p1m == "rock" and p2m == "scissors") or \
         (p1m == "paper" and p2m == "rock") or \
         (p1m == "scissors" and p2m == "paper"):
        result = f"{game['p1']} Wins!"
        winner = "p1"
        game['score_p1'] += 1
        
        # Streak Logic
        game['p1_streak'] = game.get('p1_streak', 0) + 1
        game['p2_streak'] = 0
        update_streak_db(game['p1'], game['p1_streak'])
        
    else:
        result = f"{game['p2']} Wins!"
        winner = "p2"
        game['score_p2'] += 1
        
        # Streak Logic
        game['p2_streak'] = game.get('p2_streak', 0) + 1
        game['p1_streak'] = 0
        update_streak_db(game['p2'], game['p2_streak'])
        
    # Send results
    emit('round_result', {
        'p1_move': p1m, 'p2_move': p2m,
        'p1_emoji': emojis[p1m], 'p2_emoji': emojis[p2m],
        'result': result,
        'score_p1': game['score_p1'],
        'score_p2': game['score_p2'],
        'ties': game['ties'],
        'winner': winner
    }, room=room)
    
    # Reset moves
    game['p1_move'] = None
    game['p2_move'] = None

@socketio.on('leave_game')
def handle_leave(data):
    username = session.get('username')
    room = data.get('room')
    if room in ROOMS:
        emit('player_left', {'msg': f"{username} ended the game!"}, room=room)
        del ROOMS[room] # Clean up room

@socketio.on('disconnect')
def handle_disconnect():
    sid = request.sid
    # Search for room with this sid
    rooms_to_delete = []
    for room, game in ROOMS.items():
        if game['p1_sid'] == sid:
            emit('player_left', {'msg': f"{game['p1']} has left the game!"}, room=room)
            rooms_to_delete.append(room)
        elif game['p2_sid'] == sid:
            emit('player_left', {'msg': f"{game['p2']} has left the game!"}, room=room)
            rooms_to_delete.append(room)
    
    # Clean up empty rooms
    for room in rooms_to_delete:
        if room in ROOMS: del ROOMS[room]

if __name__ == "__main__":
    init_db()
    # Use socketio.run instead of app.run
    socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)
