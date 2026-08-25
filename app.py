from flask import Flask, request, jsonify, render_template
import pandas as pd
import os
import uuid
import datetime
from dotenv import load_dotenv
import google.generativeai as genai
from firebase_config import db
from firebase_admin import auth as firebase_auth

load_dotenv()

app = Flask(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is not configured in .env file")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-3.6-flash")


def get_verified_user_id():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None

    id_token = auth_header.split("Bearer ")[1]

    try:
        decoded_token = firebase_auth.verify_id_token(id_token)
        return decoded_token["uid"]
    except Exception:
        return None


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/login')
def login_page():
    return render_template('login.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    user_id = get_verified_user_id()
    if not user_id:
        return jsonify({"message": "Login pannunga (unauthorized)"}), 401

    if 'file' not in request.files:
        return jsonify({"message": "File illa"}), 400

    file = request.files['file']
    filename = file.filename
    session_id = request.form.get('session_id')

    try:
        if filename.endswith('.csv'):
            df = pd.read_csv(file)
        elif filename.endswith(('.xls', '.xlsx')):
            df = pd.read_excel(file)
        elif filename.endswith('.json'):
            df = pd.read_json(file)
        else:
            return jsonify({"message": "Support pannatha file type"}), 400

        if df.empty:
            return jsonify({"message": "File-la data illa"}), 400

        data_records = df.to_dict(orient='records')

        doc_id = str(uuid.uuid4())
        doc_ref = db.collection('users').document(user_id).collection('documents').document(doc_id)
        doc_ref.set({
            "filename": filename,
            "row_count": len(df),
            "columns": list(df.columns),
            "records": data_records
        })

        if session_id:
            chat_ref = db.collection('users').document(user_id).collection('sessions') \
                .document(session_id).collection('messages').document()
            chat_ref.set({
                "type": "file",
                "text": filename,
                "timestamp": datetime.datetime.utcnow()
            })

        return jsonify({
            "message": f"{filename} upload aayidhu, Firestore-ilayum save aachu!",
            "document_id": doc_id,
            "rows": len(df)
        })

    except Exception as e:
        return jsonify({"message": f"Error: {str(e)}"}), 500


@app.route('/ask', methods=['POST'])
def ask_question():
    user_id = get_verified_user_id()
    if not user_id:
        return jsonify({"answer": "Login pannunga (unauthorized)"}), 401

    try:
        user_question = request.json.get('question', '')
        session_id = request.json.get('session_id')
        if not user_question:
            return jsonify({"answer": "Kelvi kelunga"}), 400
        if not session_id:
            return jsonify({"answer": "Session illa"}), 400

        docs = db.collection('users').document(user_id).collection('documents').stream()

        context_text = ""
        for doc in docs:
            data = doc.to_dict()
            context_text += f"File: {data.get('filename')}\n"
            context_text += f"Data: {data.get('records')}\n\n"

        prompt = f"""Nee oru helpful AI assistant, ChatGPT mathiri general questions-kum, keezha kodukkapatta uploaded data pathiyaana questions-kum answer pannu.

Uploaded data (irundhaal mattum use pannu, illainaa ignore pannu):
{context_text if context_text else "(Innum edhuvum file upload pannala)"}

User Question: {user_question}

Answer (short and clear):"""

        response = model.generate_content(prompt)
        answer = response.text

        messages_ref = db.collection('users').document(user_id).collection('sessions') \
            .document(session_id).collection('messages')
        messages_ref.document().set({
            "type": "user",
            "text": user_question,
            "timestamp": datetime.datetime.utcnow()
        })
        messages_ref.document().set({
            "type": "ai",
            "text": answer,
            "timestamp": datetime.datetime.utcnow()
        })

        session_ref = db.collection('users').document(user_id).collection('sessions').document(session_id)
        session_doc = session_ref.get()
        if session_doc.exists and not session_doc.to_dict().get('title'):
            short_title = user_question[:40]
            session_ref.set({"title": short_title}, merge=True)

        return jsonify({"answer": answer})

    except Exception as e:
        return jsonify({"answer": f"Error: {str(e)}"}), 500


@app.route('/new_session', methods=['POST'])
def new_session():
    user_id = get_verified_user_id()
    if not user_id:
        return jsonify({"error": "unauthorized"}), 401

    session_id = str(uuid.uuid4())
    session_ref = db.collection('users').document(user_id).collection('sessions').document(session_id)
    session_ref.set({
        "title": None,
        "created_at": datetime.datetime.utcnow()
    })

    return jsonify({"session_id": session_id})


@app.route('/sessions', methods=['GET'])
def get_sessions():
    user_id = get_verified_user_id()
    if not user_id:
        return jsonify({"sessions": []}), 401

    try:
        session_docs = db.collection('users').document(user_id).collection('sessions') \
            .order_by('created_at', direction='DESCENDING').stream()

        sessions = []
        for doc in session_docs:
            data = doc.to_dict()
            sessions.append({
                "session_id": doc.id,
                "title": data.get("title") or "New Chat"
            })

        return jsonify({"sessions": sessions})

    except Exception as e:
        return jsonify({"sessions": [], "error": str(e)}), 500


@app.route('/history', methods=['GET'])
def get_history():
    user_id = get_verified_user_id()
    if not user_id:
        return jsonify({"messages": []}), 401

    session_id = request.args.get('session_id')
    if not session_id:
        return jsonify({"messages": []})

    try:
        chat_docs = db.collection('users').document(user_id).collection('sessions') \
            .document(session_id).collection('messages').order_by('timestamp').stream()

        messages = []
        for doc in chat_docs:
            data = doc.to_dict()
            messages.append({
                "type": data.get("type"),
                "text": data.get("text")
            })

        return jsonify({"messages": messages})

    except Exception as e:
        return jsonify({"messages": [], "error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)