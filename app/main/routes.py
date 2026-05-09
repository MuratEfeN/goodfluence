import os
import secrets
from flask import render_template, request, url_for, flash, redirect, current_app, abort
from flask_login import login_required, current_user
from app import db
from app.main import bp
from app.main.forms import UpdateAccountForm
from app.models import User, Event, Notification 

# --- YENİ IMPORTLAR ---
from app.auth.utils import admin_required  # Yazdığımız decorator
from app.models import User, Event, Comment, Notification  # Modellerin hepsi lazım olabilir
# -----------------------

# (save_profile_picture fonksiyonu burada kalacak, dokunma...)
def save_profile_picture(form_picture):
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(current_app.root_path, 'static/profile_pics', picture_fn)
    form_picture.save(picture_path)
    return picture_fn

@bp.route('/')
@bp.route('/index')
def index():
    # URL'den sayfa numarasını al (Varsayılan: 1)
    page = request.args.get('page', 1, type=int)
    
    search_query = request.args.get('q')
    category_filter = request.args.get('category')
    
    query = Event.query
    
    if category_filter:
        query = query.filter_by(category=category_filter)
        
    if search_query:
        query = query.filter(
            (Event.title.contains(search_query)) | 
            (Event.description.contains(search_query))
        )
    
    events = query.order_by(Event.date_posted.desc()).paginate(page=page, per_page=6)
    
    return render_template('index.html', title='Ana Sayfa', events=events, search_query=search_query)

# --- PROFİL ---
@bp.route('/user/<string:username>')
def user_profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    events = Event.query.filter_by(author=user).order_by(Event.date_posted.desc()).all()
    return render_template('user.html', user=user, events=events)

@bp.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = UpdateAccountForm()
    if form.validate_on_submit():
        if form.picture.data:
            picture_file = save_profile_picture(form.picture.data)
            current_user.image_file = picture_file
        
        current_user.username = form.username.data
        current_user.email = form.email.data
        current_user.about_me = form.about_me.data
        db.session.commit()
        flash('Profiliniz güncellendi!', 'success')
        return redirect(url_for('main.user_profile', username=current_user.username))
    
    elif request.method == 'GET':
        form.username.data = current_user.username
        form.email.data = current_user.email
        form.about_me.data = current_user.about_me
        
    return render_template('edit_profile.html', title='Profili Düzenle', form=form)


# --- DASHBOARD ---
@bp.route('/dashboard')
@login_required
def dashboard():
    created_events = Event.query.filter_by(author=current_user).order_by(Event.date_posted.desc()).all()
    attending_events = current_user.attended_events.order_by(Event.event_date.asc()).all()
    
    return render_template('dashboard.html', 
                           title='Kontrol Paneli', 
                           created_events=created_events, 
                           attending_events=attending_events)


# --- TAKİP / TAKİPTEN ÇIKMA ---
@bp.route('/follow/<username>')
@login_required
def follow(username):
    user = User.query.filter_by(username=username).first()
    
    current_user.follow(user)
    
    if user != current_user:
        notification = Notification(
            message=f'{current_user.username} seni takip etmeye başladı.',
            recipient=user,
            sender=current_user,
            category='follow',
            link=url_for('main.user_profile', username=current_user.username)
        )
        db.session.add(notification)

    db.session.commit()
    flash(f'{username} kullanıcısını takip ediyorsunuz!', 'success')
    return redirect(url_for('main.user_profile', username=username))

@bp.route('/unfollow/<username>')
@login_required
def unfollow(username):
    user = User.query.filter_by(username=username).first()
    if user is None:
        flash(f'{username} kullanıcısı bulunamadı.', 'danger')
        return redirect(url_for('main.index'))
        
    if user == current_user:
        flash('Kendinizi takipten çıkamazsınız!', 'warning')
        return redirect(url_for('main.user_profile', username=username))
    
    current_user.unfollow(user)
    db.session.commit()
    flash(f'{username} kullanıcısını takipten çıktınız.', 'info')
    return redirect(url_for('main.user_profile', username=username))


# --- BİLDİRİMLER ---
@bp.route('/notifications')
@login_required
def notifications():
    user_notifications = current_user.notifications.order_by(Notification.timestamp.desc()).all()
    
    for n in user_notifications:
        n.is_read = True
    db.session.commit()
    
    return render_template('notifications.html', notifications=user_notifications)


# --- TAKİPÇİLER / TAKİP EDİLENLER ---
@bp.route('/user/<string:username>/followers')
def followers_list(username):
    user = User.query.filter_by(username=username).first_or_404()
    users = user.followers.all()
    return render_template('user_list.html', users=users, user=user, list_title='Takipçiler')

@bp.route('/user/<string:username>/following')
def following_list(username):
    user = User.query.filter_by(username=username).first_or_404()
    users = user.followed.all()
    return render_template('user_list.html', users=users, user=user, list_title='Takip Edilenler')


# ---------------------------------------------------------------------------
# --- AŞAĞISI YENİ EKLENEN ADMIN ROTALARI ---
# ---------------------------------------------------------------------------

@bp.route('/admin')
@admin_required
def admin_dashboard():
    users_count = User.query.count()
    events_count = Event.query.count()
    comments_count = Comment.query.count()
    
    users = User.query.order_by(User.id.desc()).all()
    
    return render_template('admin/dashboard.html', 
                           users=users,
                           users_count=users_count, 
                           events_count=events_count, 
                           comments_count=comments_count)

@bp.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@admin_required
def delete_user_admin(user_id):
    user = User.query.get_or_404(user_id)
    if user == current_user:
        flash('Kendinizi silemezsiniz!', 'warning')
        return redirect(url_for('main.admin_dashboard'))
    
    db.session.delete(user)
    db.session.commit()
    flash(f'{user.username} adlı kullanıcı ve tüm verileri silindi.', 'success')
    return redirect(url_for('main.admin_dashboard'))

@bp.route('/admin/make_admin/<int:user_id>', methods=['POST'])
@admin_required
def toggle_admin(user_id):
    user = User.query.get_or_404(user_id)
    if user == current_user:
        flash('Kendi yetkinizi değiştiremezsiniz.', 'warning')
        return redirect(url_for('main.admin_dashboard'))
        
    user.is_admin = not user.is_admin
    db.session.commit()
    status = "Yönetici yapıldı" if user.is_admin else "Yöneticiliği alındı"
    flash(f'{user.username} {status}.', 'info')
    return redirect(url_for('main.admin_dashboard'))
