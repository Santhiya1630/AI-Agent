# AI Agent Project

## Setup

1. Create virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate      (Windows)
   source venv/bin/activate   (Mac/Linux)
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in your real values:
   ```
   cp .env.example .env
   ```

4. Run the app:
   ```
   python app.py
   ```

## Notes

- `.env` and `serviceAccountKey.json` should NEVER be pushed to GitHub (already in `.gitignore`).
- Firestore setup instructions: Step 3 (coming next).
