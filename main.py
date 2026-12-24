from fastapi import FastAPI
from fastapi.responses import FileResponse
import random

app = FastAPI(title="KrikBuzz Live")

def make_card(players):
    return [{"name": p, "runs": 0, "balls": 0, "out": ""} for p in players]

def make_bowlers(names):
    return [{"name": n, "balls": 0, "runs": 0, "wickets": 0} for n in names]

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

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.post("/api/reset")
def reset():
    reset_match()
    return {"status": "reset"}

@app.get("/api/matches")
def matches():
    global runs, wickets, balls, striker, non_striker, next_player, this_over, bowler
    finished = wickets >= 10 or balls >= 300 or (innings == 2 and runs >= target)
    if finished and innings == 1:
        start_chase()
        finished = False
    if not finished:
        if balls % 6 == 0:
            this_over = []
            bowler = bowling_card[(balls // 6) % len(bowling_card)]
        ball = random.choice([0, 1, 1, 1, 2, 4, 6, "W"])
        balls += 1
        striker["balls"] += 1
        bowler["balls"] += 1
        this_over.append(str(ball))
        over = f"{(balls - 1) // 6}.{(balls - 1) % 6 + 1}"
        if ball == "W":
            wickets += 1
            bowler["wickets"] += 1
            striker["out"] = f"b {bowler['name']}"
            commentary.insert(0, f"{over} - {bowler['name']} to {striker['name']}, WICKET!")
            if next_player < len(scorecard):
                striker = scorecard[next_player]
                next_player += 1
        else:
            runs += ball
            striker["runs"] += ball
            bowler["runs"] += ball
            commentary.insert(0, f"{over} - {bowler['name']} to {striker['name']}, {ball} run" + ("s, FOUR!" if ball == 4 else ", SIX!" if ball == 6 else ""))
            if ball % 2 == 1:
                striker, non_striker = non_striker, striker
        if balls % 6 == 0:
            striker, non_striker = non_striker, striker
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
        rrr = (target - runs) / (max(1, 300 - balls) / 6)
        ind_prob = min(95, max(5, int(rrr * 10)))
    return [
        {"id": 1, "team1": "IND", "team2": "AUS", "batting": batting, "score": f"{runs}/{wickets}", "overs": overs, "crr": crr, "rrr": rrr, "status": status, "info": info, "ind_prob": ind_prob, "aus_prob": 100 - ind_prob, "striker": striker, "non_striker": non_striker, "bowler": bowler["name"], "this_over": this_over, "scorecard": scorecard, "bowling_card": bowling_card, "commentary": commentary[:10]},
        {"id": 2, "team1": "CSK", "team2": "MI", "batting": "CSK", "score": "Yet to bat", "overs": "0", "crr": 0, "status": "Upcoming", "info": "Match starts 7:30 PM", "ind_prob": 50, "aus_prob": 50, "striker": None, "non_striker": None, "bowler": "", "this_over": [], "scorecard": [], "bowling_card": [], "commentary": []}
    ]
@app.post("/api/login")
def login(data: dict):
    if data.get("username") == "demo" and data.get("password") == "demo123":
        return {"status": "ok", "username": "demo"}
    return {"status": "error", "message": "Wrong username or password"}

@app.get("/")
def home():
    return FileResponse("index.html")