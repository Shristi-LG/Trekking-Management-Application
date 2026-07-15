from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(20), default='Pending')
    status = db.Column(db.String(20), default='active', nullable=False)
    # For staff   -> 'pending' / 'approved' / 'blacklisted'
    # For trekker -> 'active' / 'blacklisted'
    # For admin   -> always 'active'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Staff profile fields
    profile_image_url = db.Column(db.String(300))
    expertise = db.Column(db.String(200))
    bio = db.Column(db.Text)
    instagram_url = db.Column(db.String(200))
    facebook_url = db.Column(db.String(200))
    youtube_url = db.Column(db.String(200))
    experience_years = db.Column(db.Integer, default=0)
    average_rating = db.Column(db.Float, default=0.0)

    assigned_treks = db.relationship('Trek', backref='staff', lazy=True)
    bookings = db.relationship('Booking', backref='user', lazy=True)
    notifications = db.relationship('Notification', backref='user', lazy=True, cascade="all, delete-orphan", order_by="desc(Notification.created_at)")



    def __repr__(self):
        return f"<User {self.name} ({self.role})>"
    
class Trek(db.Model):
    __tablename__ = 'treks'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)   # Easy / Moderate / Hard
    duration = db.Column(db.Integer, nullable=False)        
    total_slots = db.Column(db.Integer, nullable=False)
    available_slots = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='Pending', nullable=False) # Pending / Approved / Open / Closed / Completed
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text)
    image_url = db.Column(db.String(300))
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # One trek -> many bookings
    bookings = db.relationship('Booking', backref='trek', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Trek {self.name}>"


class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey('treks.id'), nullable=False)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='Booked', nullable=False) # Booked / Cancelled / Completed
    

    def __repr__(self):
        return f"<Booking user={self.user_id} trek={self.trek_id}>"

class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Notification user={self.user_id} read={self.is_read}>"
