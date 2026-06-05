from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd
import os

app = Flask(__name__)
# Secret key is required for using sessions
app.secret_key = 'your_secret_key_here' 
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
db = SQLAlchemy(app)

# --- DATABASE MODELS ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)

class SpreadsheetRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    column_one = db.Column(db.String(200))
    column_two = db.Column(db.String(200))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

# --- ROUTES ---

@app.route('/')
def login_page():
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup_page():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        hashed_pw = generate_password_hash(password)
        new_user = User(username=username, password_hash=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        return "Account created successfully! <a href='/'>Go to Login</a>"
    return render_template('signup.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username')
    password = request.form.get('password')
    user = User.query.filter_by(username=username).first()
    if user and check_password_hash(user.password_hash, password):
        session['user_id'] = user.id
        return "Login successful! <a href='/upload-dashboard'>Go to Upload</a>"
    return "Invalid username or password."

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username = request.form.get('username')
        user = User.query.filter_by(username=username).first()
        if user:
            return render_template('reset.html', username=username)
        return "User not found!"
    return render_template('forgot.html')

@app.route('/reset-password', methods=['POST'])
def reset_password():
    username = request.form.get('username')
    new_password = request.form.get('new_password')
    user = User.query.filter_by(username=username).first()
    if user:
        user.password_hash = generate_password_hash(new_password)
        db.session.commit()
        return "Password reset successful! <a href='/'>Log in here</a>"
    return "User not found."

@app.route('/upload-dashboard')
def upload_page():
    if 'user_id' not in session:
        return "Please <a href='/'>log in</a> to access this page."
    return render_template('upload.html')

@app.route('/upload', methods=['POST'])
def handle_upload():
    if 'user_id' not in session:
        return "Access denied. Please log in."
    
    file = request.files.get('excel_file')
    if file:
        df = pd.read_excel(file)
        for _, row in df.iterrows():
            record = SpreadsheetRecord(
                column_one=str(row.iloc[0]), 
                column_two=str(row.iloc[1]),
                user_id=session['user_id']
            )
            db.session.add(record)
        db.session.commit()
        return "Success! Data uploaded to your account."
    return "No file uploaded."

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)