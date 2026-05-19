from flask import Blueprint, render_template, request, redirect, session, flash, url_for
from app import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

auth = Blueprint('auth', __name__)

# Reusable authentication decorator
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

# Reusable role-based authorization decorator
def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get('user_role') not in roles:
                flash('Access denied','error')
                return redirect(url_for('auth.login'))
            return f(*args, **kwargs)
        return decorated
    return decorator

@auth.route('/')
def index():
    return redirect(url_for('auth.login'))

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        conn = get_db_connection()
        if not conn:
            flash("Database connection error.", "danger")
            return render_template('login.html')
            
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
            user = cursor.fetchone()
            
            # Compare password directly (plain text for now)
            if user and user['password_hash'] == password:
                # Clear any previous session first to prevent mixing
                session.clear()
                session['user_id']    = user['user_id']
                session['user_name']  = user['first_name'] + ' ' + user['last_name']
                session['user_role']  = user['role']
                session['user_email'] = user['email']
                
                role = user['role']
                if role == 'desk_admin':
                    return redirect(url_for('admin.admin_claims'))
                elif role == 'super_admin':
                    return redirect(url_for('superadmin.super_dashboard'))
                else:
                    return redirect(url_for('student.dashboard'))
            else:
                flash("Invalid email or password.", "danger")
        except Exception as e:
            flash(f"An error occurred: {str(e)}", "danger")
        finally:
            cursor.close()
            conn.close()
            
    return render_template('login.html')

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '')
        parts = full_name.split(' ', 1)
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else "User"
        
        email = request.form.get('email')
        roll_number = request.form.get('roll_number')
        password = request.form.get('password')
        phone_number = request.form.get('phone_number')
        
        hashed_pw = generate_password_hash(password)
        
        conn = get_db_connection()
        if not conn:
            flash("Database connection error.", "danger")
            return render_template('register.html')
            
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.callproc('sp_register_user', (
                first_name, 
                last_name, 
                email, 
                roll_number, 
                hashed_pw, 
                phone_number
            ))
            
            # Fetch the result message
            msg = ""
            for result in cursor.stored_results():
                res = result.fetchone()
                if res and 'result' in res:
                    msg = res['result']
            
            if msg.startswith('Error'):
                flash(msg, "danger")
            else:
                conn.commit()
                flash("Registration successful! Please log in.", "success")
                return redirect(url_for('auth.login'))
                
        except Exception as e:
            conn.rollback()
            flash(f"An error occurred: {str(e)}", "danger")
        finally:
            cursor.close()
            conn.close()
            
    return render_template('register.html')

@auth.route('/logout', methods=['GET'])
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
