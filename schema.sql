CREATE TABLE IF NOT EXISTS items (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS languages (
    language_id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS translations (
    item_id INTEGER NOT NULL,
    translation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    language_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (item_id) REFERENCES items (item_id) ON DELETE CASCADE,
    FOREIGN KEY (language_id) REFERENCES languages (language_id) ON DELETE CASCADE
);

INSERT OR IGNORE INTO languages ( code, name) VALUES
    ('en-us', 'English (United States)'),
    ('en-gb', 'English (United Kingdom)'),
    ('es-es', 'Spanish (Spain)'),
    ('es-mx', 'Spanish (Mexico)');

INSERT OR IGNORE INTO items DEFAULT VALUES;

INSERT OR IGNORE INTO translations (item_id, language_id, text) VALUES
    (1, 1, 'Hello, world!'),
    (1, 2, 'Hello, world!'),
    (1, 3, 'Hola, mundo!'),
    (1, 4, 'Hola, mundo!');


