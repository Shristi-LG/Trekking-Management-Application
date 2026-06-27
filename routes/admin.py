from flask import Blueprint, render_template
from flask_login import login_required, current_user
admin_bp = Blueprint('admin_bp', __name__)
@admin_bp.route('/dashboard')
@login_required
def dashboard():
    return "<h1>Admin Dashboard — Coming Soon!</h1>"