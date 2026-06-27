from flask import Blueprint
from flask_login import login_required
user_bp = Blueprint('user_bp', __name__)
@user_bp.route('/dashboard')
@login_required
def dashboard():
    return "<h1>User Dashboard — Coming Soon!</h1>"

