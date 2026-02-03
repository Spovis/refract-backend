from flask import Flask, request, jsonify
import sqlite3
import os
import threading
from ai_translate.ai_translate import translate_text

app = Flask(__name__)

# Database configuration
DATABASE = "app.db"


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database with schema"""
    if not os.path.exists("schema.sql"):
        return

    if os.path.exists(DATABASE):
        return

    conn = get_db_connection()
    with open("schema.sql", "r") as f:
        conn.executescript(f.read())
    conn.close()


@app.route("/")
def home():
    return jsonify({"status": "healthy"})


# [{item_id: int, translations: [{language_id: int, text: str}]}]
@app.route("/items", methods=["GET"])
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


@app.route("/item", methods=["POST"])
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


@app.route("/item/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM items WHERE item_id = ?", (item_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Item deleted successfully"}), 200


@app.route("/languages", methods=["GET"])
def get_languages():
    conn = get_db_connection()
    languages = conn.execute("SELECT language_id, code, name FROM languages").fetchall()
    conn.close()
    return jsonify([dict(language) for language in languages])


@app.route("/translation", methods=["PUT"])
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


@app.route("/translation/queue", methods=["POST"])
def queue_translations():
    """Queue translation jobs for missing translations.

    If `item_id` is provided in the request JSON, queue translations for that
    item only. Otherwise queue for all items. Translations are performed in
    background threads and will insert translated rows into the `translations`
    table when complete.
    """
    data = request.get_json() or {}
    item_id = data.get("item_id")

    print(f"Received queue request, item_id={item_id}")

    conn = get_db_connection()
    languages = conn.execute("SELECT language_id, name FROM languages").fetchall()
    print("languages:", languages)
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
        conn_src = get_db_connection()
        source = conn_src.execute(
            "SELECT text FROM translations WHERE item_id = ? AND language_id = ?",
            (item_id, 1),
        ).fetchone()
        conn_src.close()
        if not source:
            # Nothing to translate from
            continue
        source_text = source["text"]

        for lang in languages:
            # Skip source language
            if lang["language_id"] == 1:
                continue
            # Skip if translation already exists
            conn_chk = get_db_connection()
            existing = conn_chk.execute(
                "SELECT translation_id FROM translations WHERE item_id = ? AND language_id = ?",
                (item_id, lang["language_id"]),
            ).fetchone()
            conn_chk.close()
            if existing:
                continue

            def worker(
                item_id_local, language_id_local, target_name, source_text_local
            ):
                try:
                    translated = translate_text(source_text_local, target_name)
                except Exception as e:
                    print(
                        f"Error translating item {item_id_local} to {target_name}: {e}"
                    )
                    return
                connw = get_db_connection()
                # Double-check another worker didn't already insert
                exists = connw.execute(
                    "SELECT translation_id FROM translations WHERE item_id = ? AND language_id = ?",
                    (item_id_local, language_id_local),
                ).fetchone()
                if not exists:
                    connw.execute(
                        "INSERT INTO translations (item_id, language_id, text) VALUES (?, ?, ?)",
                        (item_id_local, language_id_local, translated),
                    )
                    connw.commit()
                connw.close()

            t = threading.Thread(
                target=worker,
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


@app.errorhandler(404)
def not_found_error(error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5123)
