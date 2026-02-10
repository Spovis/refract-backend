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
    ('es-mx', 'Spanish (Mexico)'),
    ('fr-fr', 'French (France)'),
    ('fr-ca', 'French (Canada)'),
    ('de-de', 'German (Germany)'),
    ('de-at', 'German (Austria)'),
    ('zh-cn', 'Chinese (Simplified)'),
    ('zh-tw', 'Chinese (Traditional)'),
    ('ja-jp', 'Japanese (Japan)'),
    ('ko-kr', 'Korean (South Korea)');

INSERT OR IGNORE INTO items DEFAULT VALUES;

INSERT OR IGNORE INTO translations (item_id, language_id, text) VALUES
    (1, 1, 'Hello, world!'),
    (1, 2, 'Hello, world!'),
    (1, 3, 'Hola, mundo!'),
    (1, 4, 'Hola, mundo!'),
    (1, 5, 'Bonjour, le monde!'),
    (1, 6, 'Bonjour, le monde!'),
    (1, 7, 'Hallo, Welt!'),
    (1, 8, 'Hallo, Welt!'),
    (1, 9, '你好，世界！'),
    (1, 10, '你好，世界！'),
    (1, 11, 'こんにちは、世界！'),
    (1, 12, '안녕하세요, 세계!');


