# Architecture - KrikBuzz Live

## Diagram
User Browser
    |
    v
Frontend (index.html - HTML, CSS, JavaScript)
    |
    v
FastAPI Server (main.py) on Render
    |
    +-- WebSocket: live score, commentary, fan chat
    |
    v
Match Engine (score, wickets, overs, partnership, win probability)

## Data Model
- Match: teams, score, wickets, overs, current over balls
- Batter: name, runs, balls, fours, sixes, status
- Bowler: name, overs, runs, wickets, economy
- Partnership: runs, balls
- Commentary: over, ball, text
- Prediction: user name, selected team, points, vote percentage
- Chat Message: user name, message, time

## How It Works
The match engine in main.py updates the score ball by ball. FastAPI sends the latest match state to the browser through WebSocket, so index.html updates the score, scorecard, commentary, partnership and win probability without refreshing the page. Fan predictions update the leaderboard, and fan chat messages are broadcast to all connected users.

## Trade-offs
- Simulated match engine was used instead of a paid live-score API, so the demo always works during judging.
- No database was used to keep deployment simple and fast; chat and predictions reset when the server restarts.
- Render free tier was used for free hosting; the first load can take up to 50 seconds after inactivity.

## Next Steps
- Connect a real cricket live-score API
- Add a database for chat, users and predictions
- Add login, points table and match schedule
