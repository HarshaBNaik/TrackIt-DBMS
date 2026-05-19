from flask import Blueprint, render_template, redirect, url_for, flash, session
from app import get_db_connection
from app.blueprints.auth import role_required

superadmin = Blueprint('superadmin', __name__)

@superadmin.route('/superadmin/dashboard', methods=['GET'])
@role_required('super_admin')
def super_dashboard():
    if session.get('user_role') != 'super_admin':
        return redirect(url_for('auth.login'))
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Monthly summary
        try:
            cursor.execute("SELECT * FROM vw_monthly_summary")
            monthly_summary = cursor.fetchall()
        except:
            monthly_summary = []

        # Hotspot locations
        try:
            cursor.execute("SELECT * FROM vw_hotspot_locations")
            hotspot_locations = cursor.fetchall()
        except:
            hotspot_locations = []

        # Category stats
        try:
            cursor.execute("SELECT * FROM vw_category_stats")
            category_stats = cursor.fetchall()
        except:
            category_stats = []

        # Total users
        cursor.execute("SELECT COUNT(*) as cnt FROM users")
        total_users = cursor.fetchone()['cnt']

        # Total items
        cursor.execute("SELECT COUNT(*) as cnt FROM items")
        total_items = cursor.fetchone()['cnt']

        # Total returned
        cursor.execute("""
            SELECT COUNT(*) as cnt FROM items
            WHERE status = 'returned'
        """)
        total_returned = cursor.fetchone()['cnt']

        # Total active (open + matched)
        cursor.execute("""
            SELECT COUNT(*) as cnt FROM items
            WHERE status IN ('open','matched')
        """)
        total_active = cursor.fetchone()['cnt']

        # Total claims
        cursor.execute("SELECT COUNT(*) as cnt FROM claims")
        total_claims = cursor.fetchone()['cnt']

        return render_template(
            'superadmin_dashboard.html',
            monthly_summary=monthly_summary,
            hotspot_locations=hotspot_locations,
            category_stats=category_stats,
            total_users=total_users,
            total_items=total_items,
            total_returned=total_returned,
            total_active=total_active,
            total_claims=total_claims)

    except Exception as e:
        flash(f'An error occurred: {str(e)}', 'error')
        return redirect(url_for('auth.login'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


@superadmin.route('/superadmin/users', methods=['GET'])
@role_required('super_admin')
def super_users():
    conn = get_db_connection()
    if not conn:
        flash("Database connection error.", "danger")
        return redirect(url_for('auth.login'))

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT user_id, first_name, last_name,
                   email, roll_number, role,
                   phone_number, created_at,
                   is_active
            FROM users
            ORDER BY created_at DESC
        """)
        users = cursor.fetchall()
        return render_template('superadmin_users.html', users=users)
    except Exception as e:
        flash(f"An error occurred: {str(e)}", "danger")
        return redirect(url_for('superadmin.super_dashboard'))
    finally:
        cursor.close()
        conn.close()
