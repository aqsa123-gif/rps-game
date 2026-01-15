# Multiplayer Rock-Paper-Scissors: A Beginner's Guide

Welcome to the documentation for your Multiplayer Rock-Paper-Scissors game! This guide is designed to help you understand *how* your game works, the technologies behind it, and the logic that makes it tick.

---

## 1. The Big Picture

Your game is a **Real-Time Web Application**. Unlike standard websites that only load when you refresh, your game maintains a constant connection between the player's browser and your server, allowing for instant updates (like when an opponent joins or makes a move).

### Architecture Diagram

```mermaid
graph TD
    User[Player's Browser] <-->|Socket.IO Connection| Server[Python Flask Server]
    Server <-->|Reads/Writes| DB[(SQLite Database)]
    
    subgraph "Frontend (The Interface)"
        HTML[index.html]
        CSS[Styles]
        JS[JavaScript Logic]
    end
    
    subgraph "Backend (The Brain)"
        App[app.py]
        Rooms[Memory: Active Games]
    end
```

---

## 2. Technologies & Tools Used

Here is the "Tech Stack" you used to build this:

| Technology | Role | Why use it? |
|:---:|:---:|:---|
| **Python** | Backend Language | Easy to read, powerful, and handles the logic. |
| **Flask** | Web Framework | A lightweight tool to creates the web server (handles URLs like `/login`). |
| **Flask-SocketIO** | Real-Time Library | The magic that allows instantaneous two-way communication (no page refreshes!). |
| **Flask-Session** | Session Management | (Implicitly used) Handles user logins and keeping them logged in. |
| **SQLite** | Database | A simple file-based database to store users and high scores permanently. |
| **HTML/CSS** | Frontend Structure/Style | HTML creates the buttons/text; CSS makes it look "Glassy" and modern. |
| **JavaScript** | Frontend Logic | Runs in the browser to handle clicks and talk to the server. |

---

## 3. Important Files Explained

### 📄 `app.py` (The Brain)
This is the most important file. It does two main things:
1.  **Handles Web Pages (HTTP)**: Serves the login page, signup page, and game page.
2.  **Handles Game Events (WebSockets)**: Listens for "Create Game", "Join Game", and "Make Move" messages.

**Key Variable:**
- `ROOMS = {}`: This is a dictionary acting as short-term memory. It stores all active games happening right now.
   ```python
   # Example of what's inside ROOMS
   "ABCD": {
       "p1": "Alice",
       "p2": "Bob",
       "p1_move": "rock",  # Waiting for Bob...
       "p2_move": None,
       "score_p1": 1,
       "score_p2": 0
   }
   ```

### 📄 `users.db` & `init_db.py` (The Long-Term Memory)
- `users.db` is a file where user accounts represent rows in a table.
- `init_db.py` is a script you ran *once* to create this empty file and set up the table columns (id, username, password, high_score).

### 📄 `Templates/index.html` (The Face)
This file contains the UI. It switches between views (Lobby -> Waiting Room -> Game) using JavaScript (`showView()`).
- It uses the **Socket.IO Client Library** (`<script src="...socket.io..."></script>`) to phone home to your python server.

---

## 4. Understanding the Logic (Step-by-Step)

Here is what happens "under the hood" when you play:

### Phase 1: Connection
1.  **User opens page**: The browser loads `index.html`.
2.  **JS connects**: `const socket = io();` establishes a permanent line to the server.
3.  **Server accepts**: `app.py` sees the connection.

### Phase 2: Starting a Game
1.  **Player 1 clicks "Create"**:
    -   Frontend sends `emit('create_game')`.
    -   Backend generates a random code (e.g., "XY12"), creates an entry in `ROOMS`, and puts Player 1 in "Room XY12".
2.  **Player 2 joins**:
    -   Enters code "XY12".
    -   Backend checks `ROOMS`, sees it exists, and adds Player 2.
    -   Backend notifies **both** players: `emit('game_start')`.

### Phase 3: The Move (The Tricky Part)
This is where logic is crucial to prevent cheating or bugs.
1.  **Player 1 picks Rock**:
    -   Frontend sends "rock" to server.
    -   **Server**: "Okay, I saved Player 1's move. Has Player 2 moved? No. Wait."
    -   Server tells Player 1: "Waiting for opponent..."
    -   Server tells Player 2: "Opponent has moved!" (but doesn't say *what*).
2.  **Player 2 picks Scissors**:
    -   Frontend sends "scissors" to server.
    -   **Server**: "Okay, I saved Player 2's move. Both have moved! Let's judge."
    -   **Server Logic**: Rock beats Scissors. Player 1 wins.
    -   **Server**: Sends `round_result` to **both** players with the winner and updated scores.

---

## 5. What to Learn Next?

As a beginner, here is your roadmap to leveling up:

1.  **Database**: Currently, we use SQLite. Try learning **PostgreSQL** for "real world" apps.
2.  **Frontend Frameworks**: You used "Vanilla JS" (raw JavaScript). Modern developers use **React** or **Vue.js** to make managing the UI easier.
3.  **Deployment**: Try hosting this on the web (e.g., using **Render** or **PythonAnywhere**) so your friends can actually join from their own computers!
