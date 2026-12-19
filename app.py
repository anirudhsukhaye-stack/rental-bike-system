from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection, init_db
from migrate_db import migrate
from datetime import datetime, timedelta
import json
import os
import shutil
import uuid
import math
import sqlite3

app = Flask(__name__)
app.secret_key = 'dev_secret_key_for_rental_app' # Stable key for development
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 # 16MB limit

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# Ensure database is initialized and migrated
init_db()
migrate()

def add_notification(user_id, message):
    conn = get_db_connection()
    conn.execute('INSERT INTO notifications (user_id, message) VALUES (?, ?)', (user_id, message))
    conn.commit()
    conn.close()

@app.context_processor
def inject_notifications():
    if 'user_id' in session:
        conn = get_db_connection()
        count = conn.execute('SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0', (session['user_id'],)).fetchone()[0]
        settings = conn.execute('SELECT * FROM settings WHERE id = 1').fetchone()
        conn.close()
        return dict(unread_count=count, global_settings=settings)
    
    conn = get_db_connection()
    settings = conn.execute('SELECT * FROM settings WHERE id = 1').fetchone()
    conn.close()
    return dict(unread_count=0, global_settings=settings)

@app.before_request
def check_reminders():
    if 'user_id' in session:
        now = datetime.now()
        conn = get_db_connection()
        
        # Check active bookings ending in next 30 mins that haven't been reminded
        upcoming = conn.execute('''
            SELECT id, end_time, bike_id FROM bookings 
            WHERE user_id = ? AND status = 'active' AND reminder_sent = 0
        ''', (session['user_id'],)).fetchall()
        
        for b in upcoming:
            end_time = datetime.strptime(b['end_time'], '%Y-%m-%dT%H:%M')
            if 0 < (end_time - now).total_seconds() <= 1800: # within 30 mins
                bike = conn.execute('SELECT name FROM bikes WHERE id = ?', (b['bike_id'],)).fetchone()
                msg = f"Reminder: Your ride on {bike['name']} is ending at {b['end_time']}."
                conn.execute('INSERT INTO notifications (user_id, message) VALUES (?, ?)', (session['user_id'], msg))
                conn.execute('UPDATE bookings SET reminder_sent = 1 WHERE id = ?', (b['id'],))
        
        conn.commit()
        conn.close()

@app.route('/')
def index():
    now = datetime.now().strftime('%Y-%m-%dT%H:%M')
    
    conn = get_db_connection()
    # Check for current availability for featured bikes, prioritizing maintenance
    sql = '''
        SELECT b.*, 
        CASE 
            WHEN b.status = 'maintenance' THEN 'maintenance'
            WHEN b.status = 'unavailable' THEN 'unavailable'
            WHEN EXISTS (
                SELECT 1 FROM bookings bk 
                WHERE bk.bike_id = b.id 
                AND bk.status = 'confirmed' 
                AND bk.start_time <= ? 
                AND bk.end_time >= ?
            ) THEN 'booked' 
            ELSE 'available' 
        END as current_status
        FROM bikes b LIMIT 3
    '''
    bikes = conn.execute(sql, (now, now)).fetchall()
    conn.close()
    return render_template('index.html', bikes=bikes)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        # Check if user already exists
        conn = get_db_connection()
        existing = conn.execute('SELECT * FROM users WHERE username = ? OR email = ?', (username, email)).fetchone()
        
        if existing:
            conn.close()
            flash('Username or Email already exists.', 'error')
            return render_template('signup.html')
            
        hashed_password = generate_password_hash(password)
        conn.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                     (username, email, hashed_password))
        conn.commit()
        conn.close()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
            
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'error')
            
    return render_template('login.html')

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        
        if user:
            session['reset_email'] = email
            return redirect(url_for('reset_password'))
        else:
            flash('No account found with that email.', 'error')
            
    return render_template('forgot_password.html')

@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if 'reset_email' not in session:
        return redirect(url_for('forgot_password'))
        
    if request.method == 'POST':
        new_password = request.form['new_password']
        
        conn = get_db_connection()
        hashed_password = generate_password_hash(new_password)
        conn.execute('UPDATE users SET password_hash = ? WHERE email = ?', 
                     (hashed_password, session['reset_email']))
        conn.commit()
        conn.close()
        
        session.pop('reset_email')
        flash('Password reset successful! Please login.', 'success')
        return redirect(url_for('login'))
            
    return render_template('reset_password.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/catalog')
