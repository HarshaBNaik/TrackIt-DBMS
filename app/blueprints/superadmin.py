from flask import Blueprint, render_template, redirect, url_for, flash
from app import get_db_connection
from app.blueprints.auth import role_required

superadmin = Blueprint('superadmin', __name__)

@superadmin.route('/dashboard', methods=['GET'])
@role_required('super_admin')
def dashboard():
    conn = get_db_connection()
    if not conn:
        flash("Database connection error.", "danger")
        return redirect(url_for('auth.login'))
        
    cursor = conn.cursor(dictionary=True)
    try:
        # Fetch monthly summary
        cursor.execute("SELECT * FROM vw_monthly_summary")
        monthly_summary = cursor.fetchall()
        
        # Fetch hotspot locations
        cursor.execute("SELECT * FROM vw_hotspot_locations")
        hotspot_locations = cursor.fetchall()
        
        # Fetch category stats
        cursor.execute("SELECT * FROM vw_category_stats")
        category_stats = cursor.fetchall()
        
        # Fetch total user count
        cursor.execute("SELECT COUNT(*) as cnt FROM users")
        total_users = cursor.fetchone()['cnt']
        
        # Fetch total items count
        cursor.execute("SELECT COUNT(*) as cnt FROM items")
        total_items = cursor.fetchone()['cnt']
        
        return render_template('superadmin_dashboard.html', 
                               monthly_summary=monthly_summary,
                               hotspot_locations=hotspot_locations,
                               category_stats=category_stats,
                               total_users=total_users,
                               total_items=total_items)
    except Exception as e:
        flash(f"An error occurred: {str(e)}", "danger")
        return redirect(url_for('auth.login'))
    finally:
        cursor.close()
        conn.close()
