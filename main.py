from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, HTTPException, Header
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import random, asyncio, uuid, time, hashlib

app = FastAPI(title="KrikBuzz Live")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def make_card(players):
    return [{"name": p, "runs": 0, "balls": 0, "out": ""} for p in players]

def make_bowlers(names):
    return [{"name": n, "balls": 0, "runs": 0, "wickets": 0} for n in names]

seq = 0
events = []
users = {}
tokens = {}
predictions = []
chat_messages = []
chat_times = {}
clients = set()
over_runs = {}

def reset_match():
    global innings, target, batting, runs, wickets, balls, commentary, this_over, bowling_card, bowler, players, scorecard, striker, non_striker, next_player
    innings = 1
    target = None
    batting = "IND"
    runs, wickets, balls = 0, 0, 0
    commentary = ["Match start ayindi"]
    this_over = []
    bowling_card = make_bowlers(["Starc", "Hazlewood", "Cummins", "Zampa", "Maxwell"])
    bowler = bowling_card[0]
    players = ["Rohit", "Gill", "Kohli", "Iyer", "Rahul", "Hardik", "Jadeja", "Axar", "Kuldeep", "Bumrah", "Siraj"]
    scorecard = make_card(players)
    striker, non_striker = scorecard[0], scorecard[1]
    next_player = 2

reset_match()

def start_chase():
    global innings, target, batting, runs, wickets, balls, this_over, bowling_card, bowler, players, scorecard, striker, non_striker, next_player
    innings = 2
    target = runs + 1
    batting = "AUS"
    runs, wickets, balls = 0, 0, 0
    this_over = []
    bowling_card = make_bowlers(["Bumrah", "Siraj", "Hardik", "Kuldeep", "Jadeja"])
    bowler = bowling_card[0]
    players = ["Head", "Warner", "Smith", "Labuschagne", "Maxwell", "Stoinis", "Carey", "Cummins", "Starc", "Zampa", "Hazlewood"]
    scorecard = make_card(players)
    striker, non_striker = scorecard[0], scorecard[1]
    next_player = 2
    commentary.insert(0, f"Innings Break! AUS target {target}")

def bucket_of(r):
    return "0-5" if r <= 5 else "6-10" if r <= 10 else "11+"

def resolve_predictions():
    over_no = (balls - 1) // 6 + 1
    total = over_runs.get((innings, over_no), 0)
    for p in predictions:
        if not p["resolved"] and p["innings"] == innings and p["over"] == over_no:
            p["resolved"] = True
            p["actual"] = total
            user = users[p["email"]]
            if p["bucket"] == bucket_of(total):
                user["streak"] += 1
                gained = 10 + (user["streak"] - 1) * 2
                user["points"] += gained
                p["points"] = gained
            else:
                user["streak"] = 0
                p["points"] = 0

