import sqlite3
import os

DB_PATH = 'database.db'

def migrate():
    if not os.path.exists(DB_PATH):
        print("Database not found. Skipping migration.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # Create settings table
        print("Creating settings table...")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                penalty_per_hour REAL DEFAULT 50.0,
                grace_period_mins INTEGER DEFAULT 15
            )
        ''')
        cursor.execute('INSERT OR IGNORE INTO settings (id, penalty_per_hour, grace_period_mins) VALUES (1, 50.0, 15)')

        # Create coupons table
        print("Creating coupons table...")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS coupons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                discount_percentage REAL NOT NULL,
                valid_until DATETIME,
                usage_limit INTEGER DEFAULT 0,
                times_used INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1
            )
        ''')

        # Add columns to bikes table
        print("Adding columns to bikes table...")
        try:
            cursor.execute("ALTER TABLE bikes ADD COLUMN current_fuel_level INTEGER DEFAULT 100")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e):
                print("Column current_fuel_level already exists in bikes.")
            else:
                raise e

        # Add columns to bookings table
        print("Adding columns to bookings table...")
        columns_to_add = [
            ("actual_start_time", "DATETIME"),
            ("actual_return_time", "DATETIME"),
            ("penalty_amount", "REAL DEFAULT 0.0"),
            ("base_price", "REAL DEFAULT 0.0"),
            ("discount_amount", "REAL DEFAULT 0.0"),
            ("coupon_id", "INTEGER"),
            ("reminder_sent", "INTEGER DEFAULT 0"),
            ("penalty_rate_at_booking", "REAL DEFAULT 50.0")
        ]

        for col_name, col_type in columns_to_add:
            try:
                cursor.execute(f"ALTER TABLE bookings ADD COLUMN {col_name} {col_type}")
                print(f"Added column {col_name} to bookings.")
            except sqlite3.OperationalError as e:
                if "duplicate column name" in str(e):
                    print(f"Column {col_name} already exists in bookings.")
                else:
                    raise e
        
        conn.commit()
        print("Migration successful.")
        
    except Exception as e:
        conn.rollback()
        print(f"Migration failed: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    migrate()
