from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Notification

auth_bp = Blueprint('auth',__name__)


@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard_redirect'))
    return redirect(url_for('auth.login'))

@auth_bp.route('/notifications/read-all', methods=['POST'])
@login_required
def read_all_notifications():
    for n in current_user.notifications:
        if not n.is_read:
            n.is_read = True
    db.session.commit()
    return redirect(request.referrer or url_for('auth.dashboard_redirect'))

#loginpage
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard_redirect'))
    
    if request.method == 'POST':
        email    = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()

        
        if not user or not check_password_hash(user.password_hash, password):
            flash('Invalid email or password. Try again.', 'danger')
            return redirect(url_for('auth.login'))
    
        if user.status == 'blacklisted':
            flash('Your account has been blacklisted. Contact admin.', 'danger')
            return redirect(url_for('auth.login'))
    
        if user.role == 'staff' and user.status == 'pending':
            flash('Your account is pending admin approval. Please wait.', 'warning')
            return redirect(url_for('auth.login'))
    
        login_user(user)
        flash(f'Welcome back, {user.name}!', 'success')

        if user.role == 'admin':
            return redirect(url_for('admin_bp.dashboard'))
        elif user.role == 'staff':
            return redirect(url_for('staff_bp.dashboard'))
        else:
            return redirect(url_for('user_bp.dashboard'))
    
    return render_template('auth/login.html')

#registerpage
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard_redirect'))
    if request.method == 'POST':
        name     = request.form.get('name')
        email    = request.form.get('email')
        password = request.form.get('password')
        role     = request.form.get('role')   # 'user' or 'staff'
        phone    = request.form.get('phone') 

        existing = User.query.filter_by(email=email).first()
        if existing:
            flash('This email is already registered. Please login.', 'danger')
            return redirect(url_for('auth.register'))

        status = 'pending' if role == 'staff' else 'active'

        new_user = User(
            name          = name,
            email         = email,
            password_hash = generate_password_hash(password),
            role          = role,
            phone         = phone,
            status        = status
        )
        db.session.add(new_user)
        db.session.commit()

        if role == 'staff':
            flash('Registered successfully! Wait for admin approval before logging in.', 'info')
        else:
            flash('Registered successfully! Please login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')

#logout
@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))

#dashboard
@auth_bp.route('/dashboard')
@login_required 
def dashboard_redirect():
    if current_user.role == 'admin':
        return redirect(url_for('admin_bp.dashboard'))
    elif current_user.role == 'staff':
        return redirect(url_for('staff_bp.dashboard'))
    else:
        return redirect(url_for('user_bp.dashboard'))
    