def catalog():
    now = datetime.now().strftime('%Y-%m-%dT%H:%M')
    
    query = request.args.get('q', '')
    status_filter = request.args.get('status', 'all')
    type_filter = request.args.get('type', 'all')
    max_price = request.args.get('max_price', '')

    # Subquery to check for current active bookings, but prioritize maintenance status
    sql = '''
        SELECT b.*, 
        CASE 
            WHEN b.status = 'maintenance' THEN 'maintenance'
            WHEN b.status = 'unavailable' THEN 'unavailable'
            WHEN EXISTS (
                SELECT 1 FROM bookings bk 
                WHERE bk.bike_id = b.id 
                AND bk.status = 'confirmed' 
                AND bk.start_time <= ? 
                AND bk.end_time >= ?
            ) THEN 'booked' 
            ELSE 'available' 
        END as current_status,
        (SELECT AVG(rating) FROM reviews WHERE bike_id = b.id) as avg_rating,
        (SELECT COUNT(*) FROM reviews WHERE bike_id = b.id) as review_count
        FROM bikes b WHERE 1=1
    '''
    params = [now, now]

    if query:
        sql += ' AND b.name LIKE ?'
        params.append(f'%{query}%')
    
    if type_filter != 'all':
        sql += ' AND b.fuel_type = ?'
        params.append(type_filter)
    
    if max_price:
        sql += ' AND b.price_per_hour <= ?'
        params.append(float(max_price))

    conn = get_db_connection()
    bikes = conn.execute(sql, params).fetchall()
    
    # Filter by status in memory
    if status_filter != 'all':
        bikes = [b for b in bikes if b['current_status'] == status_filter]
        
    conn.close()
    
    return render_template('catalog.html', 
                           bikes=bikes, 
                           current_q=query,
                           current_filter=status_filter,
                           current_type=type_filter,
                           current_max_price=max_price)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    now = datetime.now().strftime('%Y-%m-%dT%H:%M')
    
    conn = get_db_connection()
    all_bookings = conn.execute('''
        SELECT b.id, b.bike_id, bk.name, b.start_time, b.end_time, 
               b.actual_start_time, b.actual_return_time, b.total_price, 
               b.penalty_amount, b.discount_amount, b.status 
        FROM bookings b 
        JOIN bikes bk ON b.bike_id = bk.id 
        WHERE b.user_id = ?
        ORDER BY b.start_time DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()
    
    current_bookings = []
    previous_bookings = []
    
    for b in all_bookings:
        if b['status'] in ['confirmed', 'pending_approval', 'active'] and b['end_time'] > now:
            current_bookings.append(b)
        elif b['status'] == 'active':
            current_bookings.append(b)
        else:
            previous_bookings.append(b)
    
    return render_template('dashboard.html', 
                           current_bookings=current_bookings, 
                           previous_bookings=previous_bookings)

@app.route('/book/<int:bike_id>', methods=['GET', 'POST'])
def book(bike_id):
    if 'user_id' not in session:
        flash('Please login to book a bike.', 'info')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    bike = conn.execute('SELECT * FROM bikes WHERE id = ?', (bike_id,)).fetchone()
    
    if request.method == 'POST':
        start_time_str = request.form['start_time']
        end_time_str = request.form['end_time']
        
        start_time = datetime.strptime(start_time_str, '%Y-%m-%dT%H:%M')
        end_time = datetime.strptime(end_time_str, '%Y-%m-%dT%H:%M')
        
        if end_time <= start_time:
            conn.close()
            flash('End time must be after start time.', 'error')
            return render_template('book.html', bike=bike)
            
        duration = end_time - start_time
        duration_hours = duration.total_seconds() / 3600
        
        if duration_hours < 0.5:
            conn.close()
            flash('Minimum booking duration is 30 minutes.', 'error')
            return render_template('book.html', bike=bike)
            
        # Dynamic pricing
        start_day = start_time.weekday()
        start_hour = start_time.hour
        multiplier = 1.0
        if start_day >= 5: # Weekend (Saturday/Sunday)
            multiplier += 0.2
        if 17 <= start_hour <= 20: # Peak Hours (5PM to 8PM)
            multiplier += 0.3
            
        base_price_per_hour = bike['price_per_hour'] * multiplier
        base_price = round(base_price_per_hour * duration_hours, 2)
        total_price = base_price
        
        # Check for overlapping bookings (Standard interval intersection)
        overlap = conn.execute('''
            SELECT * FROM bookings 
            WHERE bike_id = ? 
            AND status NOT IN ('cancelled', 'rejected')
            AND start_time < ? AND end_time > ?
        ''', (bike_id, end_time_str, start_time_str)).fetchone()

        if overlap:
            conn.close()
            flash('This bike is already booked for the selected time period.', 'error')
            return render_template('book.html', bike=bike)
        
        conn.close()
        
        # Store temporary booking info in session for checkout
        session['pending_booking'] = {
            'bike_id': bike_id,
            'bike_name': bike['name'],
            'start_time': start_time_str,
            'end_time': end_time_str,
            'duration': duration_hours,
            'base_price': base_price,
            'discount_amount': 0.0,
            'total_price': total_price,
            'coupon_id': None,
            'coupon_code': None
        }
        
        return redirect(url_for('checkout'))
        
    conn.close()
    return render_template('book.html', bike=bike)

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session or 'pending_booking' not in session:
        return redirect(url_for('catalog'))
    
    booking = session['pending_booking']
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'apply_coupon':
            coupon_code = request.form.get('coupon_code')
            conn = get_db_connection()
            coupon = conn.execute('SELECT * FROM coupons WHERE code = ? AND is_active = 1', (coupon_code,)).fetchone()
            
            if coupon:
                # Check usage limit
                if coupon['usage_limit'] > 0 and coupon['times_used'] >= coupon['usage_limit']:
                    flash('Coupon usage limit reached.', 'error')
                else:
                    # Update booking in session
                    booking['coupon_id'] = coupon['id']
                    booking['coupon_code'] = coupon['code']
                    booking['discount_amount'] = (booking['base_price'] * coupon['discount_percentage']) / 100
                    booking['total_price'] = booking['base_price'] - booking['discount_amount']
                    session['pending_booking'] = booking
                    flash(f'Coupon {coupon_code} applied! You saved ₹{booking["discount_amount"]}', 'success')
            else:
                flash('Invalid or inactive coupon code.', 'error')
            conn.close()
            return redirect(url_for('checkout'))
            
        elif action == 'pay':
            payment_method = request.form.get('payment_method', 'Card')
            if payment_method == 'UPI':
                return redirect(url_for('payment_upi'))
            else:
                # Card payment - proceed to process
                return redirect(url_for('process_payment', method='Card'))
                
    return render_template('checkout.html', booking=booking)

@app.route('/payment/upi')
def payment_upi():
    if 'user_id' not in session or 'pending_booking' not in session:
        return redirect(url_for('index'))
    booking = session['pending_booking']
    return render_template('payment_upi.html', booking=booking)

@app.route('/payment/process')
def process_payment():
    if 'user_id' not in session or 'pending_booking' not in session:
        return redirect(url_for('index'))
        
    method = request.args.get('method', 'UPI')
    booking = session['pending_booking']
    
    transaction_id = str(uuid.uuid4()).upper()[:12]
    
    conn = get_db_connection()
    # Ensure payments table exists (defensive)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            payment_method TEXT NOT NULL,
            transaction_id TEXT NOT NULL UNIQUE,
            status TEXT DEFAULT 'success',
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (booking_id) REFERENCES bookings (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Save Booking
    settings = conn.execute('SELECT * FROM settings WHERE id = 1').fetchone()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO bookings (user_id, bike_id, start_time, end_time, base_price, discount_amount, total_price, coupon_id, status, penalty_rate_at_booking)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (session['user_id'], booking['bike_id'], booking['start_time'], 
          booking['end_time'], booking['base_price'], booking['discount_amount'], 
          booking['total_price'], booking['coupon_id'], 'confirmed', settings['penalty_per_hour']))
    booking_id = cur.lastrowid
    
    # Save Payment
    conn.execute('''
        INSERT INTO payments (booking_id, user_id, amount, payment_method, transaction_id, status)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (booking_id, session['user_id'], booking['total_price'], method, transaction_id, 'success'))
    
    if booking['coupon_id']:
        conn.execute('UPDATE coupons SET times_used = times_used + 1 WHERE id = ?', (booking['coupon_id'],))
    
    conn.commit()
    conn.close()
    
    # Notification
    add_notification(session['user_id'], f"Payment of ₹{booking['total_price']} via {method} successful. Transaction ID: {transaction_id}. Your booking is confirmed.")
    
    # Clear session
    session.pop('pending_booking')
    
    return redirect(url_for('payment_success', tx_id=transaction_id))

