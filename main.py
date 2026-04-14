from flask import Flask, request, jsonify, session, redirect as flask_redirect
import sqlite3
import os
import requests
from flask_cors import CORS
from dotenv import load_dotenv
import threading
from ai_translate.ai_translate import translate_text

# Load environment from .env for local development
load_dotenv()


app = Flask(__name__)

# Database configuration
DATABASE = "app.db"

# Secret key for session management - 
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

# Enable CORS so frontend can send cookies
CORS(app, supports_credentials=True)
app.config["SESSION_COOKIE_SAMESITE"] = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax")
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("SESSION_COOKIE_SECURE", "False") == "True"


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database with schema"""
    if not os.path.exists("schema.sql"):
        return

    # if os.path.exists(DATABASE):
    #     return

    conn = get_db_connection()
    with open("schema.sql", "r") as f:
        conn.executescript(f.read())
    conn.close()


@app.route("/")
def home():
    return jsonify({"status": "healthy"})


# [{item_id: int, translations: [{language_id: int, text: str}]}]
@app.route("/api/items", methods=["GET"])
def get_items():
    conn = get_db_connection()
    # english us is the source of truth
    items = []
    for item in conn.execute("SELECT item_id FROM items"):
        item_id = item["item_id"]
        translations = []
        for translation in conn.execute(
            "SELECT language_id, text FROM translations WHERE item_id = ?", (item_id,)
        ):
            translations.append(dict(translation))
        items.append({"item_id": item_id, "translations": translations})
    conn.close()
    return jsonify(items)


@app.route("/api/items", methods=["POST"])
def create_item():
    data = request.get_json()
    if not data or "text" not in data:
        return jsonify({"error": "Item text is required"}), 400

    conn = get_db_connection()
    cursor = conn.execute(
        "INSERT INTO items DEFAULT VALUES",
    )
    item_id = cursor.lastrowid
    conn.execute(
        "INSERT INTO translations (item_id, language_id, text) VALUES (?, ?, ?)",
        (item_id, 1, data["text"]),
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Item created successfully", "item_id": item_id}), 201


@app.route("/api/items/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM items WHERE item_id = ?", (item_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Item deleted successfully"}), 200


@app.route("/api/languages", methods=["GET"])
def get_languages():
    conn = get_db_connection()
    languages = conn.execute("SELECT language_id, code, name FROM languages").fetchall()
    conn.close()
    return jsonify([dict(language) for language in languages])


# --- Google OAuth endpoints -------------------------------------------------
@app.route("/auth/google")
def auth_google():
    client_id = os.environ.get("GOOGLE_CLIENT_ID")
    redirect_uri = os.environ.get("GOOGLE_REDIRECT_URI", "http://localhost:5002/auth/google/callback")
    scope = "openid email profile"
    auth_url = (
        "https://accounts.google.com/o/oauth2/v2/auth"
        f"?client_id={client_id}"
        f"&redirect_uri={redirect_uri}"
        "&response_type=code"
        f"&scope={scope}"
        "&access_type=offline"
        "&prompt=consent"
    )
    return flask_redirect(auth_url)


@app.route("/auth/google/callback")
def auth_google_callback():
    code = request.args.get("code")
    if not code:
        return jsonify({"error": "Missing authorization code"}), 400

    client_id = os.environ.get("GOOGLE_CLIENT_ID")
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.environ.get("GOOGLE_REDIRECT_URI", "http://localhost:5002/auth/google/callback")

    token_resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
    )

    if token_resp.status_code != 200:
        return jsonify({"error": "Failed to exchange token", "details": token_resp.text}), 400

    tokens = token_resp.json()
    access_token = tokens.get("access_token")

    # Fetch user info
    userinfo_resp = requests.get(
        "https://www.googleapis.com/oauth2/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    if userinfo_resp.status_code != 200:
        return jsonify({"error": "Failed to fetch user info", "details": userinfo_resp.text}), 400

    userinfo = userinfo_resp.json()

    google_id = userinfo.get("id")
    email = userinfo.get("email")
    name = userinfo.get("name")

    # Check if user exists and is allowed
    conn = get_db_connection()
    user_record = conn.execute(
        "SELECT user_id, preferred_language_id, allowed FROM users WHERE google_id = ?",
        (google_id,)
    ).fetchone()
    conn.close()

    if not user_record or not user_record["allowed"]:
        return jsonify({"error": "Access denied. User not authorized to sign in."}), 403

    session["user"] = {
        "id": google_id,
        "email": email,
        "name": name,
        "picture": userinfo.get("picture"),
        "preferred_language_id": user_record["preferred_language_id"],
    }

    # Redirect back to frontend root
    frontend_root = os.environ.get("FRONTEND_ROOT", "http://localhost:5173")
    return flask_redirect(frontend_root)

@app.route("/user-info", methods=["GET"])
def user_info():
    user = session.get("user")
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    return jsonify({
        "name": user.get("name"),
        "picture": user.get("picture"),
        "preferred_language_id": user.get("preferred_language_id")
    }), 200


@app.route("/auth/status", methods=["GET"])
def auth_status():
    user = session.get("user")
    if not user:
        return jsonify({"error": "unauthorized"}), 401
    return jsonify({"user": user}), 200


@app.route("/auth/logout", methods=["POST"])
def auth_logout():
    session.pop("user", None)
    return jsonify({"message": "logged out"}), 200


# --- User management endpoints (admin functionality) -----------------------
@app.route("/api/users", methods=["GET"])
def get_users():
    # TODO: Add authentication check for admin users
    conn = get_db_connection()
    users = conn.execute("""
        SELECT u.user_id, u.google_id, u.email, u.name, u.preferred_language_id, 
               u.allowed, u.created_at, u.updated_at, l.code, l.name as language_name
        FROM users u
        LEFT JOIN languages l ON u.preferred_language_id = l.language_id
        ORDER BY u.created_at DESC
    """).fetchall()
    conn.close()
    return jsonify([dict(user) for user in users])


@app.route("/api/users", methods=["POST"])
def create_user():
    # TODO: Add authentication check for admin users
    data = request.get_json()
    if not data or "google_id" not in data or "email" not in data or "name" not in data:
        return jsonify({"error": "google_id, email, and name are required"}), 400

    conn = get_db_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO users (google_id, email, name, preferred_language_id, allowed) VALUES (?, ?, ?, ?, ?)",
            (
                data["google_id"],
                data["email"], 
                data["name"],
                data.get("preferred_language_id"),
                data.get("allowed", False)
            ),
        )
        user_id = cursor.lastrowid
        conn.commit()
    except sqlite3.IntegrityError as e:
        conn.close()
        return jsonify({"error": "User with this google_id or email already exists"}), 409
    conn.close()
    return jsonify({"message": "User created successfully", "user_id": user_id}), 201


@app.route("/api/users/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    # TODO: Add authentication check for admin users
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    allowed_fields = {"name", "preferred_language_id", "allowed"}
    update_fields = {k: v for k, v in data.items() if k in allowed_fields}
    
    if not update_fields:
        return jsonify({"error": "No valid fields to update"}), 400

    set_clause = ", ".join(f"{field} = ?" for field in update_fields.keys())
    values = list(update_fields.values()) + [user_id]

    conn = get_db_connection()
    conn.execute(f"UPDATE users SET {set_clause}, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?", values)
    conn.commit()
    conn.close()
    return jsonify({"message": "User updated successfully"}), 200


@app.route("/api/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    # TODO: Add authentication check for admin users
    conn = get_db_connection()
    conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "User deleted successfully"}), 200


@app.route("/api/translation", methods=["PUT"])
def put_translation():
    data = request.get_json()
    if (
        not data
        or "item_id" not in data
        or "language_id" not in data
        or "text" not in data
    ):
        return jsonify({"error": "Item ID, language ID, and text are required"}), 400

    conn = get_db_connection()
    existing_translation = conn.execute(
        "SELECT translation_id FROM translations WHERE item_id = ? AND language_id = ?",
        (data["item_id"], data["language_id"]),
    ).fetchone()
    if existing_translation:
        conn.execute(
            "UPDATE translations SET text = ? WHERE translation_id = ?",
            (data["text"], existing_translation["translation_id"]),
        )
        translation_id = existing_translation["translation_id"]
    else:
        cursor = conn.execute(
            "INSERT INTO translations (item_id, language_id, text) VALUES (?, ?, ?)",
            (data["item_id"], data["language_id"], data["text"]),
        )
        translation_id = cursor.lastrowid

    conn.commit()
    conn.close()
    return (
        jsonify(
            {
                "message": "Translation created successfully",
                "translation_id": translation_id,
            }
        ),
        201,
    )


@app.route("/api/translation/queue", methods=["POST"])
def queue_translations():
    """Queue translation jobs for missing translations.

    If `item_id` is provided in the request JSON, queue translations for that
    item only. Otherwise queue for all items. Translations are performed in
    background threads and will insert translated rows into the `translations`
    table when complete.
    """
    data = request.get_json() or {}
    item_id = data.get("item_id")

    conn = get_db_connection()
    languages = conn.execute("SELECT language_id, name FROM languages").fetchall()

    if item_id:
        items = conn.execute(
            "SELECT item_id FROM items WHERE item_id = ?", (item_id,)
        ).fetchall()
    else:
        items = conn.execute("SELECT item_id FROM items").fetchall()
    
    conn.close()

    jobs = []

    for item in items:
        item_id = item["item_id"]
        # Get source text (English US assumed to be language_id 1)
        conn = get_db_connection()
        source = conn.execute(
            "SELECT text FROM translations WHERE item_id = ? AND language_id = ?",
            (item_id, 1),
        ).fetchone()
        conn.close()
        if not source:
            # Nothing to translate from
            continue
        source_text = source["text"]

        for lang in languages:
            # Skip source language
            if lang["language_id"] == 1:
                continue
            # Skip if translation already exists
            conn = get_db_connection()
            existing = conn.execute(
                "SELECT translation_id FROM translations WHERE item_id = ? AND language_id = ?",
                (item_id, lang["language_id"]),
            ).fetchone()
            conn.close()
            if existing:
                continue

            t = threading.Thread(
                target=translation_thread_worker,
                args=(item_id, lang["language_id"], lang["name"], source_text),
            )
            t.daemon = True
            t.start()

            print(
                f"Queued translation job: item={item_id} language_id={lang['language_id']} name={lang['name']}"
            )
            jobs.append({"item_id": item_id, "language_id": lang["language_id"]})

    print(f"Total jobs queued: {len(jobs)}")
    return jsonify({"message": "Translation jobs queued", "jobs": jobs}), 200


def translation_thread_worker(
    item_id_local,
    language_id_local,
    target_name,
    source_text_local,
):
    try:
        translated = translate_text(source_text_local, target_name)
    except Exception as e:
        print(f"Error translating item {item_id_local} to {target_name}: {e}")
        return
    conn = get_db_connection()
    # Double-check another worker didn't already insert
    exists = conn.execute(
        "SELECT translation_id FROM translations WHERE item_id = ? AND language_id = ?",
        (item_id_local, language_id_local),
    ).fetchone()
    if not exists:
        conn.execute(
            "INSERT INTO translations (item_id, language_id, text) VALUES (?, ?, ?)",
            (item_id_local, language_id_local, translated),
        )
        conn.commit()
    conn.close()


@app.errorhandler(404)
def not_found_error(error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5002)
