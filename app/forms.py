from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, BooleanField, TextAreaField, SelectField, IntegerField, EmailField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional, URL, NumberRange


class LoginForm(FlaskForm):
    email = EmailField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember me')


class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(3, 40)])
    email = EmailField('Email', validators=[DataRequired(), Email()])
    display_name = StringField('Display name', validators=[Optional(), Length(max=80)])
    password = PasswordField('Password', validators=[DataRequired(), Length(8)])
    confirm = PasswordField('Confirm password', validators=[DataRequired(), EqualTo('password')])


class ProfileForm(FlaskForm):
    display_name = StringField('Display name', validators=[Optional(), Length(max=80)])
    bio = TextAreaField('Bio', validators=[Optional(), Length(max=300)])
    timezone = SelectField('Timezone', choices=[
        ('UTC', 'UTC'), ('US/Eastern', 'US/Eastern'), ('US/Pacific', 'US/Pacific'),
        ('Europe/London', 'Europe/London'), ('Europe/Paris', 'Europe/Paris'),
        ('Asia/Kolkata', 'Asia/Kolkata'), ('Asia/Tokyo', 'Asia/Tokyo'),
        ('Australia/Sydney', 'Australia/Sydney'),
    ])
    avatar = FileField('Profile photo', validators=[Optional(), FileAllowed(['jpg', 'jpeg', 'png', 'webp'])])


class NotificationForm(FlaskForm):
    notif_email_down = BooleanField('Email when endpoint goes down')
    notif_email_up = BooleanField('Email when endpoint recovers')
    notif_email_slow = BooleanField('Email on slow responses')
    notif_email_weekly = BooleanField('Weekly digest email')


class ChangePasswordForm(FlaskForm):
    current = PasswordField('Current password', validators=[DataRequired()])
    new_password = PasswordField('New password', validators=[DataRequired(), Length(8)])
    confirm = PasswordField('Confirm new password', validators=[DataRequired(), EqualTo('new_password')])


class EndpointForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(max=100)])
    url = StringField('URL', validators=[DataRequired(), Length(max=500)])
    check_interval = IntegerField('Check interval (seconds)', validators=[DataRequired(), NumberRange(30, 3600)], default=60)
    tag = StringField('Tag', validators=[Optional(), Length(max=40)])
    expected_status = IntegerField('Expected HTTP status', validators=[Optional(), NumberRange(100, 599)], default=200)
