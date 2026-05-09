from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
# SelectField EKLENDİ
from wtforms import StringField, TextAreaField, SubmitField, DateTimeLocalField, SelectField
from wtforms.validators import DataRequired, Length

class EventForm(FlaskForm):
    title = StringField('Etkinlik Başlığı', validators=[DataRequired(), Length(min=5, max=140)])
    
    # --- YENİ ALAN: KATEGORİ SEÇİMİ ---
    category = SelectField('Kategori', choices=[
        ('Genel', 'Genel'),
        ('Çevre', 'Çevre & Doğa'),
        ('Eğitim', 'Eğitim & Atölye'),
        ('Teknoloji', 'Teknoloji & Yazılım'),
        ('Sanat', 'Sanat & Müzik'),
        ('Spor', 'Spor & Sağlık'),
        ('Yardım', 'Sosyal Sorumluluk')
    ], validators=[DataRequired()])
    # ----------------------------------

    # --- YENİ ALANLAR ---
    location = StringField('Konum', validators=[DataRequired(), Length(max=100)])
    event_date = DateTimeLocalField('Tarih ve Saat', format='%Y-%m-%dT%H:%M', validators=[DataRequired()])
    # --------------------
    
    description = TextAreaField('Açıklama', validators=[DataRequired(), Length(min=10)])
    image = FileField('Etkinlik Görseli', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Sadece resim dosyaları!')])
    submit = SubmitField('Etkinliği Paylaş')


class CommentForm(FlaskForm):
    body = TextAreaField('Yorumunuz', validators=[DataRequired(), Length(min=1, max=500)])
    submit = SubmitField('Gönder')