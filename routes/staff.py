from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, User, Trek, Booking
from functools import wraps

staff_bp = Blueprint('staff_bp', __name__)


def staff_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'staff':
            flash('Access denied. Staff only.', 'danger')
            return redirect(url_for('auth.login'))
        if current_user.status != 'approved':
            flash('Your account is not yet approved by admin.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function



@staff_bp.route('/dashboard')
@login_required
@staff_required
def dashboard():
    #get all treks assigned to this staff member
    my_treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()

    #for each trek count how many users booked it
    trek_data = []
    for trek in my_treks:
        booking_count = Booking.query.filter_by(
            trek_id=trek.id, status='Booked'
        ).count()
        trek_data.append({
            'trek': trek,
            'booking_count': booking_count
        })

    return render_template('staff/dashboard.html', trek_data=trek_data)



# view trek details + participants
@staff_bp.route('/trek/<int:trek_id>')
@login_required
@staff_required
def trek_detail(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    #only the assigned staff can view this trek
    if trek.assigned_staff_id != current_user.id:
        flash('You are not assigned to this trek.', 'danger')
        return redirect(url_for('staff_bp.dashboard'))

    #get all bookings for this trek
    bookings = Booking.query.filter_by(trek_id=trek.id).all()

    return render_template('staff/trek_detail.html',
                           trek=trek, bookings=bookings)


#update trek slots
@staff_bp.route('/trek/<int:trek_id>/update-slots', methods=['POST'])
@login_required
@staff_required
def update_slots(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    # Only assigned staff can update
    if trek.assigned_staff_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('staff_bp.dashboard'))

    new_slots = request.form.get('available_slots')

    #slots cannot be negative
    if int(new_slots) < 0:
        flash('Available slots cannot be negative.', 'danger')
        return redirect(url_for('staff_bp.trek_detail', trek_id=trek_id))

    #slots cannot exceed total slots
    if int(new_slots) > trek.total_slots:
        flash(f'Available slots cannot exceed total slots ({trek.total_slots}).', 'danger')
        return redirect(url_for('staff_bp.trek_detail', trek_id=trek_id))

    trek.available_slots = int(new_slots)
    db.session.commit()
    flash('Available slots updated successfully!', 'success')
    return redirect(url_for('staff_bp.trek_detail', trek_id=trek_id))


#update trek slots
@staff_bp.route('/trek/<int:trek_id>/update-status', methods=['POST'])
@login_required
@staff_required
def update_status(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    if trek.assigned_staff_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('staff_bp.dashboard'))

    new_status = request.form.get('status')

    #only allow valid status values
    allowed = ['Open', 'Closed', 'Completed']
    if new_status not in allowed:
        flash('Invalid status.', 'danger')
        return redirect(url_for('staff_bp.trek_detail', trek_id=trek_id))

    trek.status = new_status

    # If trek is completed -- mark all active bookings as Completed
    if new_status == 'Completed':
        active_bookings = Booking.query.filter_by(
            trek_id=trek.id, status='Booked'
        ).all()
        for booking in active_bookings:
            booking.status = 'Completed'

    db.session.commit()
    flash(f'Trek status updated to "{new_status}"!', 'success')
    return redirect(url_for('staff_bp.trek_detail', trek_id=trek_id))
