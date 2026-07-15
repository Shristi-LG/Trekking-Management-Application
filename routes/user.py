from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, User, Trek, Booking, Notification
from functools import wraps

user_bp = Blueprint('user_bp', __name__)

def user_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'user':
            flash('Access denied. Trekkers only.', 'danger')
            return redirect(url_for('auth.login'))
        if current_user.status == 'blacklisted':
            flash('Your account has been blacklisted. Contact admin.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@user_bp.route('/dashboard')
@login_required
@user_required
def dashboard():
    open_treks = Trek.query.filter_by(status='Open').limit(4).all()

    my_bookings = Booking.query.filter_by(
        user_id=current_user.id
    ).order_by(Booking.booking_date.desc()).limit(5).all()

    return render_template('user/dashboard.html',
                           open_treks=open_treks,
                           my_bookings=my_bookings)



@user_bp.route('/treks')
@login_required
@user_required
def browse_treks():
    search     = request.args.get('search', '')
    difficulty = request.args.get('difficulty', '')
    location   = request.args.get('location', '')

    #start with only Open treks
    query = Trek.query.filter_by(status='Open')

    #apply search filters
    if search:
        query = query.filter(
            Trek.name.ilike(f'%{search}%') |
            Trek.location.ilike(f'%{search}%')
        )

    if difficulty:
        query = query.filter_by(difficulty=difficulty)

    if location:
        query = query.filter(Trek.location.ilike(f'%{location}%'))

    treks = query.all()

    #get user's already booked trek IDs(so we can show "Already Booked" on those treks)
    booked_trek_ids = [
        b.trek_id for b in Booking.query.filter_by(
            user_id=current_user.id, status='Booked'
        ).all()
    ]

    return render_template('user/browse_treks.html',
                           treks=treks,
                           booked_trek_ids=booked_trek_ids,
                           search=search,
                           difficulty=difficulty,
                           location=location)


# payment checkout page
@user_bp.route('/treks/<int:trek_id>/payment')
@login_required
@user_required
def payment_page(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    
    if trek.status not in ['Open']:
        flash('This trek is not available for booking.', 'danger')
        return redirect(url_for('user_bp.browse_treks'))

    if trek.available_slots <= 0:
        flash('Sorry! No slots available for this trek.', 'danger')
        return redirect(url_for('user_bp.browse_treks'))

    existing = Booking.query.filter_by(
        user_id=current_user.id,
        trek_id=trek_id,
        status='Booked'
    ).first()
    if existing:
        flash('You have already booked this trek!', 'warning')
        return redirect(url_for('user_bp.browse_treks'))
        
    return render_template('user/payment.html', trek=trek)


# book a trek (handles the actual payment submission)
@user_bp.route('/treks/<int:trek_id>/book', methods=['POST'])
@login_required
@user_required
def book_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    # rule 1: trek must be Open
    if trek.status != 'Open':
        flash('This trek is not open for booking.', 'danger')
        return redirect(url_for('user_bp.browse_treks'))

    # rule 2: no overbooking 
    if trek.available_slots <= 0:
        flash('Sorry! No slots available for this trek.', 'danger')
        return redirect(url_for('user_bp.browse_treks'))

    # rule 3: user cannot book the same trek twice
    existing = Booking.query.filter_by(
        user_id=current_user.id,
        trek_id=trek_id,
        status='Booked'
    ).first()
    if existing:
        flash('You have already booked this trek!', 'warning')
        return redirect(url_for('user_bp.browse_treks'))

    # all checks passed -> create the booking
    new_booking = Booking(
        user_id=current_user.id,
        trek_id=trek_id,
        status='Booked'
    )
    db.session.add(new_booking)

    trek.available_slots -= 1

    # If no slots left, automatically close the trek
    if trek.available_slots == 0:
        trek.status = 'Closed'
        admins = User.query.filter_by(role='admin').all()
        for admin in admins:
            notif = Notification(
                user_id=admin.id,
                message=f"Trek Alert: '{trek.name}' is now fully booked (0 slots remaining)."
            )
            db.session.add(notif)

    db.session.commit()
    flash(f'Successfully booked "{trek.name}"! Happy Trekking! 🏔️', 'success')
    return redirect(url_for('user_bp.my_bookings'))


# booking history
@user_bp.route('/bookings')
@login_required
@user_required
def my_bookings():
    bookings = Booking.query.filter_by(
        user_id=current_user.id
    ).order_by(Booking.booking_date.desc()).all()

    return render_template('user/my_bookings.html', bookings=bookings)


# cancelling a booking 
@user_bp.route('/bookings/<int:booking_id>/cancel', methods=['POST'])
@login_required
@user_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)

    # Security: user can only cancel their own bookings
    if booking.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('user_bp.my_bookings'))

    # Can only cancel if still Booked 
    if booking.status != 'Booked':
        flash('This booking cannot be cancelled.', 'warning')
        return redirect(url_for('user_bp.my_bookings'))

    # Cancel booking and return the slot
    booking.status = 'Cancelled'
    booking.trek.available_slots += 1

    # Only re-open the trek if it was closed specifically because it was full
    # (i.e. before returning this slot it had 0 available). 
    # Don't override an intentional manual close by admin/staff.
    if booking.trek.status == 'Closed' and booking.trek.available_slots == 1:
        booking.trek.status = 'Open'

    admins = User.query.filter_by(role='admin').all()
    for admin in admins:
        notif = Notification(
            user_id=admin.id,
            message=f"Booking Cancelled: User '{current_user.name}' has cancelled their booking for '{booking.trek.name}'. A slot has opened up."
        )
        db.session.add(notif)

    db.session.commit()
    flash('Booking cancelled. Slot has been returned.', 'info')
    return redirect(url_for('user_bp.my_bookings'))


# edit profile
@user_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@user_required
def profile():
    if request.method == 'POST':
        current_user.name  = request.form.get('name')
        current_user.phone = request.form.get('phone')
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('user_bp.profile'))

    return render_template('user/profile.html')

# trek detail page
@user_bp.route('/treks/<int:trek_id>')
@login_required
@user_required
def trek_detail(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    # Block access to cancelled treks
    if trek.status == 'Cancelled':
        flash('This trek has been cancelled and is no longer available.', 'warning')
        return redirect(url_for('user_bp.browse_treks'))

    already_booked = Booking.query.filter_by(
        user_id=current_user.id,
        trek_id=trek_id,
        status='Booked'
    ).first()

    total_booked = Booking.query.filter_by(
        trek_id=trek_id,
        status='Booked'
    ).count()
    return render_template('user/trek_detail.html',
                           trek=trek,
                           already_booked=already_booked,
                           total_booked=total_booked)


# guide profile view
@user_bp.route('/guide/<int:staff_id>')
@login_required
@user_required
def guide_profile(staff_id):
    staff = User.query.get_or_404(staff_id)
    if staff.role != 'staff':
        flash('Not a valid staff member.', 'danger')
        return redirect(url_for('user_bp.browse_treks'))

    # Calculate successful treks (treks guided by this staff that are 'Completed')
    successful_treks = Trek.query.filter_by(
        assigned_staff_id=staff.id, status='Completed'
    ).count()

    return render_template('user/guide_profile.html', staff=staff, successful_treks=successful_treks)