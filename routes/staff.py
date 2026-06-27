from flask import Blueprint
from flask_login import login_required
staff_bp = Blueprint('staff_bp', __name__)
@staff_bp.route('/dashboard')
@login_required
def dashboard():
    return "<h1>Staff Dashboard — Coming Soon!</h1>"
