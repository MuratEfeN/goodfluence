import os
import secrets
from flask import render_template, flash, redirect, url_for, current_app, abort, request
from flask_login import current_user, login_required
from app import db
from app.events import bp
from app.events.forms import EventForm, CommentForm
# Notification MODELİNİ İMPORT ETTİK DİKKAT!
from app.models import Event, Comment, Notification 

# Resim kaydetme fonksiyonu
def save_picture(form_picture):
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(current_app.root_path, 'static/event_pics', picture_fn)
    form_picture.save(picture_path)
    return picture_fn

@bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_event():
    form = EventForm()
    if form.validate_on_submit():
        picture_file = 'default.jpg'
        if form.image.data:
            picture_file = save_picture(form.image.data)
            
        event = Event(
            title=form.title.data,
            description=form.description.data,
            category=form.category.data,
            location=form.location.data,
            event_date=form.event_date.data,
            author=current_user,
            image_file=picture_file
        )
        db.session.add(event)
        db.session.commit()
        flash('Harika! Etkinliğiniz oluşturuldu.', 'success')
        return redirect(url_for('main.index'))
    
    return render_template('events/create_event.html', title='Etkinlik Oluştur', form=form)

@bp.route('/<int:event_id>', methods=['GET', 'POST'])
def event_detail(event_id):
    event = Event.query.get_or_404(event_id)
    form = CommentForm()
    
    # Yorum Gönderme İşlemi
    if form.validate_on_submit():
        if not current_user.is_authenticated:
            flash('Yorum yapmak için giriş yapmalısınız.', 'info')
            return redirect(url_for('auth.login'))
            
        comment = Comment(
            body=form.body.data,
            author=current_user,
            event=event
        )
        db.session.add(comment)
        
        # --- BİLDİRİM: ETKİNLİK SAHİBİNE ---
        if event.author != current_user:
            notification = Notification(
                message=f'{current_user.username} senin "{event.title}" etkinliğine yorum yaptı.',
                recipient=event.author,
                sender=current_user,
                category='comment',
                link=url_for('events.event_detail', event_id=event.id)
            )
            db.session.add(notification)
        # -----------------------------------

        db.session.commit()
        flash('Yorumunuz paylaşıldı!', 'success')
        return redirect(url_for('events.event_detail', event_id=event.id))
    
    return render_template('events/event_detail.html', title=event.title, event=event, form=form)

@bp.route('/<int:event_id>/update', methods=['GET', 'POST'])
@login_required
def update_event(event_id):
    event = Event.query.get_or_404(event_id)
    if event.author != current_user:
        abort(403)

    form = EventForm()
    if form.validate_on_submit():
        event.title = form.title.data
        event.description = form.description.data
        event.category = form.category.data
        event.location = form.location.data
        event.event_date = form.event_date.data
        
        if form.image.data:
            event.image_file = save_picture(form.image.data)
        
        db.session.commit()
        flash('Etkinlik başarıyla güncellendi!', 'success')
        return redirect(url_for('events.event_detail', event_id=event.id))
    
    elif request.method == 'GET':
        form.title.data = event.title
        form.description.data = event.description
        form.category.data = event.category
        form.location.data = event.location
        form.event_date.data = event.event_date

    return render_template('events/create_event.html', title='Etkinliği Güncelle', form=form, legend='Etkinliği Güncelle')

@bp.route('/<int:event_id>/delete', methods=['POST'])
@login_required
def delete_event(event_id):
    event = Event.query.get_or_404(event_id)
    if event.author != current_user:
        abort(403)
        
    db.session.delete(event)
    db.session.commit()
    flash('Etkinlik silindi!', 'info')
    return redirect(url_for('main.index'))

@bp.route('/<int:event_id>/attend', methods=['POST'])
@login_required
def attend_event(event_id):
    event = Event.query.get_or_404(event_id)
    
    if event.participants.filter_by(id=current_user.id).first():
        event.participants.remove(current_user)
        flash('Etkinlik katılımınızı iptal ettiniz.', 'info')
    else:
        event.participants.append(current_user)
        
        # --- BİLDİRİM: KATILIM ---
        if event.author != current_user:
            notification = Notification(
                message=f'{current_user.username} senin "{event.title}" etkinliğine katılıyor!',
                recipient=event.author,
                sender=current_user,
                category='event',
                link=url_for('events.event_detail', event_id=event.id)
            )
            db.session.add(notification)
        # -------------------------
        
        flash('Süper! Etkinliğe katılımınız alındı.', 'success')
        
    db.session.commit()
    return redirect(url_for('events.event_detail', event_id=event.id))

@bp.route('/comment/<int:comment_id>/like', methods=['POST'])
@login_required
def like_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    
    # Toggle Like
    if comment.likers.filter_by(id=current_user.id).first():
        comment.likers.remove(current_user)
    else:
        comment.likers.append(current_user)
        
        # --- BİLDİRİM: BEĞENİ ---
        # Kendi yorumunu beğenirse bildirim gitmesin
        if comment.author != current_user:
            notification = Notification(
                message=f'{current_user.username} yorumunu beğendi: "{comment.body[:20]}..."',
                recipient=comment.author,
                sender=current_user,
                category='like',
                link=url_for('events.event_detail', event_id=comment.event_id)
            )
            db.session.add(notification)
        # ------------------------
        
    db.session.commit()
    return redirect(url_for('events.event_detail', event_id=comment.event_id))

@bp.route('/comment/<int:comment_id>/reply', methods=['POST'])
@login_required
def reply_comment(comment_id):
    parent_comment = Comment.query.get_or_404(comment_id)
    form = CommentForm()
    
    if form.validate_on_submit():
        reply = Comment(
            body=form.body.data,
            author=current_user,
            event=parent_comment.event,
            parent=parent_comment
        )
        db.session.add(reply)
        
        # --- BİLDİRİM: YANIT (REPLY) ---
        if parent_comment.author != current_user:
            notification = Notification(
                message=f'{current_user.username} yorumuna yanıt verdi.',
                recipient=parent_comment.author,
                sender=current_user,
                category='reply',
                link=url_for('events.event_detail', event_id=parent_comment.event_id)
            )
            db.session.add(notification)
        # -------------------------------

        db.session.commit()
        flash('Yanıtınız gönderildi!', 'success')
    
    return redirect(url_for('events.event_detail', event_id=parent_comment.event_id))