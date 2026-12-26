# MPSC Group C study app — Polity & Economics (Streamlit)

Streamlit version of the MPSC Group C study app, with a subject switch at the top: **POLITY | ECONOMICS**.

| Subject | Chapters | Flashcards | Past-year MPSC Group B & C questions | PYQ-style questions |
|---|---|---|---|---|
| Polity | 28 | 358 | 237 | 322 |
| Economics | 13 | 247 | 273 | 251 |

## Run it on your computer

1. Install Python 3.9 or newer.
2. In this folder, run:

   ```
   pip install -r requirements.txt
   streamlit run app.py
   ```

3. The app opens in your browser at http://localhost:8501.

## Files

- `app.py` — the app
- `polity.json` — Polity chapters (ids 101–128), notes, flashcards and questions
- `data.json` — Economics chapters (ids 1–13), notes, flashcards and questions
- `.streamlit/config.toml` — colours and theme
- `progress.json` — created automatically; holds your progress for both subjects (flashcard schedule, quiz history, wrong answers)

If you used the earlier Economics-only app, copy its `progress.json` into this folder (or use **Back up or restore progress**) and your Economics progress carries over.

## Features

- **Subject switch:** Polity or Economics; the dashboard, revision and quick quizzes follow the chosen subject. Search covers both.
- **Dashboard:** overall preparation %, chapters completed, questions attempted, accuracy, flashcards known, chapter-wise progress and status, chapter accuracy, weak areas, recent tests.
- **Learn:** exam notes with ★ must-memorise facts, tables and memory tricks; mark notes as read.
- **Flashcards:** Know it / Need revision / Don't know, with spaced repetition (1 → 3 → 7 → 15 → 30 days).
- **Quiz:** 10 / 20 / all questions; answers after each question or at the end (exam mode); filter for past-year only, PYQ-style only or your wrong ones; mark for review; question navigator; score, review with explanations, retry wrong and skipped questions.
- **Revision:** flashcards due today, retry wrong questions, 15-question rapid fire, cards due this week, weak chapters.
- **Back up / restore** progress from the expander at the bottom of every page.

## About the questions

Past-year questions are from MPSC Group B & C prelims papers (2015–2026) as listed on PYQ Vault. They are reworded, and the answers and explanations were worked out from the textbooks rather than copied. Questions cancelled by MPSC and a few whose answer could not be settled with confidence were left out.

## Putting it online (optional)

Push this folder to a GitHub repository and deploy it free on Streamlit Community Cloud (share.streamlit.io). On the cloud, `progress.json` is reset whenever the app restarts, so use **Download progress backup** regularly, or run the app locally.
