from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length, Email, ValidationError
from flask_login import current_user
from app.models import User

class UpdateAccountForm(FlaskForm):
    username = StringField('Kullanıcı Adı', validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('E-posta', validators=[DataRequired(), Email()])
    picture = FileField('Profil Resmi Güncelle', validators=[FileAllowed(['jpg', 'png'])])
    about_me = TextAreaField('Hakkımda', validators=[Length(min=0, max=500)])
    submit = SubmitField('Güncelle')

    # Eğer kullanıcı adını değiştirmiyorsa veritabanını boşuna yormayalım veya hata vermeyelim
    def validate_username(self, username):
        if username.data != current_user.username:
            user = User.query.filter_by(username=username.data).first()
            if user:
                raise ValidationError('Bu kullanıcı adı zaten alınmış.')

    def validate_email(self, email):
        if email.data != current_user.email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Bu e-posta adresi zaten kullanılıyor.')