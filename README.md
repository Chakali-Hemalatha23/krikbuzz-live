# KrikBuzz Live

A real-time cricket fan engagement app with live ball-by-ball updates, fan predictions, leaderboard, chat, and an Ask feature.

**Live:** https://krikbuzz-live-9avn.onrender.com
**API Docs:** https://krikbuzz-live-9avn.onrender.com/docs

## Features
- Live match simulation with ball-by-ball commentary
- Scorecard, bowling figures, win probability, CRR/RRR
- Real-time updates over WebSocket
- Fan signup/login with token authentication
- Over prediction game (0-5 / 6-10 / 11+ runs) with points and streaks
- Leaderboard
- Fan chat with moderation and rate limiting
- Ask KrikBuzz: score, target, striker, win probability

## Tech Stack
- Backend: Python, FastAPI
- Frontend: HTML, CSS, JavaScript
- Real-time: WebSockets
- Deployment: Render

## API
| Method | Endpoint | Description |
|---|---|---|
| GET | /api/health | Health check |
| POST | /api/auth/signup | Create account |
| POST | /api/auth/login | Login |
| GET | /api/matches | Live match data |
| POST | /api/matches/{id}/predictions | Submit prediction |
| GET | /api/matches/{id}/leaderboard | Leaderboard |
| POST | /api/matches/{id}/chat | Post chat message |
| GET | /api/matches/{id}/chat | Get chat messages |
| POST | /api/matches/{id}/ask | Ask a question |
| WS | /ws | Live ball updates |

## Run Locally
```bash
pip install fastapi uvicorn
uvicorn main:app --reload

```

## Demo
1. Open the live link above
2. Create an account with **Sign Up**, then **Login**
3. Make an over prediction, chat with fans, and try **Ask KrikBuzz**

## Screenshot
![KrikBuzz Live](screenshots/home.png)

## Author
Built by **Hemalatha**
