from datetime import datetime
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from time import time
import jwt  # pip install pyjwt yapman gerekebilir (Flask ile genelde gelir)
from flask import current_app

# Flask-Login kullanıcı yükleyici
@login_manager.user_loader
def load_user(id):
    return db.session.get(User, int(id))

# --- İLİŞKİ TABLOLARI ---

followers = db.Table('followers',
    db.Column('follower_id', db.Integer, db.ForeignKey('users.id')),
    db.Column('followed_id', db.Integer, db.ForeignKey('users.id'))
)

attendees = db.Table('attendees',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id')),
    db.Column('event_id', db.Integer, db.ForeignKey('events.id'))
)

comment_likes = db.Table('comment_likes',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id')),
    db.Column('comment_id', db.Integer, db.ForeignKey('comments.id'))
)

# --- MODELLER ---

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), index=True, unique=True, nullable=False)
    email = db.Column(db.String(120), index=True, unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    image_file = db.Column(db.String(20), nullable=False, default='default_profile.jpg')
    about_me = db.Column(db.String(500))
    is_admin = db.Column(db.Boolean, default=False)

    # --- DÜZELTME 1: EVENTS İLİŞKİSİ ---
    events = db.relationship('Event', backref='author', lazy='dynamic', cascade="all, delete-orphan")
    
    # Takip Sistemi
    followed = db.relationship(
        'User', secondary=followers,
        primaryjoin=(followers.c.follower_id == id),
        secondaryjoin=(followers.c.followed_id == id),
        backref=db.backref('followers', lazy='dynamic'), 
        lazy='dynamic'
    )

    # --- DÜZELTME 2: NOTIFICATIONS İLİŞKİSİ ---
    notifications = db.relationship(
        'Notification',
        foreign_keys='Notification.recipient_id',
        backref='recipient', lazy='dynamic',
        cascade="all, delete-orphan"
    )

    def new_notifications(self):
        return Notification.query.filter_by(recipient=self, is_read=False).count()

    def follow(self, user):
        if not self.is_following(user):
            self.followed.append(user)

    def unfollow(self, user):
        if self.is_following(user):
            self.followed.remove(user)

    def is_following(self, user):
        return self.followed.filter(
            followers.c.followed_id == user.id).count() > 0

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    # -------------------------------------------------
    # 🔥 EKLENEN METOTLAR (Aynen istediğin şekilde)
    # -------------------------------------------------

    # Token Üretme
    def get_reset_token(self, expires_in=600):  # 600 saniye = 10 dakika
        return jwt.encode(
            {'reset_password': self.id, 'exp': time() + expires_in},
            current_app.config['SECRET_KEY'], algorithm='HS256')

    # Token Doğrulama
    @staticmethod
    def verify_reset_token(token):
        try:
            id = jwt.decode(token, current_app.config['SECRET_KEY'],
                            algorithms=['HS256'])['reset_password']
        except:
            return None
        return db.session.get(User, id)

    # -------------------------------------------------

    def __repr__(self):
        return f'<User {self.username}>'


class Event(db.Model):
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    description = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, index=True, default=datetime.utcnow)
    event_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    location = db.Column(db.String(100), nullable=False, default='Online')
    category = db.Column(db.String(50), nullable=False, default='Genel')
    image_file = db.Column(db.String(20), nullable=False, default='default.jpg')
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    comments = db.relationship('Comment', backref='event', lazy=True, cascade="all, delete-orphan")
    
    participants = db.relationship(
        'User', secondary=attendees,
        backref=db.backref('attended_events', lazy='dynamic'), lazy='dynamic'
    )

    def __repr__(self):
        return f'<Event {self.title}>'


class Comment(db.Model):
    __tablename__ = 'comments'
    
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, index=True, default=datetime.utcnow)
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    
    parent_id = db.Column(db.Integer, db.ForeignKey('comments.id'))
    replies = db.relationship(
        'Comment', backref=db.backref('parent', remote_side=[id]),
        lazy='dynamic', cascade="all, delete-orphan"
    )
    
    likers = db.relationship(
        'User', secondary=comment_likes,
        backref=db.backref('liked_comments', lazy='dynamic'),
        lazy='dynamic'
    )

    # --- DÜZELTME 3: COMMENT YAZARI ---
    author = db.relationship('User', backref=db.backref('comments', cascade="all, delete-orphan"), lazy=True)

    def __repr__(self):
        return f'<Comment {self.body[:20]}...>'


class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    message = db.Column(db.String(255), nullable=False)
    timestamp = db.Column(db.DateTime, index=True, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)
    category = db.Column(db.String(20))
    link = db.Column(db.String(255))
    
    recipient_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    sender = db.relationship('User', foreign_keys=[sender_id])

    def __repr__(self):
        return f'<Notification {self.message}>'
