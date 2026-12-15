
PRAGMA foreign_keys = ON;

-- 1. USERS
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'staff'
        CHECK (role IN ('admin', 'receptionist', 'housekeeping'))
);


-- 2. ROOM TYPES
CREATE TABLE IF NOT EXISTS room_types (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    base_price INTEGER NOT NULL CHECK (base_price > 0),
    max_occupancy INTEGER NOT NULL CHECK (max_occupancy > 0),
    description TEXT
);


-- 3. ROOMS
CREATE TABLE IF NOT EXISTS rooms (
    id INTEGER PRIMARY KEY,
    room_number INTEGER UNIQUE NOT NULL,
    room_type_id INTEGER NOT NULL,
    floor INTEGER NOT NULL CHECK (floor > 0),

    status TEXT NOT NULL DEFAULT 'ready'
        CHECK (status IN ('ready', 'maintenance', 'out_of_service')),

    FOREIGN KEY (room_type_id)
        REFERENCES room_types(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);


-- 4. RESERVATIONS
CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY,
    customer_name TEXT NOT NULL,
    room_id INTEGER NOT NULL,

    check_in_date TEXT NOT NULL,
    check_out_date TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'confirmed',
            'checked_in',
            'completed',
            'cancelled'
        )),

    total_amount INTEGER NOT NULL CHECK (total_amount >= 0),
    reservation_fee INTEGER NOT NULL CHECK (reservation_fee >= 0),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (check_out_date > check_in_date),

    FOREIGN KEY (room_id)
        REFERENCES rooms(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);


-- 5. STAYS
CREATE TABLE IF NOT EXISTS stays (
    id INTEGER PRIMARY KEY,
    reservation_id INTEGER NOT NULL UNIQUE,

    actual_check_in TEXT,
    actual_check_out TEXT,

    CHECK (
        actual_check_out IS NULL
        OR actual_check_in IS NOT NULL
    ),

    CHECK (
        actual_check_out IS NULL
        OR actual_check_out > actual_check_in
    ),

    FOREIGN KEY (reservation_id)
        REFERENCES reservations(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);


-- 6. PAYMENTS
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY,
    reservation_id INTEGER NOT NULL,

    amount INTEGER NOT NULL CHECK (amount > 0),

    payment_method TEXT NOT NULL
        CHECK (payment_method IN (
            'cash',
            'card',
            'upi',
            'bank_transfer'
        )),

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'completed',
            'failed',
            'refunded'
        )),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (reservation_id)
        REFERENCES reservations(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);


-- INDEXES

CREATE INDEX IF NOT EXISTS idx_rooms_room_type
ON rooms(room_type_id);

CREATE INDEX IF NOT EXISTS idx_reservations_room_dates
ON reservations(room_id, check_in_date, check_out_date);

CREATE INDEX IF NOT EXISTS idx_reservations_status
ON reservations(status);

CREATE INDEX IF NOT EXISTS idx_payments_reservation
ON payments(reservation_id);

CREATE TABLE sessions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    token_hash TEXT UNIQUE NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
