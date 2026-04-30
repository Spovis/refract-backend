from flask import Flask, request, jsonify, session, redirect as flask_redirect
import sqlite3
import os
import requests
from flask_cors import CORS
from dotenv import load_dotenv
import threading
from contextlib import contextmanager
from ai_translate.ai_translate import translate_text
from helpers import fill_source_db

# Load environment from .env for local development
load_dotenv()

app = Flask(__name__)

# Database configuration
DATABASE = "app.db"
DB_TIMEOUT_SECONDS = float(os.environ.get("SQLITE_BUSY_TIMEOUT_SECONDS", "30"))
DB_WRITE_LOCK = threading.Lock()

# Secret key for session management
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

# Enable CORS so frontend can send cookies
CORS(app, supports_credentials=True)
app.config["SESSION_COOKIE_SAMESITE"] = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax")
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("SESSION_COOKIE_SECURE", "False") == "True"
)


def get_db_connection():
    conn = sqlite3.connect(DATABASE, timeout=DB_TIMEOUT_SECONDS)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(f"PRAGMA busy_timeout = {int(DB_TIMEOUT_SECONDS * 1000)}")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def get_write_connection():
    with DB_WRITE_LOCK:
        conn = get_db_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def init_db():
    """Initialize database with schema"""
    if not os.path.exists("schema.sql"):
        return

    with get_write_connection() as conn:
        with open("schema.sql", "r") as f:
            conn.executescript(f.read())


@app.route("/")
def home():
    return jsonify({"status": "healthy"})


# [{item_id: int, translations: [{language_id: int, text: str}]}]
@app.route("/api/items", methods=["GET"])
def get_items():
    approved_only = request.args.get("approved", "").lower() in ("1", "true", "yes")
    conn = get_db_connection()
    # english us is the source of truth
    items = []
    for item in conn.execute("SELECT item_id FROM items"):
        item_id = item["item_id"]
        translations = []
        translation_query = (
            "SELECT language_id, text, translation_id, approved FROM translations WHERE item_id = ?"
        )
        params = [item_id]
        if approved_only:
            translation_query += " AND approved = 1"
        for translation in conn.execute(
            translation_query,
            params,
        ):
            translations.append(dict(translation))
        if approved_only and not translations:
            continue
        items.append({"item_id": item_id, "translations": translations})
    conn.close()
    return jsonify(items)


@app.route("/api/items", methods=["POST"])
def create_item():
    data = request.get_json()
    if not data or "text" not in data:
        return jsonify({"error": "Item text is required"}), 400

    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Item text is required"}), 400

    slug = (data.get("slug") or "").strip() or None
    platform = (data.get("platform") or "").strip() or "manual"
    location = (data.get("location") or "").strip() or "manual"

    with get_write_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO items (slug, platform, location) VALUES (?, ?, ?)",
            (slug, platform, location),
        )
        item_id = cursor.lastrowid
        conn.execute(
            "INSERT INTO translations (item_id, language_id, text) VALUES (?, ?, ?)",
            (item_id, 1, text),
        )
    return jsonify({"message": "Item created successfully", "item_id": item_id}), 201


