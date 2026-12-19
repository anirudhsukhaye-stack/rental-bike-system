CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    penalty_per_hour REAL DEFAULT 50.0,
    grace_period_mins INTEGER DEFAULT 15
);

INSERT OR IGNORE INTO settings (id, penalty_per_hour, grace_period_mins) VALUES (1, 50.0, 15);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT,
    phone TEXT,
    id_proof_path TEXT,
    role TEXT DEFAULT 'user' -- 'user' or 'admin'
);

CREATE TABLE IF NOT EXISTS bikes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand TEXT NOT NULL,
    name TEXT NOT NULL,
    model TEXT NOT NULL,
    engine_cc TEXT NOT NULL,
    type TEXT NOT NULL, -- 'Mountain', 'Road', 'Electric', etc.
    price_per_hour REAL NOT NULL,
    price_per_day REAL NOT NULL,
    fuel_type TEXT DEFAULT 'Petrol', -- 'Petrol', 'Electric', 'Manual'
    image_url TEXT,
    status TEXT DEFAULT 'available', -- 'available', 'booked'
    current_fuel_level INTEGER DEFAULT 100
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    bike_id INTEGER NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    actual_start_time DATETIME,
    actual_return_time DATETIME,
    base_price REAL DEFAULT 0.0,
    discount_amount REAL DEFAULT 0.0,
    total_price REAL NOT NULL,
    penalty_amount REAL DEFAULT 0.0,
    status TEXT DEFAULT 'pending', -- 'pending', 'confirmed', 'active', 'completed', 'cancelled'
    coupon_id INTEGER,
    reminder_sent INTEGER DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users (id),
    FOREIGN KEY (bike_id) REFERENCES bikes (id),
    FOREIGN KEY (coupon_id) REFERENCES coupons (id)
);

ALTER TABLE bookings ADD COLUMN penalty_rate_at_booking REAL DEFAULT 50.0;

CREATE TABLE IF NOT EXISTS coupons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    discount_percentage REAL NOT NULL,
    valid_until DATETIME,
    usage_limit INTEGER DEFAULT 0,
    times_used INTEGER DEFAULT 0,
    is_active INTEGER DEFAULT 1
);

