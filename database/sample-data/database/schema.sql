CREATE TABLE alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    need TEXT NOT NULL,
    description TEXT,
    landmark TEXT,
    priority TEXT CHECK (priority IN ('Critical (Red)', 'Supplies (Yellow)', 'Info (Green)')),
    status TEXT CHECK (status IN ('Open', 'Assigned', 'Claimed by Volunteer', 'Dispatched', 'Resolved')),
    source TEXT NOT NULL,
    score REAL DEFAULT 5.2,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE shelters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    beds INTEGER DEFAULT 0,
    food_packs INTEGER DEFAULT 0,
    blankets_surplus INTEGER DEFAULT 0
);

CREATE TABLE road_hazards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    location TEXT NOT NULL,
    type TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL
);

CREATE TABLE audit_logs (
    packet_id TEXT PRIMARY KEY,
    source_node TEXT NOT NULL,
    signature_hash TEXT NOT NULL,
    status TEXT NOT NULL,
    timestamp TEXT NOT NULL
);