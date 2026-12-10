# IdeaLens — Idea Intelligence Platform

A responsive startup planning workspace built with Flask.

## Features
- Idea generator tailored to category, industry, location, budget, skills, customers, channel and experience; generates three concepts and supports saved favorites
- Goal-specific startup roadmap for robotics, machine-making, cafes and other ideas, with real Unsplash reference photos, equipment checklist, staged launch plan, money basics, risks and first actions
- Simple English, Hindi and Hinglish analysis, planning tools and mentor responses; language selection persists in the browser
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
4. Without `OPENAI_API_KEY`, the mentor uses built-in guidance and the idea generator returns clearly labeled starter concepts with broad cost estimates. The estimate is not a supplier quote or market research.

## Languages
Choose Simple English, हिन्दी or Hinglish from the header. Analysis findings, competitor prompts, pitch outlines, roadmaps, idea generation and mentor replies use the selected language. Favorites are stored in the current browser on that device; they are not synced across devices.

The roadmap photographs are real Unsplash images used as visual references, with source and creator links shown in the app. They illustrate a type of business or equipment; they are not research about the user's local market. Planning costs are broad estimates and should be checked with local suppliers. Hinglish roadmap text is written in Roman script.

## Configuration
- `SECRET_KEY`: set a long random value in production (Render generates one from the blueprint).
- `OPENAI_API_KEY`: optional; enables generated business concepts and tailored mentor replies.
- `OPENAI_MODEL`: optional model override (defaults to `gpt-4o-mini`).
- `COOKIE_SECURE`: set to `true` when serving over HTTPS.

## Assessment limits
The idea score uses transparent keyword and description-length heuristics. The competitor tool structures user-provided comparisons but does not fetch current competitor or market data. Calculator figures are simple estimates, and generated pitch and roadmap content needs validation with real customers.
