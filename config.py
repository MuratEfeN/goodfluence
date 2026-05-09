import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))

# .env dosyasını yükle (Sihir burada!)
load_dotenv(os.path.join(basedir, '.env'))

class Config:
    # Önce .env'e bakar, bulamazsa 'dev-key...' kullanır (Güvenlik önlemi)
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-key-cok-gizli-olmali'
    
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'goodfluence.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # --- MAIL AYARLARI ---
    MAIL_SERVER = 'smtp.googlemail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    
    # Artık şifreler kodda değil, çevresel değişkenlerde!
    MAIL_USERNAME = os.environ.get('EMAIL_USER')
    MAIL_PASSWORD = os.environ.get('EMAIL_PASS')