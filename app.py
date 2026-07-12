from flask import Flask
from flask_login import LoginManager
from models import db, User
from config import Config
from werkzeug.security import generate_password_hash

login_manager = LoginManager()

def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.staff import staff_bp
    from routes.user import user_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(staff_bp, url_prefix='/staff')
    app.register_blueprint(user_bp, url_prefix='/user')

    with app.app_context():
        db.create_all()
        seed_admin()

        import os
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    return app

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def seed_admin():
    admin = User.query.filter_by(role='admin').first()
    if not admin:
        new_admin = User(
            name='Admin',
            email='admin@trek.com',
            password_hash=generate_password_hash('admin123'),
            role='admin',
            status='active'
        )
        db.session.add(new_admin)
        db.session.commit()
        print(' Admin created: email=admin@trek.com | password=admin123')

app = create_app()
if __name__ == '__main__':
    app.run(debug=True)