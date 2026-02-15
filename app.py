from flask import Flask, render_template, request, session, redirect, url_for, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'buddyfinderr_secret_key'  # In production, use a secure secret key
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max file size
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
DATABASE = 'database.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth'))
        return f(*args, **kwargs)
    return decorated_function

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/auth', methods=['GET', 'POST'])
def auth():
    if request.method == 'POST':
        action = request.form.get('action')
        email = request.form.get('email')
        password = request.form.get('password')
        
        db = get_db()
        cursor = db.cursor()

        if action == 'register':
            full_name = request.form.get('fullName')
            # Check if email exists
            cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
            if cursor.fetchone():
                return jsonify({'success': False, 'message': 'Email already registered'})
            
            hashed_pw = generate_password_hash(password)
            cursor.execute('INSERT INTO users (email, password, full_name) VALUES (?, ?, ?)', 
                           (email, hashed_pw, full_name))
            db.commit()
            return jsonify({'success': True, 'message': 'Account created successfully. Please login.'})

        elif action == 'login':
            cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
            user = cursor.fetchone()
            
            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['full_name'] = user['full_name']
                session['email'] = user['email']
                session['profile_photo'] = user['profile_photo'] if user['profile_photo'] else None
                return jsonify({'success': True, 'redirect': '/dashboard'})
            else:
                return jsonify({'success': False, 'message': 'Invalid credentials'})
                
    return render_template('auth.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    cursor = db.cursor()
    
    # Fetch all groups with creator and course info
    cursor.execute('''
        SELECT sg.*, c.name as course_name, c.code as course_code, u.full_name as creator_name,
               (SELECT COUNT(*) FROM study_group_members sgm WHERE sgm.group_id = sg.id) as member_count,
               EXISTS(SELECT 1 FROM study_group_members WHERE group_id = sg.id AND user_id = ?) as is_member
        FROM study_groups sg
        LEFT JOIN courses c ON sg.course_id = c.id
        LEFT JOIN users u ON sg.created_by = u.id
        ORDER BY sg.created_at DESC
    ''', (session['user_id'],))
    groups = [dict(row) for row in cursor.fetchall()]

    # Fetch courses for create dialog
    cursor.execute('SELECT * FROM courses ORDER BY code')
    courses = [dict(row) for row in cursor.fetchall()]
    
    return render_template('dashboard.html', groups=groups, courses=courses, user=session)

@app.route('/api/groups', methods=['POST'])
@login_required
def create_group():
    data = request.json
    name = data.get('name')
    description = data.get('description')
    course_id = data.get('course_id') or None
    max_members = data.get('max_members')
    location = data.get('meeting_location')
    time = data.get('meeting_time')
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''
        INSERT INTO study_groups (name, description, course_id, max_members, meeting_location, meeting_time, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (name, description, course_id, max_members, location, time, session['user_id']))
    
    group_id = cursor.lastrowid
    # Add creator as member
    cursor.execute('INSERT INTO study_group_members (group_id, user_id) VALUES (?, ?)', (group_id, session['user_id']))
    db.commit()
    
    return jsonify({'success': True})

@app.route('/api/groups/<int:group_id>/join', methods=['POST'])
@login_required
def join_group(group_id):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute('INSERT INTO study_group_members (group_id, user_id) VALUES (?, ?)', (group_id, session['user_id']))
        db.commit()
        return jsonify({'success': True})
    except sqlite3.IntegrityError:
        return jsonify({'success': False, 'message': 'Already a member'})

@app.route('/api/groups/<int:group_id>/leave', methods=['POST'])
@login_required
def leave_group(group_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('DELETE FROM study_group_members WHERE group_id = ? AND user_id = ?', (group_id, session['user_id']))
    db.commit()
    return jsonify({'success': True})

@app.route('/my-groups')
@login_required
def my_groups():
    db = get_db()
    cursor = db.cursor()
    
    # Fetch groups where the user is a member
    cursor.execute('''
        SELECT sg.*, c.name as course_name, c.code as course_code, u.full_name as creator_name,
               (SELECT COUNT(*) FROM study_group_members sgm WHERE sgm.group_id = sg.id) as member_count,
               1 as is_member
        FROM study_groups sg
        JOIN study_group_members sgm ON sg.id = sgm.group_id
        LEFT JOIN courses c ON sg.course_id = c.id
        LEFT JOIN users u ON sg.created_by = u.id
        WHERE sgm.user_id = ?
        ORDER BY sg.created_at DESC
    ''', (session['user_id'],))
    groups = [dict(row) for row in cursor.fetchall()]

    return render_template('my_groups.html', groups=groups, user=session)

@app.route('/find-buddies')
@login_required
def find_buddies():
    db = get_db()
    cursor = db.cursor()
    
    # Logic to find buddies (e.g., users in same courses or just all users)
    # For now, let's list users who are not the current user
    cursor.execute('SELECT id, full_name, email FROM users WHERE id != ?', (session['user_id'],))
    users = [dict(row) for row in cursor.fetchall()]
    
    return render_template('find_buddies.html', users=users, user=session)

@app.route('/messages')
@login_required
def messages():
    db = get_db()
    cursor = db.cursor()
    
    # Groups the user is in serve as chat rooms
    cursor.execute('''
        SELECT sg.id, sg.name, sg.description
        FROM study_groups sg
        JOIN study_group_members sgm ON sg.id = sgm.group_id
        WHERE sgm.user_id = ?
    ''', (session['user_id'],))
    groups = [dict(row) for row in cursor.fetchall()]
    
    return render_template('messages.html', groups=groups, user=session)

@app.route('/group/<int:group_id>')
@login_required
def group_chat(group_id):
    db = get_db()
    cursor = db.cursor()
    
    # verify membership
    cursor.execute('SELECT * FROM study_group_members WHERE group_id = ? AND user_id = ?', (group_id, session['user_id']))
    if not cursor.fetchone():
        return redirect(url_for('dashboard'))
        
    cursor.execute('SELECT * FROM study_groups WHERE id = ?', (group_id,))
    group = cursor.fetchone()
    
    return render_template('group_chat.html', group=group, user=session)

@app.route('/api/groups/<int:group_id>/messages', methods=['GET'])
@login_required
def get_messages(group_id):
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute('''
        SELECT m.id, m.content, m.created_at, u.full_name, m.user_id
        FROM messages m
        JOIN users u ON m.user_id = u.id
        WHERE m.group_id = ?
        ORDER BY m.created_at ASC
    ''', (group_id,))
    
    messages = [dict(row) for row in cursor.fetchall()]
    return jsonify({'messages': messages, 'current_user_id': session['user_id']})

@app.route('/api/groups/<int:group_id>/messages', methods=['POST'])
@login_required
def send_message(group_id):
    data = request.json
    content = data.get('content')
    
    if not content:
        return jsonify({'success': False, 'message': 'Message cannot be empty'})
        
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute('INSERT INTO messages (group_id, user_id, content) VALUES (?, ?, ?)', 
                   (group_id, session['user_id'], content))
    db.commit()
    
    return jsonify({'success': True})


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        
        db = get_db()
        cursor = db.cursor()
        
        # Handle profile photo upload
        if 'profile_photo' in request.files:
            file = request.files['profile_photo']
            if file and file.filename != '' and allowed_file(file.filename):
                # Create uploads directory if it doesn't exist
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                
                # Generate secure filename with user ID prefix
                filename = secure_filename(file.filename)
                unique_filename = f"user_{session['user_id']}_{filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                
                # Delete old profile photo if exists
                cursor.execute('SELECT profile_photo FROM users WHERE id = ?', (session['user_id'],))
                old_photo = cursor.fetchone()
                if old_photo and old_photo['profile_photo']:
                    old_path = os.path.join('static', old_photo['profile_photo'])
                    if os.path.exists(old_path):
                        os.remove(old_path)
                
                # Save new photo
                file.save(filepath)
                
                # Update database with relative path
                relative_path = f"uploads/{unique_filename}"
                cursor.execute('UPDATE users SET full_name = ?, profile_photo = ? WHERE id = ?', 
                             (full_name, relative_path, session['user_id']))
            else:
                # Update only full name if no valid photo
                cursor.execute('UPDATE users SET full_name = ? WHERE id = ?', (full_name, session['user_id']))
        else:
            # Update only full name if no photo uploaded
            cursor.execute('UPDATE users SET full_name = ? WHERE id = ?', (full_name, session['user_id']))
        
        db.commit()
        session['full_name'] = full_name  # Update session
        
        # Update profile_photo in session
        cursor.execute('SELECT profile_photo FROM users WHERE id = ?', (session['user_id'],))
        updated_user = cursor.fetchone()
        session['profile_photo'] = updated_user['profile_photo'] if updated_user['profile_photo'] else None
        
        return redirect(url_for('profile'))
        
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
    user_data = cursor.fetchone()
    
    return render_template('profile.html', user_data=user_data, user=session)

if __name__ == '__main__':
    # Initialize DB first if needed
    if not os.path.exists(DATABASE):
        import database
        database.init_db()
    app.run(debug=True, port=5001)
