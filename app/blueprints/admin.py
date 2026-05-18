from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app import get_db_connection
from app.blueprints.auth import role_required
from datetime import datetime

admin = Blueprint('admin', __name__)

@admin.route('/admin/claims', methods=['GET'])
def admin_claims():
    if session.get('user_role') not in ['desk_admin', 'super_admin']:
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    if not conn:
        flash("Database connection error.", "danger")
        return redirect(url_for('auth.login'))

    cursor = conn.cursor(dictionary=True)
    try:
        # claims.item_id links directly to items — no match_id column in claims
        cursor.execute("""
            SELECT c.claim_id,
                   c.otp_code,
                   c.otp_attempts,
                   c.claim_reason,
                   c.claim_status,
                   c.created_at,
                   c.otp_expires_at,
                   c.item_id,
                   u.first_name,
                   u.last_name,
                   u.roll_number,
                   u.phone_number,
                   i.title as item_title,
                   (3 - c.otp_attempts) as attempts_left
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
        cursor.close()
        conn.close()

@admin.route('/admin/verify-otp', methods=['POST'])
@role_required('desk_admin', 'super_admin')
def verify_otp():
    claim_id    = request.form.get('claim_id')
    entered_otp = request.form.get('entered_otp')

    conn = get_db_connection()
    if not conn:
        flash("Database connection error.", "danger")
        return redirect(url_for('admin.admin_claims'))

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM claims WHERE claim_id = %s", (claim_id,))
        claim = cursor.fetchone()

        if not claim:
            flash("Claim not found.", "error")
            return redirect(url_for('admin.admin_claims'))

        now = datetime.now()

        if claim['otp_attempts'] >= 3:
            flash('Max attempts reached. Claim is locked.', 'error')

        elif claim['otp_expires_at'] < now:
            flash('OTP has expired.', 'error')

        elif str(claim['otp_code']) != str(entered_otp):
            cursor.execute("""
                UPDATE claims SET otp_attempts = otp_attempts + 1
                WHERE claim_id = %s
            """, (claim_id,))
            conn.commit()
            attempts_left = 3 - (claim['otp_attempts'] + 1)
            flash(f'Wrong OTP! {attempts_left} attempt(s) left.', 'error')

        else:
            # ✅ Valid OTP — mark claim verified, item returned
            cursor.execute("""
                UPDATE claims
                SET claim_status = 'verified',
                    handled_by   = %s,
                    completed_at = NOW()
                WHERE claim_id = %s
            """, (session['user_id'], claim_id))

            # Mark the claimed item as returned
            cursor.execute("""
                UPDATE items SET status = 'returned'
                WHERE item_id = %s
            """, (claim['item_id'],))

            # Also confirm any pending match that references this item
            cursor.execute("""
                UPDATE matches SET match_status = 'approved'
                WHERE lost_item_id = %s OR found_item_id = %s
            """, (claim['item_id'], claim['item_id']))

            # Notify the claimer
            cursor.execute("""
                INSERT INTO notifications
                (user_id, title, message, notif_type)
                VALUES (%s, 'Item Verified!',
                    'Your claim has been verified. Please collect your item from the desk.',
                    'claim_update')
            """, (claim['claimer_id'],))

            conn.commit()
            flash('OTP Verified! Item has been marked as returned.', 'success')

        return redirect(url_for('admin.admin_claims'))

    except Exception as e:
        if conn: conn.rollback()
        flash(f"Error: {str(e)}", "error")
        return redirect(url_for('admin.admin_claims'))
    finally:
        cursor.close()
        conn.close()
