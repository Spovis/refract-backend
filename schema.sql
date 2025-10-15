-- Strings table
CREATE TABLE IF NOT EXISTS strings (
    string_id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample data
INSERT OR IGNORE INTO strings (text) VALUES 
    ('Hello, world!'),
    ('This is a test string'),
    ('Another test string');
