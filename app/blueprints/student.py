from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from app import get_db_connection
from app.blueprints.auth import login_required, role_required
import random
from datetime import datetime, timedelta

student = Blueprint('student', __name__)

def run_simple_matching(cursor, conn, item_id, report_type):
    if report_type == 'lost':
        opposite = 'found'
    else:
        opposite = 'lost'
    
    cursor.execute("""
        SELECT i2.item_id,
        (CASE WHEN i2.category_id = i1.category_id 
            THEN 40 ELSE 0 END +
         CASE WHEN i2.location_id = i1.location_id 
            THEN 20 ELSE 0 END +
         CASE WHEN i2.title LIKE 
            CONCAT('%%',i1.title,'%%') 
            OR i1.title LIKE 
            CONCAT('%%',i2.title,'%%')
            THEN 25 ELSE 0 END +
         CASE WHEN i2.description LIKE
            CONCAT('%%',
            SUBSTRING(i1.description,1,15),
            '%%') THEN 15 ELSE 0 END
        ) as score
        FROM items i1
        JOIN items i2 ON i2.report_type = %s
        AND i2.status = 'open'
        AND i2.item_id != %s
        WHERE i1.item_id = %s
        HAVING score >= 40
        ORDER BY score DESC
    """, (opposite, item_id, item_id))
    
    potential_matches = cursor.fetchall()
    for match in potential_matches:
        lost_id = item_id if report_type == 'lost' else match['item_id']
        found_id = match['item_id'] if report_type == 'lost' else item_id
        
        cursor.execute("""
            INSERT IGNORE INTO matches
            (lost_item_id, found_item_id,
             match_score, match_status)
            VALUES (%s, %s, %s, 'pending')
        """, (lost_id, found_id, match['score']))
    conn.commit()

