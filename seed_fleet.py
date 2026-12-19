import sqlite3

vehicles = [
    # Commuter / Everyday Bikes
    ('Hero', 'Splendor Plus', '2024', '97cc', 'Standard', 200.0, 400.0, 'Petrol', '/static/images/bikes/hero_splendor_plus.jpg'),
    ('Hero', 'HF Deluxe', '2024', '97cc', 'Standard', 200.0, 350.0, 'Petrol', '/static/images/bikes/hero_hf_deluxe.jpg'),
    ('Honda', 'SP 125', '2024', '124cc', 'Standard', 200.0, 450.0, 'Petrol', '/static/images/bikes/honda_sp_125.jpg'),
    ('Bajaj', 'Pulsar 150', '2024', '150cc', 'Standard', 200.0, 600.0, 'Petrol', '/static/images/bikes/bajaj_pulsar_150.jpg'),
    ('Bajaj', 'Pulsar NS200', '2024', '200cc', 'Standard', 200.0, 900.0, 'Petrol', '/static/images/bikes/bajaj_pulsar_ns200.jpg'),
    ('TVS', 'Apache RTR 160', '2024', '160cc', 'Standard', 200.0, 700.0, 'Petrol', '/static/images/bikes/tvs_apache_rtr_160.jpg'),
    ('Yamaha', 'MT-15', '2024', '155cc', 'Standard', 200.0, 1000.0, 'Petrol', '/static/images/bikes/yamaha_mt_15.jpg'),

    # Sports Bikes
    ('Yamaha', 'R15 V4', '2024', '155cc', 'Sports', 200.0, 1100.0, 'Petrol', '/static/images/bikes/yamaha_r15_v4.jpg'),
    ('KTM', 'RC 200', '2024', '199cc', 'Sports', 200.0, 1200.0, 'Petrol', '/static/images/bikes/ktm_rc_200.jpg'),
    ('KTM', 'Duke 390', '2024', '373cc', 'Sports', 250.0, 1800.0, 'Petrol', '/static/images/bikes/ktm_duke_390.jpg'),
    ('TVS', 'Apache RR 310', '2024', '312cc', 'Sports', 200.0, 1500.0, 'Petrol', '/static/images/bikes/tvs_apache_rr_310.jpg'),
    ('Suzuki', 'Gixxer 250', '2024', '249cc', 'Sports', 200.0, 1400.0, 'Petrol', '/static/images/bikes/suzuki_gixxer_250.jpg'),

    # Scooters (Petrol & Electric)
    ('Honda', 'Activa 6G', '2024', '109cc', 'Scooty', 200.0, 500.0, 'Petrol', '/static/images/bikes/honda_activa_6g.jpg'),
    ('TVS', 'NTORQ 125', '2024', '124cc', 'Scooty', 200.0, 650.0, 'Petrol', '/static/images/bikes/tvs_ntorq_125.jpg'),
    ('TVS', 'Jupiter 125', '2024', '124cc', 'Scooty', 200.0, 600.0, 'Petrol', '/static/images/bikes/tvs_jupiter_125.jpg'),
    ('Honda', 'Dio', '2024', '109cc', 'Scooty', 200.0, 550.0, 'Petrol', '/static/images/bikes/honda_dio.jpg'),
    ('Suzuki', 'Access 125', '2024', '124cc', 'Scooty', 200.0, 620.0, 'Petrol', '/static/images/bikes/suzuki_access_125.jpg'),
    ('Suzuki', 'Burgman Street', '2024', '124cc', 'Scooty', 200.0, 750.0, 'Petrol', '/static/images/bikes/suzuki_burgman_street.jpg'),
    ('Yamaha', 'Fascino 125', '2024', '125cc', 'Scooty', 200.0, 620.0, 'Petrol', '/static/images/bikes/yamaha_fascino_125.jpg'),
    ('Ather', '450X', 'Gen 3', 'Electric', 'Electric Scooter', 200.0, 850.0, 'Electric', '/static/images/bikes/ather_450x.jpg'),
    ('Ola', 'S1 Pro', 'Gen 2', 'Electric', 'Electric Scooter', 200.0, 800.0, 'Electric', '/static/images/bikes/ola_s1_pro.jpg'),
    ('TVS', 'iQube', '2024', 'Electric', 'Electric Scooter', 200.0, 750.0, 'Electric', '/static/images/bikes/tvs_iqube.jpg'),
    ('Bajaj', 'Chetak Premium', '2024', 'Electric', 'Electric Scooter', 200.0, 800.0, 'Electric', '/static/images/bikes/bajaj_chetak_premium.jpg'),

    # Cruisers & Adventure
    ('Royal Enfield', 'Classic 350', '2024', '349cc', 'Cruiser', 200.0, 1200.0, 'Petrol', '/static/images/bikes/royalenfield_classic_350.jpg'),
    ('Royal Enfield', 'Hunter 350', '2024', '349cc', 'Standard', 200.0, 1100.0, 'Petrol', '/static/images/bikes/royalenfield_hunter_350.jpg'),
    ('Honda', 'CB350 H\'ness', '2024', '348cc', 'Cruiser', 170.0, 1300.0, 'Petrol', '/static/images/bikes/honda_cb350_hness.jpg'),
    ('Bajaj', 'Avenger Cruise 220', '2024', '220cc', 'Cruiser', 200.0, 950.0, 'Petrol', '/static/images/bikes/bajaj_avenger_cruise_220.jpg'),
    ('Royal Enfield', 'Himalayan 450', '2024', '452cc', 'Adventure', 250.0, 1800.0, 'Petrol', '/static/images/bikes/royalenfield_himalayan_450.jpg'),
    ('KTM', '390 Adventure', '2024', '373cc', 'Adventure', 280.0, 2000.0, 'Petrol', '/static/images/bikes/ktm_390_adventure.jpg'),
    ('Hero', 'Xpulse 200 4V', '2024', '199cc', 'Adventure', 200.0, 1000.0, 'Petrol', '/static/images/bikes/hero_xpulse_200_4v.jpg')
]

def seed_data():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Recreate bikes table with new schema
    cursor.execute('DROP TABLE IF EXISTS bikes')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS bikes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        brand TEXT NOT NULL,
        name TEXT NOT NULL,
        model TEXT NOT NULL,
        engine_cc TEXT NOT NULL,
        type TEXT NOT NULL,
        price_per_hour REAL NOT NULL,
        price_per_day REAL NOT NULL,
        fuel_type TEXT DEFAULT 'Petrol',
        image_url TEXT,
        status TEXT DEFAULT 'available',
        current_fuel_level INTEGER DEFAULT 100
    )
    ''')
    
    for v in vehicles:
        cursor.execute('''
            INSERT INTO bikes (brand, name, model, engine_cc, type, price_per_hour, price_per_day, fuel_type, image_url, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'available')
        ''', v)

    conn.commit()
    conn.close()
    print(f"Successfully seeded {len(vehicles)} vehicles.")

if __name__ == '__main__':
    seed_data()
