# IDEALENS — Idea Intelligence Platform

A responsive, dark futuristic startup-idea evaluation web app built with Flask.

## Features
- Multi-factor idea score: originality, feasibility, market potential, social impact
- Strengths and blind-spot detection
- Actionable validation roadmap
- Suggested technology stack
- Session-based recent analysis history
- Responsive desktop and mobile interface
- Render-ready configuration

## Run locally
```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Deploy to Render
1. Push this folder to a new GitHub repository named `idealens`.
2. In Render, choose **New + → Blueprint**.
3. Connect the repository and approve the `render.yaml` configuration.
4. Render will build and deploy the app.

## Important note
The included analyzer is a transparent heuristic MVP. Its scores are directional signals based on the words and detail in the submitted description; they are not validated market research and do not use a live LLM. Add a secured server-side LLM integration and real market-data sources before presenting it as production-grade AI.
