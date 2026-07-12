from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from models import db, User, Trek, Booking
from functools import wraps
from werkzeug.utils import secure_filename
import os
import time

staff_bp = Blueprint('staff_bp', __name__)

# Check if uploaded file is an allowed image type
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

# Save uploaded image and return its URL path
def save_image(file):
    if file and file.filename and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filename = f"{int(time.time())}_{filename}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(save_path)
        return f"/static/uploads/{filename}"
    return None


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


# staff edit profile
@staff_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@staff_required
def profile():
    if request.method == 'POST':
        current_user.name = request.form.get('name')
        current_user.phone = request.form.get('phone')
        current_user.expertise = request.form.get('expertise')
        current_user.bio = request.form.get('bio')
        current_user.instagram_url = request.form.get('instagram_url')
        current_user.facebook_url = request.form.get('facebook_url')
        current_user.youtube_url = request.form.get('youtube_url')
        
        experience_years = request.form.get('experience_years')
        if experience_years and experience_years.isdigit():
            current_user.experience_years = int(experience_years)
            
        average_rating = request.form.get('average_rating')
        if average_rating:
            try:
                current_user.average_rating = float(average_rating)
            except ValueError:
                pass
        
        image_file = request.files.get('image')
        new_image = save_image(image_file)
        if new_image:
            current_user.profile_image_url = new_image

        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('staff_bp.profile'))

    return render_template('staff/profile.html')