@app.route("/api/items/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    with get_write_connection() as conn:
        conn.execute("DELETE FROM items WHERE item_id = ?", (item_id,))
    return jsonify({"message": "Item deleted successfully"}), 200

@app.route("/api/search", methods=["GET"])
def search_strings():
    query = request.args.get("query", "").strip()

    # just return empty list if no query
    if not query:
        return jsonify([]), 200

    language_ids_param = request.args.get("language_ids", "").strip()
    if not language_ids_param:
        return jsonify({"error": "language_ids is required (comma-separated)"}), 400

    try:
        language_ids = [int(x.strip()) for x in language_ids_param.split(",") if x.strip()]
    except ValueError:
        return jsonify({"error": "language_ids must be comma-separated integers"}), 400
    if not language_ids:
        return jsonify({"error": "At least one language_id is required"}), 400

    conn = get_db_connection()
    placeholders = ",".join("?" * len(language_ids))
    existing = set(
        row["language_id"]
        for row in conn.execute(
            f"SELECT language_id FROM languages WHERE language_id IN ({placeholders})",
            language_ids,
        )
    )
    missing = [lid for lid in language_ids if lid not in existing]
    if missing:
        conn.close()
        return jsonify({"error": "Not found", "invalid_language_ids": missing}), 404

    pattern = f"%{query}%"
    rows = conn.execute(
        """SELECT item_id, translation_id, language_id, text
           FROM translations
           WHERE language_id IN ({}) AND LOWER(text) LIKE LOWER(?)
           ORDER BY item_id, language_id""".format(placeholders),
        language_ids + [pattern],
    ).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


@app.route("/api/translations/approve/<int:translation_id>", methods=["PUT"])
def approve_translation(translation_id):
    with get_write_connection() as conn:
        translation = conn.execute(
            "SELECT approved FROM translations WHERE translation_id = ?",
            (translation_id,),
        ).fetchone()
        if not translation:
            return jsonify({"error": "Not found"}), 404

        approved = not bool(translation["approved"])
        conn.execute(
            "UPDATE translations SET approved = ? WHERE translation_id = ?",
            (approved, translation_id),
        )

    message = (
        "Translation approved successfully"
        if approved
        else "Translation unapproved successfully"
    )
    return jsonify({"message": message, "approved": approved}), 200


@app.route("/api/languages", methods=["GET"])
def get_languages():
    conn = get_db_connection()
    languages = conn.execute(
        "SELECT language_id, code, name FROM languages WHERE code != ?",
        ("en-us",),
    ).fetchall()
    conn.close()
    return jsonify([dict(language) for language in languages])


# --- Google OAuth endpoints -------------------------------------------------
@app.route("/auth/google")
def auth_google():
    client_id = os.environ.get("GOOGLE_CLIENT_ID")
    redirect_uri = os.environ.get(
        "GOOGLE_REDIRECT_URI", "http://localhost:5002/auth/google/callback"
    )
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
    redirect_uri = os.environ.get(
        "GOOGLE_REDIRECT_URI", "http://localhost:5002/auth/google/callback"
    )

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
        return (
            jsonify({"error": "Failed to exchange token", "details": token_resp.text}),
            400,
        )

    tokens = token_resp.json()
    access_token = tokens.get("access_token")

    # Fetch user info
    userinfo_resp = requests.get(
        "https://www.googleapis.com/oauth2/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    if userinfo_resp.status_code != 200:
        return (
            jsonify(
                {"error": "Failed to fetch user info", "details": userinfo_resp.text}
            ),
            400,
        )

    userinfo = userinfo_resp.json()

    # Check if user exists in database, create if not
    google_id = userinfo.get("id")
    if not google_id:
        return jsonify({"error": "Failed to fetch Google user id"}), 400

    with get_write_connection() as conn:
        user_row = conn.execute(
            "SELECT id, preferred_language_id FROM users WHERE google_id = ?",
            (google_id,),
        ).fetchone()

        if not user_row:
            # TODO: Uncomment the following lines to block login for new users
            # return jsonify({"error": "Access denied. Please contact administrator."}), 403

            # Create new user with default preferred language (English US = 1)
            cursor = conn.execute(
                "INSERT INTO users (google_id, preferred_language_id) VALUES (?, ?)",
                (google_id, 1),
            )
            user_id = cursor.lastrowid
            preferred_language_id = 1
        else:
            user_id = user_row["id"]
            preferred_language_id = user_row["preferred_language_id"] or 1

    session["user"] = {
        "id": userinfo.get("id"),
        "email": userinfo.get("email"),
        "name": userinfo.get("name"),
        "picture": userinfo.get("picture"),
        "db_id": user_id,
        "preferred_language_id": preferred_language_id,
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
        "picture": user.get("picture")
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


@app.route("/api/user/preferences", methods=["GET"])
def get_user_preferences():
    user = session.get("user")
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    conn = get_db_connection()
    try:
        user_row = conn.execute(
            "SELECT preferred_language_id FROM users WHERE google_id = ?",
            (user["id"],),
        ).fetchone()
    finally:
        conn.close()

    preferred_language_id = (
        user_row["preferred_language_id"]
        if user_row and user_row["preferred_language_id"] is not None
        else 1
    )

    session["user"] = {
        **user,
        "preferred_language_id": preferred_language_id,
    }
    session.modified = True

    return jsonify({"preferred_language_id": preferred_language_id}), 200


@app.route("/api/user/preferences", methods=["PUT"])
def update_user_preferences():
    user = session.get("user")
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json()
    if not data or "preferred_language_id" not in data:
        return jsonify({"error": "preferred_language_id is required"}), 400

    try:
        preferred_language_id = int(data["preferred_language_id"])
    except (TypeError, ValueError):
        return jsonify({"error": "preferred_language_id must be an integer"}), 400

    # Validate that the language exists
    conn = get_db_connection()
    try:
        language_exists = conn.execute(
            "SELECT 1 FROM languages WHERE language_id = ?",
            (preferred_language_id,),
        ).fetchone()
    finally:
        conn.close()

    if not language_exists:
        return jsonify({"error": "Invalid language_id"}), 400

    with get_write_connection() as conn:
        user_row = conn.execute(
            "SELECT id FROM users WHERE google_id = ?",
            (user["id"],),
        ).fetchone()

        if user_row:
            conn.execute(
                "UPDATE users SET preferred_language_id = ? WHERE google_id = ?",
                (preferred_language_id, user["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO users (google_id, preferred_language_id) VALUES (?, ?)",
                (user["id"], preferred_language_id),
            )

    # Update session. Reassign the nested dict so Flask writes a fresh cookie.
    session["user"] = {
        **user,
        "preferred_language_id": preferred_language_id,
    }
    session.modified = True

    return jsonify({"message": "Preferences updated"}), 200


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

    with get_write_connection() as conn:
        existing_translation = conn.execute(
            "SELECT translation_id FROM translations WHERE item_id = ? AND language_id = ?",
            (data["item_id"], data["language_id"]),
        ).fetchone()
        if existing_translation:
            conn.execute(
                "UPDATE translations SET text = ?, approved = FALSE WHERE translation_id = ?",
                (data["text"], existing_translation["translation_id"]),
            )
            translation_id = existing_translation["translation_id"]
        else:
            cursor = conn.execute(
                "INSERT INTO translations (item_id, language_id, text) VALUES (?, ?, ?)",
                (data["item_id"], data["language_id"], data["text"]),
            )
            translation_id = cursor.lastrowid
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

    jobs = []

    for item in items:
        item_id = item["item_id"]
        # Get source text (English US assumed to be language_id 1)
        source = conn.execute(
            "SELECT text FROM translations WHERE item_id = ? AND language_id = ?",
            (item_id, 1),
        ).fetchone()
        if not source:
            # Nothing to translate from
            continue
        source_text = source["text"]

        for lang in languages:
            # Skip source language
            if lang["language_id"] == 1:
                continue
            # Skip if translation already exists
            existing = conn.execute(
                "SELECT translation_id FROM translations WHERE item_id = ? AND language_id = ?",
                (item_id, lang["language_id"]),
            ).fetchone()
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

    conn.close()

    print(f"Total jobs queued: {len(jobs)}")
    return jsonify({"message": "Translation jobs queued", "jobs": jobs}), 200


@app.route("/api/import", methods=["POST"])
def import_from_source():
    source_conn = sqlite3.connect("source.db")
    source_conn.row_factory = sqlite3.Row
    source_cursor = source_conn.execute("SELECT * FROM source")
    all_rows = source_cursor.fetchall()
    source_conn.close()

    count = 0
    with get_write_connection() as conn:
        for row in all_rows:
            try:
                conn.execute(
                    """
                    INSERT INTO items (item_id, slug, platform, location)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        row["item_id"],
                        row["slug"],
                        row["platform"],
                        row["location"],
                    ),
                )
                conn.execute(
                    "INSERT INTO translations (item_id, language_id, text) VALUES (?, ?, ?)",
                    (row["item_id"], 1, row["text"]),
                )

                print(
                    f"adding item: ({row['item_id']}, {row['slug']}, {row['platform']}, {row['location']}, {row['text']})"
                )
                count += 1
            except sqlite3.IntegrityError:
                continue

    print(f"Total strings imported: {count}")
    queue_translations()
    return jsonify({"message": "strings imported from db", "qty": count}), 200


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
    with get_write_connection() as conn:
        # Double-check another worker didn't already insert.
        exists = conn.execute(
            "SELECT translation_id FROM translations WHERE item_id = ? AND language_id = ?",
            (item_id_local, language_id_local),
        ).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO translations (item_id, language_id, text) VALUES (?, ?, ?)",
                (item_id_local, language_id_local, translated),
            )


@app.errorhandler(404)
def not_found_error(error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    init_db()
    fill_source_db.main()
    app.run(debug=True, host="0.0.0.0", port=5002)
