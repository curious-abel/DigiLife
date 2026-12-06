from flask import Flask, redirect, render_template, request, url_for, flash, jsonify, json, send_from_directory, abort
from models import db, User, Task, Note, Jote, Reminder, Files
from flask_migrate import Migrate
import os
from dotenv import load_dotenv
import cloudinary
import cloudinary.uploader
from werkzeug.utils import secure_filename
from datetime import datetime
from flask_login import current_user, login_user, login_required, LoginManager, logout_user

load_dotenv()
app = Flask(__name__)

cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True
)
#database_url = os.environ.get('DATABASE_URL') or 'sqlite:///note.db'

#if database_url.startswith('postgres://'):
 #   database_url = database_url.replace('postgres://', 'postgresql://', 1)

#app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///note.db' #os.environ.get('DATABASE_URL')
#'sqlite:///note.db' #
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

app.config['SECRET_KEY'] = app.config['SECRET_KEY'] =  os.environ.get('SECRET_KEY', 'fallback-key')
db.init_app(app)
migrate = Migrate(app, db)
print(cloudinary.config().cloud_name)
print(cloudinary.config().api_key)
print(cloudinary.config().api_secret)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)
#UPLOAD_PATH = "upload"
#os.makedirs(UPLOAD_PATH, exist_ok=True)
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/', methods=['GET', 'POST'])
@login_required
def home():
    task = current_user.task
    #task = Task.query.filter_by(user_id=current_user.id).all()
    user = current_user
    if request.method=='POST':
        task_name = request.form.get('task_name')
        if not task_name:
            flash('you cannot save empty task', 'muted')
            return redirect(url_for('home'))
        task1 = Task(task_name=task_name, user_id=current_user.id)
        db.session.add(task1)
        db.session.commit()
        new_task = Task.query.filter_by(user_id=current_user.id).order_by(Task.task_date.desc()).first()
        
        return redirect(url_for('note', task_id=new_task.id))
    return render_template('home.html', user=user, task=task)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method=='POST':
        username = request.form.get('username')
        email=request.form.get('email')
        password1 = request.form.get('password1')
        password=request.form.get('password2')
        if password1 != password:
            flash('password not matched!', 'danger')
            return redirect(url_for('register'))
      

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('the user already exist, please login', 'muted')
            return redirect(url_for('login'))
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return redirect(url_for('login'))  
    return render_template('register.html') 

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method=='POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        if user and user.get_password(password):
            flash('login successful', 'success')
            login_user(user)
            return redirect(url_for('home'))
        else:
            flash('wrong login details! try again', 'danger')
            return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/note/<int:task_id>', methods=['GET', 'POST'])
@login_required
def note(task_id):
    task = Task.query.get_or_404(task_id)
    percentage(task_id=task_id)
    note = Note.query.filter_by(task_id=task_id).all()
    if request.method=='POST':
        content = request.form.get('content')
        if not content:
            flash('please enter your task', 'muted')
            return redirect(url_for('note', task_id=task_id))
        new_note = Note(content=content, task_id=task_id)
        db.session.add(new_note)
        db.session.commit()
        
        return redirect(url_for('note', task_id=task_id))
    return render_template('note.html', note=note, task=task)

@app.route('/update/<int:id>', methods=['POST'])
@login_required
def update(id):
    note = Note.query.get_or_404(id)

    if request.method=='POST':

        completed=request.form.get('completed')
        if completed:
            note.status=True
        else:
            note.status=False
        db.session.add(note)
        db.session.commit()
        
       
        return redirect(url_for('note', task_id=note.task_id))


def percentage(task_id):
    
    all_items = Note.query.filter_by(task_id=task_id).all()
    completed = Note.query.filter_by(task_id=task_id, status=True).all()
    available_task = len(all_items)
    comeplete_task = len(completed)
    if comeplete_task>0:
        
        percentage_done = int((comeplete_task/available_task)*100)
        
    else:
        percentage_done = 0
    task = Task.query.get_or_404(task_id)
    task.percentage_done=percentage_done
    db.session.add(task)
    db.session.commit()
    
@app.route('/delete/<int:id>')
@login_required
def delete(id):
    note = Note.query.get_or_404(id)
    db.session.delete(note)
    db.session.commit()
    return redirect(url_for('note', task_id = note.task_id))

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    note = Note.query.get_or_404(id)
    if request.method=='POST':
        content = request.form.get('content')
        note.content=content
        db.session.commit()
        return redirect(url_for('note', task_id=note.task_id))
    return render_template('edit.html', note=note)

@app.route('/delete_task/<int:id>')
def delete_task(id):
    task = Task.query.get_or_404(id)
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for('home'))

@app.route('/edit_task/<int:id>', methods=['GET', 'POST'])
def edit_task(id):
    task = Task.query.get_or_404(id)
    
    if request.method=='POST':
        task_name = request.form.get('task_name')
        if not task_name:
            flash('task name cannot be empty, enter a name', 'danger')
            return redirect(url_for('edit_task', id=task.id))
        task.task_name = task_name
        db.session.commit()
        return redirect(url_for('home'))
    return render_template('edit_task.html', task=task)

@app.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    
    if request.method=='POST':
        old_pwd = request.form.get('old')
        new_pwd = request.form.get('new')
        confirm_new = request.form.get('confirm-new')
        if not current_user.get_password(old_pwd):
            flash('please enter correct current password', 'danger')
            return redirect(url_for('change_password'))
        if new_pwd !=confirm_new:
            flash('new password do not match', 'danger')
            return redirect(url_for('change_password'))
        if current_user.get_password(old_pwd):
            current_user.set_password(new_pwd)
            db.session.commit()
            flash('password changed successfully', 'success')
            return redirect(url_for('login'))
    return render_template('change_password.html')