def advance_ball():
    global runs, wickets, balls, striker, non_striker, next_player, this_over, bowler, seq
    finished = wickets >= 10 or balls >= 300 or (innings == 2 and target and runs >= target)
    if finished and innings == 1:
        start_chase()
        finished = False
    elif finished:
        reset_match()
        finished = False
    if balls % 6 == 0:
        this_over = []
        bowler = bowling_card[(balls // 6) % len(bowling_card)]
    ball = random.choice([0, 1, 1, 1, 2, 4, 6, "W"])
    balls += 1
    seq += 1
    striker["balls"] += 1
    bowler["balls"] += 1
    this_over.append(str(ball))
    over = f"{(balls - 1) // 6}.{(balls - 1) % 6 + 1}"
    over_no = (balls - 1) // 6 + 1
    run_val = 0 if ball == "W" else ball
    over_runs[(innings, over_no)] = over_runs.get((innings, over_no), 0) + run_val
    if ball == "W":
        wickets += 1
        bowler["wickets"] += 1
        striker["out"] = f"b {bowler['name']}"
        text = f"{over} - {bowler['name']} to {striker['name']}, WICKET! {batting} {runs}/{wickets}"
        commentary.insert(0, text)
        if next_player < len(scorecard):
            striker = scorecard[next_player]
            next_player += 1
    else:
        runs += ball
        striker["runs"] += ball
        bowler["runs"] += ball
        extra = ", FOUR!" if ball == 4 else ", SIX!" if ball == 6 else ""
        text = f"{over} - {bowler['name']} to {striker['name']}, {ball} run(s){extra} {batting} {runs}/{wickets}"
        commentary.insert(0, text)
        if ball % 2 == 1:
            striker, non_striker = non_striker, striker
    if balls % 6 == 0:
        striker, non_striker = non_striker, striker
        resolve_predictions()
    if wickets >= 10:
        resolve_predictions()
    event = {"type": "ball", "seq": seq, "matchId": "demo", "match_id": "demo", "innings": innings, "over": over, "ball": str(ball), "runs": run_val, "wicket": ball == "W", "score": f"{runs}/{wickets}", "total_runs": runs, "wickets": wickets, "balls": balls, "batting": batting, "commentary": text}
    events.append(event)
    del events[:-1000]
    return event

async def broadcast(event):
    dead = []
    for ws in list(clients):
        try:
            await ws.send_json(event)
        except Exception:
            dead.append(ws)
    for ws in dead:
        clients.discard(ws)

async def simulator():
    while True:
        await asyncio.sleep(3)
        await broadcast(advance_ball())

@app.on_event("startup")
async def startup():
    asyncio.create_task(simulator())

def current_user(authorization):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Login required")
    email = tokens.get(authorization[7:])
    if not email:
        raise HTTPException(401, "Invalid token")
    return users[email]

def public_user(u):
    return {"id": u["id"], "email": u["email"], "name": u["name"], "role": u["role"], "points": u["points"], "streak": u["streak"]}

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.post("/api/auth/signup")
async def signup(request: Request):
    data = await request.json()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    if not email or not password:
        raise HTTPException(422, "Email and password required")
    if email in users:
        raise HTTPException(400, "User already exists")
    role = "admin" if data.get("role") == "admin" or email.startswith("admin@") else "fan"
    user = {"id": len(users) + 1, "email": email, "name": data.get("name") or email.split("@")[0], "role": role, "points": 0, "streak": 0, "password": hashlib.sha256(password.encode()).hexdigest()}
    users[email] = user
    token = str(uuid.uuid4())
    tokens[token] = email
    return {"token": token, "user": public_user(user)}

@app.post("/api/auth/login")
async def login(request: Request):
    data = await request.json()
    email = str(data.get("email", "")).strip().lower()
    user = users.get(email)
    if not user or user["password"] != hashlib.sha256(str(data.get("password", "")).encode()).hexdigest():
        raise HTTPException(401, "Invalid email or password")
    token = str(uuid.uuid4())
    tokens[token] = email
    return {"token": token, "user": public_user(user)}

@app.post("/api/reset")
def reset():
    reset_match()
    return {"status": "reset"}

@app.get("/api/matches")
def matches():
    overs = f"{balls // 6}.{balls % 6}"
    crr = round(runs / (balls / 6), 2) if balls else 0
    rrr = round((target - runs) / ((300 - balls) / 6), 2) if innings == 2 and balls < 300 and runs < target else 0
    if innings == 2 and runs >= target:
        status, info = "Finished", f"AUS won by {10 - wickets} wickets"
    elif innings == 2 and (wickets >= 10 or balls >= 300):
        status, info = "Finished", f"IND won by {target - 1 - runs} runs"
    elif innings == 2:
        status, info = "Live", f"AUS need {target - runs} runs in {300 - balls} balls | Target {target}"
    else:
        status, info = "Live", "1st Innings"
    if innings == 1:
        ind_prob = min(85, max(15, int(crr * 9 - wickets * 4))) if balls > 12 else 50
    elif runs >= target:
        ind_prob = 0
    elif wickets >= 10 or balls >= 300:
        ind_prob = 100
    else:
        ind_prob = min(95, max(5, int(rrr * 10)))
    return [
        {"id": "demo", "team1": "IND", "team2": "AUS", "batting": batting, "score": f"{runs}/{wickets}", "runs": runs, "wickets": wickets, "overs": overs, "crr": crr, "rrr": rrr, "status": status, "info": info, "target": target, "innings": innings, "seq": seq, "ind_prob": ind_prob, "aus_prob": 100 - ind_prob, "striker": striker, "non_striker": non_striker, "bowler": bowler["name"], "this_over": this_over, "scorecard": scorecard, "bowling_card": bowling_card, "commentary": commentary[:10]},
        {"id": "2", "team1": "CSK", "team2": "MI", "batting": "CSK", "score": "Yet to bat", "overs": "0", "crr": 0, "status": "Upcoming", "info": "Match starts 7:30 PM", "ind_prob": 50, "aus_prob": 50, "striker": None, "non_striker": None, "bowler": "", "this_over": [], "scorecard": [], "bowling_card": [], "commentary": []}
    ]

@app.get("/api/matches/{match_id}/balls")
def get_balls(match_id: str, since: int = 0):
    if match_id not in ("demo", "1"):
        raise HTTPException(404, "Match not found")
    return [e for e in events if e["seq"] > since]

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    since = int(ws.query_params.get("since", 0) or 0)
    for e in events:
        if e["seq"] > since:
            await ws.send_json(e)
    clients.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        clients.discard(ws)

@app.post("/api/matches/{match_id}/predictions")
async def create_prediction(match_id: str, request: Request, authorization: str = Header(None)):
    user = current_user(authorization)
    data = await request.json()
    bucket = data.get("bucket")
    if bucket not in ("0-5", "6-10", "11+"):
        raise HTTPException(422, "Bucket must be 0-5, 6-10 or 11+")
    over_no = int(data.get("over") or data.get("overNumber") or (balls // 6 + 1))
    pred = {"id": len(predictions) + 1, "matchId": match_id, "userId": user["id"], "email": user["email"], "bucket": bucket, "over": over_no, "innings": innings, "resolved": False, "points": 0}
    predictions.append(pred)
    return pred

@app.get("/api/matches/{match_id}/predictions")
def list_predictions(match_id: str):
    return predictions

@app.get("/api/matches/{match_id}/leaderboard")
def leaderboard(match_id: str):
    rows = [{"userId": u["id"], "email": u["email"], "name": u["name"], "points": u["points"], "streak": u["streak"]} for u in users.values()]
    return sorted(rows, key=lambda x: x["points"], reverse=True)

ABUSE = ["idiot", "stupid", "hate", "abuse", "fool", "useless"]

@app.post("/api/matches/{match_id}/chat")
async def post_chat(match_id: str, request: Request, authorization: str = Header(None)):
    user = current_user(authorization)
    data = await request.json()
    message = str(data.get("message") or data.get("text") or "").strip()
    if not message:
        raise HTTPException(422, "Message required")
    if any(w in message.lower() for w in ABUSE):
        raise HTTPException(422, "Message blocked by moderation")
    now = time.time()
    times = [t for t in chat_times.get(user["email"], []) if now - t < 10]
    if len(times) >= 5:
        raise HTTPException(429, "Rate limit: 5 messages per 10 seconds")
    times.append(now)
    chat_times[user["email"]] = times
    msg = {"id": len(chat_messages) + 1, "matchId": match_id, "userId": user["id"], "email": user["email"], "name": user["name"], "message": message, "text": message}
    chat_messages.append(msg)
    await broadcast({"type": "chat", **msg})
    return msg

@app.get("/api/matches/{match_id}/chat")
def get_chat(match_id: str):
    return chat_messages[-50:]

@app.post("/api/matches/{match_id}/ask")
async def ask(match_id: str, request: Request):
    data = await request.json()
    q = str(data.get("question") or "").lower()
    if "score" in q or "runs" in q:
        ans = f"{batting} are {runs}/{wickets} after {balls // 6}.{balls % 6} overs."
    elif "win" in q or "probability" in q:
        ans = f"Based on run rate {round(runs/(balls/6),2) if balls else 0} and {wickets} wickets down, the match is balanced with {batting} batting."
    elif "target" in q:
        ans = f"The target is {target}." if target else "This is the first innings, so there is no target yet."
    elif "striker" in q or "batting" in q:
        ans = f"{striker['name']} is on strike with {striker['runs']} runs from {striker['balls']} balls."
    else:
        ans = f"Right now {batting} are {runs}/{wickets} in {balls // 6}.{balls % 6} overs. Latest: {commentary[0] if commentary else 'match starting'}"
    return {"answer": ans}

@app.post("/api/matches/{match_id}/simulate")
async def simulate(match_id: str, request: Request, authorization: str = Header(None)):
    user = current_user(authorization)
    if user["role"] != "admin":
        raise HTTPException(403, "Admin only")
    try:
        data = await request.json()
    except Exception:
        data = {}
    count = min(int(data.get("balls") or data.get("count") or 1), 300)
    made = []
    for _ in range(count):
        event = advance_ball()
        made.append(event)
        await broadcast(event)
    return {"status": "ok", "balls": made, "seq": seq}

@app.get("/")
def home():
    return FileResponse("index.html")
