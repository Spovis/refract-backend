from flask import Flask, request, jsonify
import sqlite3
import os

app = Flask(__name__)

# Database configuration
DATABASE = 'app.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with schema"""
    if not os.path.exists('schema.sql'):
        return

    if os.path.exists(DATABASE):
        return
    
    conn = get_db_connection()
    with open('schema.sql', 'r') as f:
        conn.executescript(f.read())
    conn.close()

@app.route('/')
def home():
    return jsonify({'status': 'healthy'})

@app.route('/strings', methods=['GET'])
def get_strings():
    conn = get_db_connection()
    strings = conn.execute('SELECT string_id, text FROM strings').fetchall()
    conn.close()
    return jsonify([dict(string) for string in strings])

@app.route('/string', methods=['POST'])
def create_string():
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({'error': 'String text is required'}), 400
    
    conn = get_db_connection()
    cursor = conn.execute(
        'INSERT INTO strings (text) VALUES (?)',
        (data['text'],)
    )
    string_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return jsonify({'message': 'String created successfully', 'string_id': string_id}), 201

@app.route('/string/<int:string_id>', methods=['DELETE'])
def delete_string(string_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM strings WHERE string_id = ?', (string_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'String deleted successfully'}), 200

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5123)