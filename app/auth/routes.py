from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user
from urllib.parse import urlsplit
from app import db
from app.auth import bp
from app.auth.forms import LoginForm, RegistrationForm
from app.models import User
from flask_mail import Message
from app import db, mail # mail'i import etmeyi unutma
from app.auth.forms import LoginForm, RegistrationForm, RequestResetForm, ResetPasswordForm # Yeni formlar
from flask import current_app

@bp.route('/login', methods=['GET', 'POST'])
def login():
    # Zaten giriş yapmışsa ana sayfaya gönder
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        
        # Kullanıcı yoksa veya şifre yanlışsa hata ver
        if user is None or not user.check_password(form.password.data):
            flash('Geçersiz kullanıcı adı veya parola', 'danger')
            return redirect(url_for('auth.login'))
        
        # Giriş başarılı
        login_user(user, remember=form.remember_me.data)
        
        # Eğer kullanıcı login gerektiren bir sayfaya gitmeye çalıştıysa oraya yönlendir
        next_page = request.args.get('next')
        if not next_page or urlsplit(next_page).netloc != '':
            next_page = url_for('main.index')
        return redirect(next_page)
    
    return render_template('auth/login.html', title='Giriş Yap', form=form)

@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.index'))

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Tebrikler, kayıt oldunuz! Şimdi giriş yapabilirsiniz.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html', title='Kayıt Ol', form=form)


def send_reset_email(user):
    token = user.get_reset_token()
    msg = Message('Goodfluence Şifre Sıfırlama İsteği',
                  # Config'den okuduğumuz mail adresini gönderici yapıyoruz
                  sender=current_app.config['MAIL_USERNAME'], 
                  recipients=[user.email])
    
    msg.body = f'''Şifrenizi sıfırlamak için aşağıdaki linke tıklayın:
{url_for('auth.reset_token', token=token, _external=True)}

Eğer bu isteği siz yapmadıysanız, bu maili görmezden gelin.
'''
    mail.send(msg)

@bp.route("/reset_password", methods=['GET', 'POST'])
def reset_request():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = RequestResetForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        send_reset_email(user)
        flash('Şifre sıfırlama talimatları e-posta adresinize gönderildi.', 'info')
        return redirect(url_for('auth.login'))
    return render_template('auth/reset_request.html', title='Şifremi Unuttum', form=form)

@bp.route("/reset_password/<token>", methods=['GET', 'POST'])
def reset_token(token):
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    user = User.verify_reset_token(token)
    if user is None:
        flash('Bu link geçersiz veya süresi dolmuş.', 'warning')
        return redirect(url_for('auth.reset_request'))
    
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash('Şifreniz başarıyla güncellendi! Giriş yapabilirsiniz.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/reset_token.html', title='Şifreyi Sıfırla', form=form)