@app.route('/payment/success')
def payment_success():
    tx_id = request.args.get('tx_id')
    return render_template('payment_success.html', tx_id=tx_id)

@app.route('/my-payments')
def payment_history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    # Ensure payments table exists
    conn.execute('CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY AUTOINCREMENT, booking_id INTEGER NOT NULL, user_id INTEGER NOT NULL, amount REAL NOT NULL, payment_method TEXT NOT NULL, transaction_id TEXT NOT NULL UNIQUE, status TEXT DEFAULT "success", timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)')
    
    payments = conn.execute('''
        SELECT p.*, bk.name as bike_name, b.start_time, b.status as booking_status
        FROM payments p
        JOIN bookings b ON p.booking_id = b.id
        JOIN bikes bk ON b.bike_id = bk.id
        WHERE p.user_id = ?
        ORDER BY p.timestamp DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()
    return render_template('payment_history.html', payments=payments)

@app.route('/admin/payments')
def admin_payments():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    payments = conn.execute('''
        SELECT p.*, u.username, bk.name as bike_name
        FROM payments p
        JOIN users u ON p.user_id = u.id
        JOIN bookings b ON p.booking_id = b.id
        JOIN bikes bk ON b.bike_id = bk.id
        ORDER BY p.timestamp DESC
    ''').fetchall()
    conn.close()
    return render_template('admin_payments.html', payments=payments)

@app.route('/admin/booking/<int:booking_id>/<action>')
def admin_booking_action(booking_id, action):
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('index'))
    
    status_map = {
        'approve': 'confirmed',
        'reject': 'rejected',
        'cancel': 'cancelled'
    }
    
    if action not in status_map:
        flash('Invalid action.', 'error')
        return redirect(url_for('admin_bookings'))
        
    new_status = status_map[action]
    
    conn = get_db_connection()
    booking = conn.execute('SELECT b.*, bk.name FROM bookings b JOIN bikes bk ON b.bike_id = bk.id WHERE b.id = ?', (booking_id,)).fetchone()
    conn.execute('UPDATE bookings SET status = ? WHERE id = ?', (new_status, booking_id))
    conn.commit()
    conn.close()
    
    # Booking Confirmation/Update Notification
    msg = f"Your booking for {booking['name']} has been {new_status}."
    add_notification(booking['user_id'], msg)
    
    flash(f'Booking #{booking_id} has been {new_status}.', 'success')
    return redirect(url_for('admin_bookings'))

@app.route('/start_ride/<int:booking_id>')
def start_ride(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    booking = conn.execute('SELECT * FROM bookings WHERE id = ? AND user_id = ? AND status = "confirmed"', 
                           (booking_id, session['user_id'])).fetchone()
                           
    if booking:
        now_str = datetime.now().strftime('%Y-%m-%dT%H:%M')
        conn.execute('UPDATE bookings SET status = "active", actual_start_time = ? WHERE id = ?', (now_str, booking_id))
        conn.commit()
        flash('Ride started successfully!', 'success')
    else:
        flash('Invalid booking or not ready to start.', 'error')
        
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/end_ride/<int:booking_id>', methods=['GET', 'POST'])
def end_ride(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    booking = conn.execute('SELECT b.*, bk.price_per_hour, bk.name as bike_name FROM bookings b JOIN bikes bk ON b.bike_id = bk.id WHERE b.id = ? AND b.user_id = ? AND b.status = "active"', 
                           (booking_id, session['user_id'])).fetchone()
                           
    if not booking:
        conn.close()
        flash('Invalid booking or not active.', 'error')
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        fuel_level = request.form.get('fuel_level', 100)
        
        now = datetime.now()
        now_str = now.strftime('%Y-%m-%dT%H:%M')
        end_time = datetime.strptime(booking['end_time'], '%Y-%m-%dT%H:%M')
        
        penalty = 0.0
        # Check against grace period from settings
        conn_s = get_db_connection()
        settings = conn_s.execute('SELECT * FROM settings WHERE id = 1').fetchone()
        conn_s.close()

        grace_seconds = settings['grace_period_mins'] * 60
        if (now - end_time).total_seconds() > grace_seconds:
            seconds_late = (now - end_time).total_seconds()
            hours_late = math.ceil(seconds_late / 3600)
            penalty_rate = booking['penalty_rate_at_booking'] or settings['penalty_per_hour']
            penalty = round(hours_late * penalty_rate, 2)
            
        conn.execute('''
            UPDATE bookings 
            SET status = "completed", actual_return_time = ?, penalty_amount = ? 
            WHERE id = ?
        ''', (now_str, penalty, booking_id))
        
        conn.execute('UPDATE bikes SET current_fuel_level = ? WHERE id = ?', (fuel_level, booking['bike_id']))
        conn.commit()
        conn.close()
        
        if penalty > 0:
            flash(f'Ride ended. A late penalty of ₹{penalty} has been applied ({hours_late} hours late).', 'warning')
        else:
            flash('Ride ended successfully and on time!', 'success')
            
        return redirect(url_for('dashboard'))
        
    conn.close()
    return render_template('end_ride.html', booking=booking)

@app.route('/admin/coupons', methods=['GET', 'POST'])
def admin_coupons():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    if request.method == 'POST':
        code = request.form['code']
        discount = float(request.form['discount_percentage'])
        valid_until = request.form.get('valid_until') or None
        usage_limit = int(request.form.get('usage_limit', 0))
        
        try:
            conn.execute('INSERT INTO coupons (code, discount_percentage, valid_until, usage_limit) VALUES (?, ?, ?, ?)',
                         (code, discount, valid_until, usage_limit))
            conn.commit()
            flash('Coupon created successfully.', 'success')
        except sqlite3.IntegrityError:
            flash('Coupon code already exists.', 'error')
            
    coupons = conn.execute('SELECT * FROM coupons ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('admin_coupons.html', coupons=coupons)

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    return render_template('profile.html', user=user)

@app.route('/profile/edit', methods=['GET', 'POST'])
def edit_profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    if request.method == 'POST':
        full_name = request.form['full_name']
        phone = request.form['phone']
        id_proof = request.files.get('id_proof')
        
        id_proof_path = user['id_proof_path']
        if id_proof and id_proof.filename:
            filename = f"user_{session['user_id']}_{id_proof.filename}"
            id_proof_path = os.path.join('uploads', filename)
            id_proof.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        conn.execute('''
            UPDATE users SET full_name = ?, phone = ?, id_proof_path = ? 
            WHERE id = ?
        ''', (full_name, phone, id_proof_path, session['user_id']))
        conn.commit()
        conn.close()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))
        
    conn.close()
    return render_template('edit_profile.html', user=user)

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'role' not in session or session['role'] != 'admin':
        flash('Access Denied: Admin only.', 'error')
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    total_users = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    total_bikes = conn.execute('SELECT COUNT(*) FROM bikes').fetchone()[0]
    total_bookings = conn.execute('SELECT COUNT(*) FROM bookings').fetchone()[0]
    total_earnings = conn.execute('SELECT SUM(total_price + penalty_amount) FROM bookings WHERE status = "completed" OR status = "confirmed" OR status = "active"').fetchone()[0] or 0
    total_penalties = conn.execute('SELECT SUM(penalty_amount) FROM bookings WHERE status = "completed"').fetchone()[0] or 0
    
    # Additional scalar metrics
    available_bikes = conn.execute("SELECT COUNT(*) FROM bikes WHERE status = 'available'").fetchone()[0]
    active_rentals = conn.execute("SELECT COUNT(*) FROM bookings WHERE status = 'active'").fetchone()[0]
    
    # Weekly users: distinct users who made bookings in the last 7 days
    today = datetime.now().date()
    seven_days_ago = (today - timedelta(days=7)).strftime('%Y-%m-%d')
    weekly_users = conn.execute("SELECT COUNT(DISTINCT user_id) FROM bookings WHERE start_time >= ?", (seven_days_ago,)).fetchone()[0]
    
    # Pending payments: payments with status='pending' + bookings in pending states without a successful payment
    pending_pay_count = conn.execute("SELECT COUNT(*) FROM payments WHERE status = 'pending'").fetchone()[0]
    pending_booking_count = conn.execute('''
        SELECT COUNT(*) FROM bookings 
        WHERE status IN ('pending', 'pending_approval') 
        AND id NOT IN (SELECT booking_id FROM payments WHERE status = 'success')
    ''').fetchone()[0]
    pending_payments = pending_pay_count + pending_booking_count
    
    # Weekly earnings: earnings per day for the last 7 days (from payments)
    weekly_earnings = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_str = day.strftime('%Y-%m-%d')
        day_label = day.strftime('%a')
        amount = conn.execute("SELECT COALESCE(SUM(amount), 0) FROM payments WHERE status='success' AND date(timestamp) = ?", (day_str,)).fetchone()[0]
        weekly_earnings.append({"day": day_label, "amount": round(amount, 2)})
    
    # Bikes by type
    bikes_by_type_rows = conn.execute('SELECT type, COUNT(*) as cnt FROM bikes GROUP BY type').fetchall()
    bikes_by_type = [{"type": row['type'], "count": row['cnt']} for row in bikes_by_type_rows]
    
    # Rental status counts
    rental_status_rows = conn.execute('SELECT status, COUNT(*) as cnt FROM bookings GROUP BY status').fetchall()
    rental_status_counts = [{"status": row['status'], "count": row['cnt']} for row in rental_status_rows]
    
    # Monthly users: unique booking users per month for the last 6 months
    monthly_users = []
    for i in range(5, -1, -1):
        month_date = today.replace(day=1)
        for _ in range(i):
            month_date = (month_date - timedelta(days=1)).replace(day=1)
        month_label = month_date.strftime('%b')
        month_str = month_date.strftime('%Y-%m')
        count = conn.execute("SELECT COUNT(DISTINCT user_id) FROM bookings WHERE strftime('%%Y-%%m', start_time) = ?", (month_str,)).fetchone()[0]
        monthly_users.append({"month": month_label, "count": count})
    
    # Late Returns List
    late_bookings = conn.execute('''
        SELECT b.id, u.username, bk.name as bike_name, b.end_time, b.actual_return_time, b.penalty_amount 
        FROM bookings b 
        JOIN users u ON b.user_id = u.id 
        JOIN bikes bk ON b.bike_id = bk.id 
        WHERE b.penalty_amount > 0
        ORDER BY b.actual_return_time DESC
    ''').fetchall()
    
    # Recent Bookings for list
    recent_bookings = conn.execute('''
        SELECT b.id, u.username, bk.name as bike_name, b.start_time, b.status, b.total_price 
        FROM bookings b 
        JOIN users u ON b.user_id = u.id 
        JOIN bikes bk ON b.bike_id = bk.id 
        ORDER BY b.id DESC LIMIT 5
    ''').fetchall()
    
    # Recent Users
    recent_users = conn.execute('SELECT id, username, email, role FROM users ORDER BY id DESC LIMIT 5').fetchall()
    
    conn.close()
    return render_template('admin_dashboard.html', 
                           total_users=total_users, 
                           total_bikes=total_bikes,
                           total_bookings=total_bookings, 
                           total_earnings=round(total_earnings, 2),
                           total_penalties=round(total_penalties, 2),
                           recent_bookings=recent_bookings,
                           late_bookings=late_bookings,
                           recent_users=recent_users,
                           available_bikes=available_bikes,
                           active_rentals=active_rentals,
                           weekly_users=weekly_users,
                           pending_payments=pending_payments,
                           weekly_earnings_json=json.dumps(weekly_earnings),
                           bikes_by_type_json=json.dumps(bikes_by_type),
                           rental_status_json=json.dumps(rental_status_counts),
                           monthly_users_json=json.dumps(monthly_users))

@app.route('/admin/settings', methods=['GET', 'POST'])
def admin_settings():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    if request.method == 'POST':
        penalty = float(request.form['penalty_per_hour'])
        grace = int(request.form['grace_period_mins'])
        
        conn.execute('UPDATE settings SET penalty_per_hour = ?, grace_period_mins = ? WHERE id = 1',
                     (penalty, grace))
        conn.commit()
        flash('Settings updated successfully.', 'success')
        
    settings = conn.execute('SELECT * FROM settings WHERE id = 1').fetchone()
    conn.close()
    return render_template('admin_settings.html', settings=settings)


@app.route('/admin/users')
def admin_users():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    users = conn.execute('SELECT * FROM users').fetchall()
    conn.close()
    return render_template('admin_users.html', users=users)

@app.route('/admin/user/<int:user_id>/<action>')
def admin_user_action(user_id, action):
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('index'))
        
    if action not in ['promote', 'demote']:
        flash('Invalid action.', 'error')
        return redirect(url_for('admin_users'))
        
    # Prevent demoting oneself
    if user_id == session['user_id'] and action == 'demote':
        flash('You cannot demote yourself.', 'error')
        return redirect(url_for('admin_users'))
        
    new_role = 'admin' if action == 'promote' else 'user'
    
    conn = get_db_connection()
    conn.execute('UPDATE users SET role = ? WHERE id = ?', (new_role, user_id))
    conn.commit()
    conn.close()
    
    flash(f'User role updated to {new_role}.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/bookings')
def admin_bookings():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    bookings = conn.execute('''
        SELECT b.*, u.username, bk.name as bike_name 
        FROM bookings b 
        JOIN users u ON b.user_id = u.id 
        JOIN bikes bk ON b.bike_id = bk.id 
        ORDER BY b.id DESC
    ''').fetchall()
    conn.close()
    return render_template('admin_bookings.html', bookings=bookings)

@app.route('/admin/force-seed')
def force_seed():
    if 'role' not in session or session['role'] != 'admin':
        flash('Access Denied.', 'error')
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    # Clear existing bikes
    conn.execute('DELETE FROM bikes')
    
    vehicles = [
        ('Yamaha', 'R15 V4', '2024', '155cc', 'Sports', 180.0, 1400.0, 'Petrol', '/static/images/bikes/yamaha_r15.jpg'),
        ('Yamaha', 'R15 (Track Edition)', '2024', '155cc', 'Sports', 220.0, 1800.0, 'Petrol', '/static/images/bikes/bike4.jpg'),
        ('KTM', 'Duke 390', '2024', '373cc', 'Standard', 300.0, 2200.0, 'Petrol', '/static/images/bikes/ktm_duke.jpg'),
        ('KTM', 'Duke 250', '2024', '250cc', 'Standard', 250.0, 1800.0, 'Petrol', '/static/images/bikes/bike2.jpg'),
        ('Royal Enfield', 'Classic 350', '2024', '350cc', 'Cruiser', 200.0, 1500.0, 'Petrol', '/static/images/bikes/royal_enfield.jpg'),
        ('Royal Enfield', 'Classic (Atmospheric)', '2024', '350cc', 'Cruiser', 180.0, 1400.0, 'Petrol', '/static/images/bikes/bike1.jpg'),
        ('TVS', 'Apache RTR', '2024', '200cc', 'Sports', 170.0, 1300.0, 'Petrol', '/static/images/bikes/tvs_apache.jpg'),
        ('Hero', 'Xpulse 200', '2024', '200cc', 'Adventure', 140.0, 1000.0, 'Petrol', '/static/images/bikes/bike5.jpg'),
        ('Ather', '450 Apex', 'Gen 4', 'Electric', 'Electric Scooter', 150.0, 1000.0, 'Electric', '/static/images/bikes/bike3.jpg'),
        ('TVS', 'iQube ST', 'Gen 2', 'Electric', 'Electric Scooter', 110.0, 800.0, 'Electric', '/static/images/bikes/bike6.jpg')
    ]
    
    for v in vehicles:
        conn.execute('''
            INSERT INTO bikes (brand, name, model, engine_cc, type, price_per_hour, price_per_day, fuel_type, image_url, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'available')
        ''', v)
        
    conn.commit()
    conn.close()
    return redirect(url_for('catalog'))

@app.route('/admin/setup-images')
def setup_images():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('index'))
    
    mapping = {
        'temp_images/bike1.png': 'static/images/bikes/bike1.jpg',
        'temp_images/bike2.png': 'static/images/bikes/bike2.jpg',
        'temp_images/bike3.png': 'static/images/bikes/bike3.jpg',
        'temp_images/bike4.png': 'static/images/bikes/bike4.jpg',
        'temp_images/bike5.png': 'static/images/bikes/bike5.jpg',
        'temp_images/bike6.png': 'static/images/bikes/bike6.jpg'
    }
    
    target_dir = os.path.join(app.root_path, 'static', 'images', 'bikes')
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)
        
    results = []
    for src, dst_rel in mapping.items():
        dst = os.path.join(app.root_path, dst_rel)
        try:
            if os.path.exists(src):
                shutil.copy(src, dst)
                results.append(f"Copied {os.path.basename(src)} to {dst_rel}")
            else:
                results.append(f"Source not found: {src}")
        except Exception as e:
            results.append(f"Error copying {src}: {str(e)}")
            
    # Also copy existing images to the new bikes folder
    img_dir = os.path.join(app.root_path, 'static', 'img')
    if os.path.exists(img_dir):
        for f in os.listdir(img_dir):
            if f.endswith(('.jpg', '.png')):
                shutil.copy(os.path.join(img_dir, f), os.path.join(target_dir, f))
                
    return "<br>".join(results) + "<br><br>Setup complete. <a href='/admin/force-seed'>Now run Force Seed</a>"

@app.route('/admin/bikes', methods=['GET', 'POST'])
def admin_bikes():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    if request.method == 'POST':
        brand = request.form['brand']
        name = request.form['name']
        model = request.form['model']
        engine_cc = request.form['engine_cc']
        b_type = request.form['type']
        price_hr = float(request.form['price_per_hour'])
        price_day = float(request.form['price_per_day'])
        fuel = request.form['fuel_type']
        image_file = request.files.get('bike_image')
        
        image_url = '/static/images/bikes/bike3.jpg' # default
        if image_file and image_file.filename:
            filename = f"bike_{brand.replace(' ', '_').lower()}_{name.replace(' ', '_').lower()}.jpg"
            save_path = os.path.join(app.root_path, 'static', 'images', 'bikes', filename)
            image_file.save(save_path)
            image_url = f'/static/images/bikes/{filename}'
            
        conn.execute('''
            INSERT INTO bikes (brand, name, model, engine_cc, type, price_per_hour, price_per_day, fuel_type, image_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (brand, name, model, engine_cc, b_type, price_hr, price_day, fuel, image_url))
        conn.commit()
        flash('Bike added successfully!', 'success')
        
    bikes = conn.execute('SELECT * FROM bikes ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('admin_bikes.html', bikes=bikes)

@app.route('/rate/<int:bike_id>', methods=['GET', 'POST'])
def rate_bike(bike_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    bike = conn.execute('SELECT * FROM bikes WHERE id = ?', (bike_id,)).fetchone()
    
    if request.method == 'POST':
        rating = int(request.form['rating'])
        comment = request.form['comment']
        
        conn.execute('INSERT INTO reviews (user_id, bike_id, rating, comment) VALUES (?, ?, ?, ?)',
                     (session['user_id'], bike_id, rating, comment))
        conn.commit()
        conn.close()
        flash('Thank you for your feedback!', 'success')
        return redirect(url_for('dashboard'))
        
    conn.close()
    return render_template('rate_bike.html', bike=bike)

@app.route('/notifications')
def notifications():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    # Get last 20 notifications
    notifs = conn.execute('SELECT * FROM notifications WHERE user_id = ? ORDER BY timestamp DESC LIMIT 20', (session['user_id'],)).fetchall()
    # Mark all as read
    conn.execute('UPDATE notifications SET is_read = 1 WHERE user_id = ?', (session['user_id'],))
    conn.commit()
    conn.close()
    return render_template('notifications.html', notifications=notifs)

if __name__ == '__main__':
    app.run(debug=True)
