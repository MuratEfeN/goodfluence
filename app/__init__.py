from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_mail import Mail  # <-- EKLENDİ
from config import Config

# Extension'ları global alanda oluşturuyoruz ama henüz app'e bağlamıyoruz
db = SQLAlchemy()
login_manager = LoginManager()
mail = Mail()  # <-- EKLENDİ

# Login gerekirse kullanıcıyı yönlendireceği view
login_manager.login_view = 'auth.login'


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Extension'ları app ile başlatıyoruz
    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)  # <-- EKLENDİ

    # Blueprint Kayıtları
    from app.main import bp as main_bp
    app.register_blueprint(main_bp)

    from app.auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from app.events import bp as events_bp
    app.register_blueprint(events_bp, url_prefix='/events')

    # -------------------------------------------------------------------
    # 🔔 TÜM ŞABLONLARDA GEÇERLİ BİLDİRİM SAYISI (CONTEXT PROCESSOR)
    # -------------------------------------------------------------------
    @app.context_processor
    def inject_notifications():
        if hasattr(current_user, 'is_authenticated') and current_user.is_authenticated:
            notification_count = current_user.new_notifications()
            return dict(notification_count=notification_count)
        return dict(notification_count=0)

    # -------------------------------------------------------------------

    return app