@student.route('/dashboard', methods=['GET'])
@login_required
def dashboard():
    user_id = session['user_id']
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Count lost items
        cursor.execute("SELECT COUNT(*) as cnt FROM items WHERE reporter_id=%s AND report_type='lost'", (user_id,))
        lost_count = cursor.fetchone()['cnt']
        
        # Count found items
        cursor.execute("SELECT COUNT(*) as cnt FROM items WHERE reporter_id=%s AND report_type='found'", (user_id,))
        found_count = cursor.fetchone()['cnt']
        
        # Count matched items
        cursor.execute("""
            SELECT COUNT(*) as cnt FROM matches m
            JOIN items i ON m.lost_item_id=i.item_id
            WHERE i.reporter_id=%s AND m.match_status='pending'
        """, (user_id,))
        matched_count = cursor.fetchone()['cnt']
        
        # Count returned items
        cursor.execute("SELECT COUNT(*) as cnt FROM items WHERE reporter_id=%s AND status='returned'", (user_id,))
        returned_count = cursor.fetchone()['cnt']
        
        # Get notifications
        cursor.execute("SELECT * FROM notifications WHERE user_id=%s ORDER BY created_at DESC LIMIT 5", (user_id,))
        notifications = cursor.fetchall()
        
        return render_template('dashboard.html', 
                               lost_count=lost_count, 
                               found_count=found_count, 
                               matched_count=matched_count, 
                               returned_count=returned_count,
                               notifications=notifications)
    except Exception as e:
        flash(f"An error occurred: {str(e)}", "danger")
        return redirect(url_for('auth.login'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

@student.route('/report-lost', methods=['GET', 'POST'])
@login_required
def report_lost():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        if request.method == 'POST':
            category_id = request.form.get('category_id')
            location_id = request.form.get('location_id')
            title = request.form.get('title') or request.form.get('item_name')
            description = request.form.get('description')
            date_lost = request.form.get('date_lost')
            additional_detail = request.form.get('additional_detail', '')
            
            cursor.execute("""
                INSERT INTO items (reporter_id, category_id,
                location_id, title, description, report_type,
                date_lost_found, additional_detail)
                VALUES (%s,%s,%s,%s,%s,'lost',%s,%s)
            """, (session['user_id'], category_id, location_id, title, description, date_lost, additional_detail))
            item_id = cursor.lastrowid
            
            run_simple_matching(cursor, conn, item_id, 'lost')
            
            flash("Lost item reported successfully!", "success")
            return redirect(url_for('student.my_items'))
                
        # GET request
        cursor.execute("SELECT * FROM categories")
        categories = cursor.fetchall()
        
        cursor.execute("SELECT * FROM locations")
        locations = cursor.fetchall()
        
        return render_template('report_lost.html', categories=categories, locations=locations)
    except Exception as e:
        if conn and request.method == 'POST':
            conn.rollback()
        flash(f"An error occurred: {str(e)}", "danger")
        return redirect(url_for('student.dashboard'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

@student.route('/report-found', methods=['GET', 'POST'])
@login_required
def report_found():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        if request.method == 'POST':
            category_id = request.form.get('category_id')
            location_id = request.form.get('location_id')
            title = request.form.get('title') or request.form.get('item_name')
            description = request.form.get('description')
            date_found = request.form.get('date_found')
            additional_detail = request.form.get('additional_detail', '')
            
            cursor.execute("""
                INSERT INTO items (reporter_id, category_id,
                location_id, title, description, report_type,
                date_lost_found, additional_detail)
                VALUES (%s,%s,%s,%s,%s,'found',%s,%s)
            """, (session['user_id'], category_id, location_id, title, description, date_found, additional_detail))
            item_id = cursor.lastrowid
            
            run_simple_matching(cursor, conn, item_id, 'found')
            
            flash("Found item reported successfully!", "success")
            return redirect(url_for('student.my_items'))
                
        # GET request
        cursor.execute("SELECT * FROM categories")
        categories = cursor.fetchall()
        
        cursor.execute("SELECT * FROM locations")
        locations = cursor.fetchall()
        
        return render_template('report_found.html', categories=categories, locations=locations)
    except Exception as e:
        if conn and request.method == 'POST':
            conn.rollback()
        flash(f"An error occurred: {str(e)}", "danger")
        return redirect(url_for('student.dashboard'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

@student.route('/my-items', methods=['GET'])
@login_required
def my_items():
    user_id = session['user_id']
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT i.*, c.category_name, 
                   l.building_name, l.room_number
            FROM items i
            LEFT JOIN categories c 
                ON i.category_id = c.category_id
            LEFT JOIN locations l 
                ON i.location_id = l.location_id
            WHERE i.reporter_id = %s
            ORDER BY i.created_at DESC
        """, (user_id,))
        
        all_items = cursor.fetchall()
        lost_items = [item for item in all_items if item['report_type'] == 'lost']
        found_items = [item for item in all_items if item['report_type'] == 'found']
        
        return render_template('my_items.html', lost_items=lost_items, found_items=found_items)
    except Exception as e:
        flash(f"An error occurred: {str(e)}", "danger")
        return redirect(url_for('student.dashboard'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

@student.route('/matches/<int:item_id>')
@login_required
def view_matches(item_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get the original item
        cursor.execute("""
            SELECT i.*, c.category_name,
                   l.building_name
            FROM items i
            LEFT JOIN categories c 
                ON i.category_id = c.category_id
            LEFT JOIN locations l 
                ON i.location_id = l.location_id
            WHERE i.item_id = %s
        """, (item_id,))
        item = cursor.fetchone()
        
        # Get all matches for this item
        cursor.execute("""
            SELECT m.*,
                   i2.item_id as other_item_id,
                   i2.title as other_title,
                   i2.description as other_desc,
                   i2.report_type as other_type,
                   i2.date_lost_found,
                   c2.category_name,
                   l2.building_name,
                   u2.first_name, u2.last_name,
                   m.match_score
            FROM matches m
            JOIN items i2 ON (
                CASE WHEN m.lost_item_id = %s
                THEN m.found_item_id
                ELSE m.lost_item_id
                END = i2.item_id)
            LEFT JOIN categories c2
                ON i2.category_id = c2.category_id
            LEFT JOIN locations l2
                ON i2.location_id = l2.location_id
            LEFT JOIN users u2
                ON i2.reporter_id = u2.user_id
            WHERE m.lost_item_id = %s
               OR m.found_item_id = %s
        """, (item_id, item_id, item_id))
        matches = cursor.fetchall()
        
        return render_template('matches.html', item=item, matches=matches)
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('student.my_items'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

@student.route('/create-match', methods=['POST'])
@login_required  
def create_match():
    lost_item_id = request.form.get('lost_item_id')
    found_item_id = request.form.get('found_item_id')
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        # Check match doesn't exist
        cursor.execute("""
            SELECT * FROM matches 
            WHERE lost_item_id = %s 
            AND found_item_id = %s
        """, (lost_item_id, found_item_id))
        existing = cursor.fetchone()
        if existing:
            flash('Match already exists!', 'info')
        else:
            cursor.execute("""
                INSERT INTO matches 
                (lost_item_id, found_item_id,
                 match_score, match_status)
                VALUES (%s, %s, 75.00, 'pending')
            """, (lost_item_id, found_item_id))
            conn.commit()
            flash('Match created!', 'success')
        return redirect(url_for('student.view_matches', item_id=lost_item_id))
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('student.my_items'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

@student.route('/claim/<int:match_id>', methods=['POST'])
@login_required
def initiate_claim(match_id):
    claim_reason = request.form.get('claim_reason', '')
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get match details (lost item is what is being claimed back)
        cursor.execute("""
            SELECT m.lost_item_id, m.found_item_id,
                   i.title
            FROM matches m
            JOIN items i ON m.lost_item_id = i.item_id
            WHERE m.match_id = %s
        """, (match_id,))
        match = cursor.fetchone()
        
        if not match:
            flash('Match not found.', 'error')
            return redirect(url_for('student.my_items'))
        
        # Generate 6 digit OTP
        otp = str(random.randint(100000, 999999))
        expires = datetime.now() + timedelta(minutes=10)
        
        # Insert claim — uses item_id (lost item) per actual schema
        cursor.execute("""
            INSERT INTO claims 
            (item_id, claimer_id, claim_reason,
             claim_status, otp_code, otp_expires_at)
            VALUES (%s, %s, %s, 'initiated', %s, %s)
        """, (match['lost_item_id'], session['user_id'], claim_reason, otp, expires))
        claim_id = cursor.lastrowid
        
        # Notify all desk admins
        cursor.execute("SELECT user_id FROM users WHERE role='desk_admin'")
        admins = cursor.fetchall()
        for adm in admins:
            cursor.execute("""
                INSERT INTO notifications 
                (user_id, title, message, notif_type)
                VALUES (%s, 'New Claim', 'A student has initiated a claim for an item.', 'claim_update')
            """, (adm['user_id'],))
            
        conn.commit()
        
        item_title = match['title']
        return render_template('otp_show.html',
            otp=otp,
            claim_id=claim_id,
            item_title=item_title)
    except Exception as e:
        if conn: conn.rollback()
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('student.my_items'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

@student.route('/my-claims')
@login_required
def my_claims():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT c.claim_id,
                   c.otp_code,
                   c.claim_status,
                   c.otp_expires_at,
                   c.otp_attempts,
                   c.created_at,
                   i.title as item_title,
                   (3 - c.otp_attempts) as attempts_left
            FROM claims c
            JOIN items i ON i.item_id = c.item_id
            WHERE c.claimer_id = %s
            ORDER BY c.created_at DESC
        """, (session['user_id'],))
        claims = cursor.fetchall()
        return render_template('my_claims.html', claims=claims)
    except Exception as e:
        flash(str(e), 'error')
        return redirect(url_for('student.dashboard'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

@student.route('/notifications', methods=['GET'])
@login_required
def get_notifications():
    user_id = session['user_id']
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM notifications WHERE user_id = %s ORDER BY created_at DESC", (user_id,))
        notifications = cursor.fetchall()
        
        cursor.execute("UPDATE notifications SET is_read = 1 WHERE user_id = %s", (user_id,))
        conn.commit()
        
        return jsonify({"notifications": notifications}), 200
    except Exception as e:
        if conn: conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        if cursor: cursor.close()
        if conn: conn.close()
