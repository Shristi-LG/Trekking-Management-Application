from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from datetime import datetime
from werkzeug.utils import secure_filename
from flask_login import login_required, current_user
from models import db, User, Trek, Booking, Notification
from werkzeug.security import generate_password_hash
from functools import wraps
import os, time

admin_bp = Blueprint('admin_bp', __name__)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


#Save uploaded image and return its URL path
def save_image(file):
    if file and file.filename and allowed_file(file.filename):
        # secure_filename removes dangerous characters from filename
        filename = secure_filename(file.filename)
        # Add timestamp so two files with same name don't overwrite each other
        filename = f"{int(time.time())}_{filename}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(save_path)
        return f"/static/uploads/{filename}"
    return None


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
        price       = int(request.form.get('price') or 0)
        start_date  = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
        end_date    = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
        description = request.form.get('description')
        staff_id    = request.form.get('assigned_staff_id') or None

        image_file = request.files.get('image')
        image_url  = save_image(image_file)

        new_trek = Trek(
            name              = name,
            location          = location,
            difficulty        = difficulty,
            duration          = int(duration),
            total_slots       = total_slots,
            available_slots   = total_slots,
            price             = price,
            start_date        = start_date,
            end_date          = end_date,
            description       = description,
            image_url         = image_url,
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
        old_status = trek.status

        trek.name        = request.form.get('name')
        trek.location    = request.form.get('location')
        trek.difficulty  = request.form.get('difficulty')
        trek.duration    = int(request.form.get('duration'))
        trek.total_slots = int(request.form.get('total_slots'))

        # recalculate available slots based on active bookings
        active_bookings_count = Booking.query.filter_by(trek_id=trek.id, status='Booked').count()
        
        # Guard: can't set total_slots below number of existing bookings
        if trek.total_slots < active_bookings_count:
            flash(f'Cannot set total slots to {trek.total_slots}. There are already {active_bookings_count} active bookings.', 'danger')
            return redirect(url_for('admin_bp.edit_trek', trek_id=trek_id))
        
        trek.available_slots = trek.total_slots - active_bookings_count
        
        trek.price       = int(request.form.get('price') or 0)
        trek.start_date  = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
        trek.end_date    = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
        trek.description = request.form.get('description')
        
        new_status       = request.form.get('status')
        trek.status      = new_status
        
        staff_id         = request.form.get('assigned_staff_id') or None
        trek.assigned_staff_id = int(staff_id) if staff_id else None

        # Logic for Notifications and Cancellations
        if new_status == 'Cancelled' and old_status != 'Cancelled':
            active_bookings = Booking.query.filter_by(trek_id=trek.id, status='Booked').all()
            for b in active_bookings:
                b.status = 'Cancelled'
                notif = Notification(
                    user_id=b.user_id,
                    message=f"We apologize, but your trek '{trek.name}' has been cancelled due to unforeseen circumstances. A full refund of ₹{trek.price} will be processed shortly."
                )
                db.session.add(notif)
            trek.available_slots = trek.total_slots
        elif new_status == 'Open' and old_status == 'Open':
            # Notify booked users of the edit
            active_bookings = Booking.query.filter_by(trek_id=trek.id, status='Booked').all()
            for b in active_bookings:
                notif = Notification(
                    user_id=b.user_id,
                    message=f"Admin has updated the details for your upcoming trek: '{trek.name}'."
                )
                db.session.add(notif)
            # Notify assigned staff
            if trek.assigned_staff_id:
                notif = Notification(
                    user_id=trek.assigned_staff_id,
                    message=f"Admin has updated the details for your assigned trek: '{trek.name}'."
                )
                db.session.add(notif)

        # Only update image if a new one was uploaded
        image_file = request.files.get('image')
        new_image  = save_image(image_file)
        if new_image:
            trek.image_url = new_image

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


# re-activate user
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
    search = request.args.get('search', '').strip()
    query = Booking.query.join(User, Booking.user_id == User.id)\
                         .join(Trek, Booking.trek_id == Trek.id)
    if search:
        query = query.filter(
            User.name.ilike(f'%{search}%') |
            Trek.name.ilike(f'%{search}%')
        )
    all_bookings = query.order_by(Booking.booking_date.desc()).all()
    return render_template('admin/bookings.html', bookings=all_bookings, search=search)


# guide profile view for admin
@admin_bp.route('/guide/<int:staff_id>')
@login_required
@admin_required
def guide_profile(staff_id):
    staff = User.query.get_or_404(staff_id)
    if staff.role != 'staff':
        flash('Not a valid staff member.', 'danger')
        return redirect(url_for('admin_bp.staff'))

    # Calculate successful treks
    successful_treks = Trek.query.filter_by(
        assigned_staff_id=staff.id, status='Completed'
    ).count()

    # Reuse the same template but user will be admin
    return render_template('user/guide_profile.html', staff=staff, successful_treks=successful_treks)