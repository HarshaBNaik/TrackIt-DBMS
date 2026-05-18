from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app import get_db_connection
from app.blueprints.auth import role_required

admin = Blueprint('admin', __name__)

@admin.route('/admin/claims', methods=['GET'])
def admin_claims():
    if session.get('user_role') not in ['desk_admin', 'super_admin']:
        return redirect(url_for('auth.login'))

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            flash("Database connection error.", "danger")
            return redirect(url_for('auth.login'))

        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT c.claim_id,
                   c.otp_code,
                   c.otp_expires_at,
                   c.claim_status,
                   c.created_at,
                   c.item_id,
                   u.first_name,
                   u.last_name,
                   u.roll_number,
                   u.phone_number,
                   i.title as item_title
            FROM claims c
            JOIN items i ON i.item_id = c.item_id
            JOIN users u ON u.user_id = c.claimer_id
            WHERE c.claim_status = 'initiated'
            ORDER BY c.created_at DESC
        """)
        claims = cursor.fetchall()
        return render_template('admin_dashboard.html', claims=claims)
    except Exception as e:
        flash(f"An error occurred: {str(e)}", "danger")
        return redirect(url_for('auth.login'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()


@admin.route('/admin/verify-otp', methods=['POST'])
@role_required('desk_admin', 'super_admin')
def verify_otp():
    claim_id    = request.form.get('claim_id')
    entered_otp = request.form.get('entered_otp')

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            flash("Database connection error.", "danger")
            return redirect(url_for('admin.admin_claims'))

        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM claims WHERE claim_id = %s", (claim_id,))
        claim = cursor.fetchone()

        if not claim:
            flash("Claim not found.", "error")
            return redirect(url_for('admin.admin_claims'))

        if str(claim['otp_code']) != str(entered_otp):
            flash('Wrong OTP! Please try again.', 'error')
            return redirect(url_for('admin.admin_claims'))

        # Step 1 — Mark claim as verified
        cursor.execute("""
            UPDATE claims SET claim_status='verified',
            updated_at=NOW() WHERE claim_id=%s
        """, (claim_id,))

        # Step 2 — Get item_id from claim
        cursor.execute("""
            SELECT item_id FROM claims WHERE claim_id=%s
        """, (claim_id,))
        claim_data = cursor.fetchone()
        item_id = claim_data['item_id']

        # Step 3 — Mark the lost item as returned
        cursor.execute("""
            UPDATE items SET status='returned'
            WHERE item_id=%s
        """, (item_id,))

        # Step 4 — Mark the matched found item as returned
        cursor.execute("""
            UPDATE items SET status='returned'
            WHERE item_id = (
                SELECT found_item_id FROM matches
                WHERE lost_item_id = %s
                AND match_status = 'pending'
                LIMIT 1
            )
        """, (item_id,))

        # Step 5 — Mark match as approved
        cursor.execute("""
            UPDATE matches SET match_status='approved'
            WHERE lost_item_id = %s
            AND match_status = 'pending'
        """, (item_id,))

        conn.commit()
        flash('OTP Verified! Item returned successfully.', 'success')
        return redirect(url_for('admin.admin_claims'))

    except Exception as e:
        if conn: conn.rollback()
        flash(f"Error: {str(e)}", "error")
        return redirect(url_for('admin.admin_claims'))
    finally:
        if cursor: cursor.close()
        if conn: conn.close()