@app.route('/jotter')
def jotter():
    return render_template('jotter.html')

@app.route('/notes')
def notes():
    notes = current_user.jote
    #Jote.query.order_by(Jote.id.desc()).all()
    return jsonify([{'id': note.id,
                    'title': note.title,
                    'content': note.content} for note in notes])

@app.route('/delete_note/<int:id>', methods=['POST'])
def delete_note(id):
    note = Jote.query.get_or_404(id)
    db.session.delete(note)
    db.session.commit()
    return jsonify({'status': 'done'})

@app.route('/create_note', methods=['POST'])
def create_note():
    note = Jote(user_id=current_user.id)
    db.session.add(note)
    db.session.commit()
    return jsonify({'id': note.id})

@app.route('/load_note/<int:id>')
def load_note(id):
    note = Jote.query.get_or_404(id)
    return jsonify({'id': note.id, 'title': note.title, 'content': note.content})

@app.route('/save_note/<int:id>', methods=['POST'])
def save(id):
    data = request.json
    note = Jote.query.get_or_404(id)
    capital = data.get('title', '').upper()
    note.title = capital
    note.content = data.get('content', '')
    db.session.commit()
    return jsonify({'status': 'ok'})

@app.route('/diary')
def reminder():
    return render_template('diary.html')
    
@app.route('/events')
def events():
    events = current_user.reminder.order_by(Reminder.exp_date).all()
    #Reminder.query.order_by(Reminder.exp_date).all()
    return jsonify([{'color': event.color, 'event': event.content, 'time': event.exp_date.strftime("%Y-%m-%d") if event.exp_date else None, 'id': event.id} for event in events])

@app.route('/create', methods=['POST'])
def create():
    event = Reminder(user_id = current_user.id)
    db.session.add(event)
    db.session.commit()
    return jsonify({'status': 'ok'})

@app.route('/saving/<int:id>', methods=['POST'])
def saving(id):
    data = request.get_json()
    reminder = Reminder.query.get_or_404(id)
    reminder.content = data.get('reminder')
    date = data.get('date')
    converted_date = datetime.strptime(date, "%Y-%m-%d").date()
    reminder.exp_date = converted_date
    color = data.get('color')
    reminder.color = color
    db.session.commit()
    return jsonify({'status': 'ok'})

@app.route('/delEvent/<int:id>', methods=['POST'])
def delete_event(id):
    event = Reminder.query.get_or_404(id)
    db.session.delete(event)
    db.session.commit()
    return jsonify({'status': 'done'})

@app.route('/check-users')
@login_required
def check_users():
    user_count = User.query.count()
    return render_template('check_users.html', user_count=user_count)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route("/files", methods=["GET", "POST"])
def files():
    if request.method=="POST":
        file = request.files.get("file")
        if not file or not file.filename:
            return "file not selected", 400

        result = cloudinary.uploader.upload(
            file,
            resource_type="auto",
            folder="digilife"
        )
        filename = secure_filename(file.filename)
        
       
        files = Files(file_name=filename, date_created=datetime.now(), 
                      cloudinary_url=result["secure_url"],
                      user_id=current_user.id,
                      public_id=result["public_id"], resource_type=result["resource_type"])
        db.session.add(files)
        db.session.commit()
        return redirect(url_for("files"))
    
    return render_template("files.html")

@app.route("/audio")
def audio():
    files = Files.query.order_by(Files.date_created.desc()).all()
    audios = []
    for i in files:
        uploaded_audios = i.get_files("mp3")
        if uploaded_audios:
            audios.append(uploaded_audios)
    return render_template("audio.html", audios = audios)

@app.route("/video")
def video():
    files = current_user.files
    #Files.query.order_by(Files.date_created.desc()).all()
    videos = []
    for i in files:
        uploaded_videos = i.get_files("mp4")
        if uploaded_videos:
            videos.append(uploaded_videos)
    return render_template("video.html", videos = videos)

@app.route("/document")
def document():
    files = current_user.files
    #Files.query.order_by(Files.date_created.desc()).all()
    documents = []
    for i in files:
        uploaded_documents = i.get_files("pdf", "docx", "pptx")
        if uploaded_documents:
            documents.append(uploaded_documents)
    return render_template("documents.html", documents=documents)

@app.route("/image")
def image():
    files = current_user.files
    #Files.query.order_by(Files.date_created.desc()).all()
    images = []
    for i in files:
        uploaded_pictures = i.get_files("jpg", "jpeg", "png", "gif", "webp")
        if uploaded_pictures:
            images.append(uploaded_pictures)
    return render_template("pictures.html", images=images)
'''
@app.route("/files/download/<int:file_id>")
def download_file(file_id):
    download_file = db.session.get(Files, file_id)
    if download_file is None:
        abort(404)
    return send_from_directory(UPLOAD_PATH, download_file.file_name, as_attachment=True)

@app.route("/files/view/<int:file_id>")
def view_file(file_id):
    download_file = db.session.get(Files, file_id)
    if download_file is None:
        abort(404)
    return send_from_directory(UPLOAD_PATH, download_file.file_name, as_attachment=False)
'''
@app.route("/files/delete/<int:file_id>", methods=["POST"])
def delete_file(file_id):
    files = Files.query.get_or_404(file_id)
    if files.public_id:
        cloudinary.uploader.destroy(files.public_id, resource_type="image")

        db.session.delete(files)
        db.session.commit()
    return redirect(request.referrer or url_for("files"))
        
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__=='__main__':
    with app.app_context():
     #   db.drop_all()
        db.create_all()
    #port = int(os.environ.get("PORT", 10000))  # fallback to 10000 if PORT not set
    #app.run(host="0.0.0.0", port=port, debug=False)
    app.run(debug=True)

