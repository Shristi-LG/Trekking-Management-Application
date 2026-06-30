from flask import Blueprint, render_template, redirect, url_for, flash, request

from flask_login import login_required, current_user
from models import db, User, Trek, Booking
from werkzeug.security import generate_password_hash
from functools import wraps

admin_bp = Blueprint('admin_bp', __name__)


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Access denied. Admins only.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


#dashboard
@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_treks    = Trek.query.count()
    total_users    = User.query.filter_by(role='user').count()
    total_staff    = User.query.filter_by(role='staff').count()
    total_bookings = Booking.query.count()
    pending_staff  = User.query.filter_by(role='staff', status='pending').count()
    recent_bookings = Booking.query.order_by(Booking.booking_date.desc()).limit(5).all()
    recent_treks    = Trek.query.order_by(Trek.created_at.desc()).limit(5).all()

    return render_template('admin/dashboard.html',
        total_treks    = total_treks,
        total_users    = total_users,
        total_staff    = total_staff,
        total_bookings = total_bookings,
        pending_staff  = pending_staff,
        recent_bookings = recent_bookings,
        recent_treks    = recent_treks
    )



# search or view all treks
@admin_bp.route('/treks')
@login_required
@admin_required
def treks():
    search = request.args.get('search', '')
    if search:
        all_treks = Trek.query.filter(
            Trek.name.ilike(f'%{search}%') |
            Trek.location.ilike(f'%{search}%')
        ).all()
    else:
        all_treks = Trek.query.all()
    all_staff = User.query.filter_by(role='staff', status='approved').all()
    return render_template('admin/treks.html', treks=all_treks,
                           staff=all_staff, search=search)



# add new trek
@admin_bp.route('/treks/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_trek():
    all_staff = User.query.filter_by(role='staff', status='approved').all()

    if request.method == 'POST':
        name        = request.form.get('name')
        location    = request.form.get('location')
        difficulty  = request.form.get('difficulty')
        duration    = request.form.get('duration')
        total_slots = int(request.form.get('total_slots'))
        start_date  = request.form.get('start_date')
        end_date    = request.form.get('end_date')
        description = request.form.get('description')
        staff_id    = request.form.get('assigned_staff_id') or None

        new_trek = Trek(
            name              = name,
            location          = location,
            difficulty        = difficulty,
            duration          = int(duration),
            total_slots       = total_slots,
            available_slots   = total_slots,
            start_date        = start_date,
            end_date          = end_date,
            description       = description,
            assigned_staff_id = int(staff_id) if staff_id else None,
            status            = 'Open' if staff_id else 'Pending'
        )
        db.session.add(new_trek)
        db.session.commit()
        flash(f'Trek "{name}" created successfully!', 'success')
        return redirect(url_for('admin_bp.treks'))

    return render_template('admin/add_trek.html', staff=all_staff)


# edit trek
@admin_bp.route('/treks/<int:trek_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_trek(trek_id):
    trek      = Trek.query.get_or_404(trek_id)
    all_staff = User.query.filter_by(role='staff', status='approved').all()

    if request.method == 'POST':
        trek.name        = request.form.get('name')
        trek.location    = request.form.get('location')
        trek.difficulty  = request.form.get('difficulty')
        trek.duration    = int(request.form.get('duration'))
        trek.total_slots = int(request.form.get('total_slots'))
        trek.start_date  = request.form.get('start_date')
        trek.end_date    = request.form.get('end_date')
        trek.description = request.form.get('description')
        trek.status      = request.form.get('status')
        staff_id         = request.form.get('assigned_staff_id') or None
        trek.assigned_staff_id = int(staff_id) if staff_id else None

        db.session.commit()
        flash(f'Trek "{trek.name}" updated successfully!', 'success')
        return redirect(url_for('admin_bp.treks'))

    return render_template('admin/edit_trek.html', trek=trek, staff=all_staff)


# delete trek
@admin_bp.route('/treks/<int:trek_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    db.session.delete(trek)
    db.session.commit()
    flash(f'Trek "{trek.name}" deleted.', 'warning')
    return redirect(url_for('admin_bp.treks'))


# assign staff to a trek
@admin_bp.route('/treks/<int:trek_id>/assign', methods=['POST'])
@login_required
@admin_required
def assign_staff(trek_id):
    trek     = Trek.query.get_or_404(trek_id)
    staff_id = request.form.get('staff_id')
    trek.assigned_staff_id = int(staff_id) if staff_id else None
    trek.status = 'Open' if staff_id else 'Pending'
    db.session.commit()
    flash('Staff assigned to trek successfully!', 'success')
    return redirect(url_for('admin_bp.treks'))



# search or view all staff
@admin_bp.route('/staff')
@login_required
@admin_required
def staff():
    search = request.args.get('search', '')
    if search:
        all_staff = User.query.filter(
            User.role == 'staff',
            User.name.ilike(f'%{search}%') | User.email.ilike(f'%{search}%')
        ).all()
    else:
        all_staff = User.query.filter_by(role='staff').all()
    return render_template('admin/staff.html', staff=all_staff, search=search)


# approve staff
@admin_bp.route('/staff/<int:user_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_staff(user_id):
    user = User.query.get_or_404(user_id)
    user.status = 'approved'
    db.session.commit()
    flash(f'{user.name} has been approved!', 'success')
    return redirect(url_for('admin_bp.staff'))


# blacklist staff
@admin_bp.route('/staff/<int:user_id>/blacklist', methods=['POST'])
@login_required
@admin_required
def blacklist_staff(user_id):
    user = User.query.get_or_404(user_id)
    user.status = 'blacklisted'
    db.session.commit()
    flash(f'{user.name} has been blacklisted.', 'warning')
    return redirect(url_for('admin_bp.staff'))


# View all users
@admin_bp.route('/users')
@login_required
@admin_required
def users():
    search = request.args.get('search', '')
    if search:
        all_users = User.query.filter(
            User.role == 'user',
            User.name.ilike(f'%{search}%') | User.email.ilike(f'%{search}%')
        ).all()
    else:
        all_users = User.query.filter_by(role='user').all()
    return render_template('admin/users.html', users=all_users, search=search)


# blacklist user
@admin_bp.route('/users/<int:user_id>/blacklist', methods=['POST'])
@login_required
@admin_required
def blacklist_user(user_id):
    user = User.query.get_or_404(user_id)
    user.status = 'blacklisted'
    db.session.commit()
    flash(f'{user.name} has been blacklisted.', 'warning')
    return redirect(url_for('admin_bp.users'))


# Re-activate user
@admin_bp.route('/users/<int:user_id>/activate', methods=['POST'])
@login_required
@admin_required
def activate_user(user_id):
    user = User.query.get_or_404(user_id)
    user.status = 'active'
    db.session.commit()
    flash(f'{user.name} has been re-activated!', 'success')
    return redirect(url_for('admin_bp.users'))


# bookings 
@admin_bp.route('/bookings')
@login_required
@admin_required
def bookings():
    all_bookings = Booking.query.order_by(Booking.booking_date.desc()).all()
    return render_template('admin/bookings.html', bookings=all_bookings)