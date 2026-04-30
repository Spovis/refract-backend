CREATE TABLE IF NOT EXISTS items (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    slug TEXT UNIQUE,
    platform TEXT NOT NULL,
    location TEXT NOT NULL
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
    approved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (item_id) REFERENCES items (item_id) ON DELETE CASCADE,
    FOREIGN KEY (language_id) REFERENCES languages (language_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    google_id TEXT NOT NULL UNIQUE,
    preferred_language_id INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (preferred_language_id) REFERENCES languages(language_id)
);

INSERT OR IGNORE INTO languages (language_id, code, name) VALUES
    (1, 'en-us', 'English (United States)'),
    (2, 'en-gb', 'English (United Kingdom)'),
    (3, 'es-es', 'Spanish (Spain)'),
    (4, 'es-mx', 'Spanish (Mexico)'),
    (5, 'fr-fr', 'French (France)'),
    (6, 'fr-ca', 'French (Canada)'),
    (7, 'de-de', 'German (Germany)'),
    (8, 'de-at', 'German (Austria)'),
    (9, 'zh-cn', 'Chinese (Simplified)'),
    (10, 'zh-tw', 'Chinese (Traditional)'),
    (11, 'ja-jp', 'Japanese (Japan)'),
    (12, 'ko-kr', 'Korean (South Korea)');

INSERT OR IGNORE INTO items (item_id, slug, platform, location) VALUES (1, 'hello-world', 'web', 'testing');

INSERT OR IGNORE INTO translations (translation_id, item_id, language_id, text) VALUES
    (1, 1, 1, 'Hello, world!'),
    (2, 1, 2, 'Hello, world!'),
    (3, 1, 3, 'Hola, mundo!'),
    (4, 1, 4, 'Hola, mundo!'),
    (5, 1, 5, 'Bonjour, le monde!'),
    (6, 1, 6, 'Bonjour, le monde!'),
    (7, 1, 7, 'Hallo, Welt!'),
    (8, 1, 8, 'Hallo, Welt!'),
    (9, 1, 9, '你好，世界！'),
    (10, 1, 10, '你好，世界！'),
    (11, 1, 11, 'こんにちは、世界！'),
    (12, 1, 12, '안녕하세요, 세계!');

