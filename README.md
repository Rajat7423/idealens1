# IdeaLens — Idea Intelligence Platform

A responsive startup planning workspace built with Flask.

## Features
- Explainable, multi-factor idea assessment with strengths, blind spots and a validation plan
- Competitor comparison checklist based on names supplied by the user (no fabricated live market data)
- Monthly break-even calculator using fixed costs, customer price and variable cost
- Nine-slide pitch outline generator
- Four-week customer discovery and MVP roadmap
- Startup mentor with offline guidance; optional OpenAI API integration
- Session-based recent analysis history
- Responsive interface and Render Blueprint configuration

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Deploy to Render
1. Push this project to the connected GitHub repository. The Flask entry point and frontend files are at the repository root.
2. In Render, create a Blueprint from that repository and apply `render.yaml`.
3. Render generates `SECRET_KEY` for the service. To enable tailored AI mentor answers, add `OPENAI_API_KEY` as a Render environment variable. The key is read by the server and must never be committed.
4. Without `OPENAI_API_KEY`, mentor guidance uses a built-in offline response.

## Assessment limits
The idea score uses transparent keyword and description-length heuristics. The competitor tool structures user-provided comparisons but does not fetch current competitor or market data. Calculator figures are simple estimates, and generated pitch and roadmap content needs validation with real customers.