-- Seed some initial bikes
-- Seed the full fleet (50+ vehicles)
INSERT INTO bikes (brand, name, model, engine_cc, type, price_per_hour, price_per_day, fuel_type, image_url, status) VALUES 
('Yamaha', 'R1', '2024', '1000cc', 'Sports', 500.0, 4000.0, 'Petrol', '/static/images/bikes/yamaha_r1.jpg', 'available'),
('Kawasaki', 'Ninja H2', '2024', '998cc', 'Sports', 800.0, 6000.0, 'Petrol', '/static/images/bikes/kawasaki_ninja_h2.jpg', 'available'),
('BMW', 'S1000RR', '2024', '999cc', 'Sports', 700.0, 5500.0, 'Petrol', '/static/images/bikes/bmw_s1000rr.jpg', 'available'),
('Ducati', 'Panigale V4', '2024', '1103cc', 'Sports', 900.0, 7500.0, 'Petrol', '/static/images/bikes/ducati_panigale_v4.jpg', 'available'),
('KTM', 'RC 390', '2024', '373cc', 'Sports', 250.0, 1800.0, 'Petrol', '/static/images/bikes/ktm_rc_390.jpg', 'available'),
('TVS', 'Apache RR 310', '2024', '312cc', 'Sports', 220.0, 1600.0, 'Petrol', '/static/images/bikes/tvs_apache_rr_310.jpg', 'available'),
('Suzuki', 'Hayabusa', '2024', '1340cc', 'Sports', 1000.0, 8000.0, 'Petrol', '/static/images/bikes/suzuki_hayabusa.jpg', 'available'),
('Honda', 'CBR650R', '2024', '649cc', 'Sports', 450.0, 3500.0, 'Petrol', '/static/images/bikes/honda_cbr650r.jpg', 'available'),
('Harley Davidson', 'Fat Boy', '2024', '1868cc', 'Cruiser', 1200.0, 9000.0, 'Petrol', '/static/images/bikes/harleydavidson_fat_boy.jpg', 'available'),
('Royal Enfield', 'Meteor', '2024', '350cc', 'Cruiser', 180.0, 1400.0, 'Petrol', '/static/images/bikes/royalenfield_meteor.jpg', 'available'),
('Indian', 'Scout Bobber', '2024', '1133cc', 'Cruiser', 1100.0, 8500.0, 'Petrol', '/static/images/bikes/indian_scout_bobber.jpg', 'available'),
('Jawa', 'Perak', '2024', '334cc', 'Cruiser', 200.0, 1600.0, 'Petrol', '/static/images/bikes/jawa_perak.jpg', 'available'),
('Triumph', 'Rocket 3', '2024', '2458cc', 'Cruiser', 1500.0, 12000.0, 'Petrol', '/static/images/bikes/triumph_rocket_3.jpg', 'available'),
('Benelli', 'Imperiale 400', '2024', '374cc', 'Cruiser', 220.0, 1700.0, 'Petrol', '/static/images/bikes/benelli_imperiale_400.jpg', 'available'),
('Kawasaki', 'Vulcan S', '2024', '649cc', 'Cruiser', 400.0, 3200.0, 'Petrol', '/static/images/bikes/kawasaki_vulcan_s.jpg', 'available'),
('Bajaj', 'Avenger Cruise 220', '2024', '220cc', 'Cruiser', 120.0, 1000.0, 'Petrol', '/static/images/bikes/bajaj_avenger_cruise_220.jpg', 'available'),
('Ather', '450 Apex', 'Gen 4', 'Electric', 'Electric Scooter', 150.0, 1000.0, 'Electric', '/static/images/bikes/ather_450_apex.jpg', 'available'),
('Ola', 'S1 Pro', 'Gen 2', 'Electric', 'Electric Scooter', 130.0, 900.0, 'Electric', '/static/images/bikes/ola_s1_pro.jpg', 'available'),
('TVS', 'iQube ST', 'Gen 2', 'Electric', 'Electric Scooter', 110.0, 800.0, 'Electric', '/static/images/bikes/tvs_iqube_st.jpg', 'available'),
('Bajaj', 'Chetak Premium', '2024', 'Electric', 'Electric Scooter', 120.0, 850.0, 'Electric', '/static/images/bikes/bajaj_chetak_premium.jpg', 'available'),
('Simple', 'One', 'Gen 1', 'Electric', 'Electric Scooter', 140.0, 950.0, 'Electric', '/static/images/bikes/simple_one.jpg', 'available'),
('Vida', 'V1 Pro', 'Gen 1', 'Electric', 'Electric Scooter', 125.0, 880.0, 'Electric', '/static/images/bikes/vida_v1_pro.jpg', 'available'),
('River', 'Indie', 'Utility', 'Electric', 'Electric Scooter', 135.0, 920.0, 'Electric', '/static/images/bikes/river_indie.jpg', 'available'),
('Ultraviolette', 'F77', 'Recon', 'Electric', 'Electric Scooter', 300.0, 2200.0, 'Electric', '/static/images/bikes/ultraviolette_f77.jpg', 'available'),
('Honda', 'CB350 H''ness', '2024', '350cc', 'Standard', 170.0, 1300.0, 'Petrol', '/static/images/bikes/honda_cb350_hness.jpg', 'available'),
('Royal Enfield', 'Hunter 350', '2024', '350cc', 'Standard', 160.0, 1200.0, 'Petrol', '/static/images/bikes/royalenfield_hunter_350.jpg', 'available'),
('Triumph', 'Speed 400', '2024', '398cc', 'Standard', 280.0, 2000.0, 'Petrol', '/static/images/bikes/triumph_speed_400.jpg', 'available'),
('KTM', 'Duke 200', '2024', '200cc', 'Standard', 180.0, 1400.0, 'Petrol', '/static/images/bikes/ktm_duke_200.jpg', 'available'),
('Yamaha', 'MT-15', '2024', '155cc', 'Standard', 170.0, 1300.0, 'Petrol', '/static/images/bikes/yamaha_mt_15.jpg', 'available'),
('Bajaj', 'Pulsar NS200', '2024', '200cc', 'Standard', 150.0, 1100.0, 'Petrol', '/static/images/bikes/bajaj_pulsar_ns200.jpg', 'available'),
('TVS', 'Ronin', '2024', '225cc', 'Standard', 170.0, 1300.0, 'Petrol', '/static/images/bikes/tvs_ronin.jpg', 'available'),
('Suzuki', 'Gixxer 250', '2024', '250cc', 'Standard', 200.0, 1600.0, 'Petrol', '/static/images/bikes/suzuki_gixxer_250.jpg', 'available'),
('Royal Enfield', 'Himalayan 450', '2024', '450cc', 'Adventure', 250.0, 1800.0, 'Petrol', '/static/images/bikes/royalenfield_himalayan_450.jpg', 'available'),
('BMW', 'R1250 GS', '2024', '1254cc', 'Adventure', 1400.0, 11000.0, 'Petrol', '/static/images/bikes/bmw_r1250_gs.jpg', 'available'),
('KTM', '390 Adventure', '2024', '373cc', 'Adventure', 300.0, 2200.0, 'Petrol', '/static/images/bikes/ktm_390_adventure.jpg', 'available'),
('Honda', 'Africa Twin', '2024', '1084cc', 'Adventure', 1200.0, 9500.0, 'Petrol', '/static/images/bikes/honda_africa_twin.jpg', 'available'),
('Triumph', 'Tiger 900', '2024', '888cc', 'Adventure', 1000.0, 8000.0, 'Petrol', '/static/images/bikes/triumph_tiger_900.jpg', 'available'),
('Suzuki', 'V-Strom 650XT', '2024', '645cc', 'Adventure', 500.0, 4000.0, 'Petrol', '/static/images/bikes/suzuki_vstrom_650xt.jpg', 'available'),
('Hero', 'Xpulse 200 4V', '2024', '200cc', 'Adventure', 140.0, 1000.0, 'Petrol', '/static/images/bikes/hero_xpulse_200_4v.jpg', 'available'),
('Yezdi', 'Adventure', '2024', '334cc', 'Adventure', 220.0, 1700.0, 'Petrol', '/static/images/bikes/yezdi_adventure.jpg', 'available'),
('Honda', 'Activa 6G', '2024', '110cc', 'Scooty', 80.0, 600.0, 'Petrol', '/static/images/bikes/honda_activa_6g.jpg', 'available'),
('TVS', 'Jupiter 125', '2024', '125cc', 'Scooty', 90.0, 650.0, 'Petrol', '/static/images/bikes/tvs_jupiter_125.jpg', 'available'),
('Suzuki', 'Access 125', '2024', '125cc', 'Scooty', 95.0, 700.0, 'Petrol', '/static/images/bikes/suzuki_access_125.jpg', 'available'),
('Yamaha', 'Fascino 125', '2024', '125cc', 'Scooty', 90.0, 650.0, 'Petrol', '/static/images/bikes/yamaha_fascino_125.jpg', 'available'),
('Aprilia', 'SR 160', '2024', '160cc', 'Scooty', 140.0, 1000.0, 'Petrol', '/static/images/bikes/aprilia_sr_160.jpg', 'available'),
('Vespa', 'VXL 150', '2024', '150cc', 'Scooty', 150.0, 1100.0, 'Petrol', '/static/images/bikes/vespa_vxl_150.jpg', 'available'),
('TVS', 'NTORQ 125', '2024', '125cc', 'Scooty', 100.0, 750.0, 'Petrol', '/static/images/bikes/tvs_ntorq_125.jpg', 'available'),
('Hero', 'Pleasure+ Xtec', '2024', '110cc', 'Scooty', 75.0, 550.0, 'Petrol', '/static/images/bikes/hero_pleasure_xtec.jpg', 'available'),
('Honda', 'Dio', '2024', '110cc', 'Scooty', 85.0, 620.0, 'Petrol', '/static/images/bikes/honda_dio.jpg', 'available'),
('Suzuki', 'Burgman Street', '2024', '125cc', 'Scooty', 110.0, 800.0, 'Petrol', '/static/images/bikes/suzuki_burgman_street.jpg', 'available');

INSERT INTO users (username, email, password_hash, role) VALUES 
('admin', 'admin@bikerent.com', 'scrypt:32768:8:1$Yx6q0uNlZtXp$a8566416f56e9f298f3c4c9e8e2e2a5f5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0', 'admin');

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_read INTEGER DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    bike_id INTEGER NOT NULL,
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id),
    FOREIGN KEY (bike_id) REFERENCES bikes (id)
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    payment_method TEXT NOT NULL, -- 'Card', 'UPI'
    transaction_id TEXT NOT NULL UNIQUE,
    status TEXT DEFAULT 'success', -- 'success', 'failed', 'pending'
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings (id),
    FOREIGN KEY (user_id) REFERENCES users (id)
);
