from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SubmitField, FileField
from wtforms.validators import DataRequired, Length

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class AnggotaForm(FlaskForm):
    nama = StringField('Nama', validators=[DataRequired()])
    jabatan = StringField('Jabatan', validators=[DataRequired()])
    foto = FileField('Foto')
    submit = SubmitField('Simpan')

class KegiatanForm(FlaskForm):
    judul = StringField('Judul', validators=[DataRequired()])
    deskripsi = TextAreaField('Deskripsi', validators=[DataRequired()])
    submit = SubmitField('Simpan')

class BeritaForm(FlaskForm):
    judul = StringField('Judul', validators=[DataRequired()])
    isi = TextAreaField('Isi', validators=[DataRequired()])
    submit = SubmitField('Simpan')

class GaleriForm(FlaskForm):
    judul = StringField('Judul', validators=[DataRequired()])
    gambar = FileField('Gambar')
    submit = SubmitField('Upload')

class SuratForm(FlaskForm):
    judul = StringField('Judul', validators=[DataRequired()])
    isi = TextAreaField('Isi', validators=[DataRequired()])
    submit = SubmitField('Simpan')

