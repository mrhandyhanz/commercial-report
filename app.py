from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from supabase import create_client, Client
from dotenv import load_dotenv
import pandas as pd
import os
import json
import base64
from datetime import datetime

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-change-in-production')

SUPABASE_URL = os.environ.get('SUPABASE_URL', '')
SUPABASE_KEY = os.environ.get('SUPABASE_ANON_KEY', '')

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY) if SUPABASE_URL else None


# ── In-Memory Admin ──────────────────────────────────────────────────────────

ADMIN_SCHOOL = {
    'id': 'admin_school',
    'user_id': 'admin',
    'school_name': 'Admin Demo School',
    'address': '123 Admin Way',
    'motto': 'Excellence in Testing',
    'accent_color': '#c89b3c',
    'columns': '[{"name": "Maths", "type": "score"}, {"name": "English", "type": "score"}]',
    'optional_fields': '{}',
    'badge_url': ''
}

# ── Helpers ──────────────────────────────────────────────────────────────────

def get_school(school_id):
    if school_id == 'admin_school':
        return ADMIN_SCHOOL.copy()
    res = supabase.table('schools').select('*').eq('id', school_id).single().execute()
    return res.data

def get_grade(total, max_score=100):
    pct = (total / max_score * 100) if max_score else 0
    if pct >= 90: return ('A+', 'Distinction')
    if pct >= 80: return ('A',  'Excellent')
    if pct >= 70: return ('B',  'Very Good')
    if pct >= 60: return ('C',  'Good')
    if pct >= 50: return ('D',  'Average')
    return ('F', 'Below Average')

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('landing'))
        return f(*args, **kwargs)
    return decorated


# ── Auth routes ───────────────────────────────────────────────────────────────

@app.route('/')
def landing():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


@app.route('/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    email = data.get('email', '').strip()
    password = data.get('password', '').strip()

    if not email or not password:
        return jsonify({'error': 'Email and password are required'}), 400
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400

    try:
        res = supabase.auth.sign_up({'email': email, 'password': password})
        if res.user:
            return jsonify({'success': True, 'user_id': res.user.id})
        return jsonify({'error': 'Registration failed. Try again.'}), 400
    except Exception as e:
        msg = str(e)
        if 'already registered' in msg.lower():
            return jsonify({'error': 'This email is already registered. Please log in.'}), 400
        return jsonify({'error': msg}), 400


@app.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email', '').strip()
    password = data.get('password', '').strip()

    if email == 'admin' and password == 'admin':
        session['user_id'] = 'admin'
        session['email'] = 'admin@demo.com'
        session['school_id'] = 'admin_school'
        return jsonify({'success': True, 'has_profile': True})

    try:
        if not supabase:
            return jsonify({'error': 'Supabase not configured. Use admin/admin to login.'}), 500
        res = supabase.auth.sign_in_with_password({'email': email, 'password': password})
        if res.user:
            session['user_id'] = res.user.id
            session['email'] = res.user.email

            # Check if school profile exists
            school = supabase.table('schools').select('id').eq('user_id', res.user.id).execute()
            if school.data:
                session['school_id'] = school.data[0]['id']
                return jsonify({'success': True, 'has_profile': True})
            return jsonify({'success': True, 'has_profile': False})
    except Exception as e:
        return jsonify({'error': 'Invalid email or password'}), 401


@app.route('/auth/logout')
def logout():
    session.clear()
    return redirect(url_for('landing'))


# ── Onboarding ────────────────────────────────────────────────────────────────

@app.route('/setup')
@login_required
def setup():
    # If already has profile, go to settings instead
    if 'school_id' in session:
        return redirect(url_for('settings'))
    return render_template('register.html')


@app.route('/setup/save', methods=['POST'])
@login_required
def save_setup():
    try:
        data = request.get_json()

        school_name   = data.get('school_name', '').strip()
        address       = data.get('address', '').strip()
        motto         = data.get('motto', '').strip()
        accent_color  = data.get('accent_color', '#c89b3c')
        columns       = data.get('columns', [])       # list of {name, type}
        optional      = data.get('optional_fields', {})
        badge_b64     = data.get('badge_base64', '')   # data URL string

        if not school_name:
            return jsonify({'error': 'School name is required'}), 400
        if not columns:
            return jsonify({'error': 'Please define at least one column'}), 400

        # Upload badge to Supabase Storage if provided
        badge_url = ''
        if badge_b64 and badge_b64.startswith('data:'):
            header, encoded = badge_b64.split(',', 1)
            ext = 'png' if 'png' in header else 'jpg'
            img_bytes = base64.b64decode(encoded)
            filename = f"{session['user_id']}/badge.{ext}"
            supabase.storage.from_('badges').upload(
                filename, img_bytes,
                file_options={'content-type': f'image/{ext}', 'upsert': 'true'}
            )
            badge_url = supabase.storage.from_('badges').get_public_url(filename)

        school_data = {
            'user_id':        session['user_id'],
            'school_name':    school_name,
            'address':        address,
            'motto':          motto,
            'accent_color':   accent_color,
            'columns':        json.dumps(columns),
            'optional_fields': json.dumps(optional),
            'badge_url':      badge_url,
            'created_at':     datetime.utcnow().isoformat()
        }

        if session.get('user_id') == 'admin':
            ADMIN_SCHOOL.update({
                'school_name': school_name,
                'address': address,
                'motto': motto,
                'accent_color': accent_color,
                'columns': json.dumps(columns),
                'optional_fields': json.dumps(optional),
                'badge_url': badge_url
            })
            session['school_id'] = 'admin_school'
            return jsonify({'success': True})

        res = supabase.table('schools').insert(school_data).execute()
        if res.data:
            session['school_id'] = res.data[0]['id']
            return jsonify({'success': True})
        return jsonify({'error': 'Failed to save school profile'}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ── Dashboard ─────────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    if 'school_id' not in session:
        return redirect(url_for('setup'))
    school = get_school(session['school_id'])
    school['columns']        = json.loads(school.get('columns', '[]'))
    school['optional_fields'] = json.loads(school.get('optional_fields', '{}'))
    return render_template('dashboard.html', school=school)


@app.route('/upload', methods=['POST'])
@login_required
def upload():
    if 'school_id' not in session:
        return jsonify({'error': 'No school profile found'}), 400

    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if not (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
        return jsonify({'error': 'Only Excel files (.xlsx, .xls) are supported'}), 400

    school = get_school(session['school_id'])
    columns        = json.loads(school.get('columns', '[]'))
    optional       = json.loads(school.get('optional_fields', '{}'))
    term           = request.form.get('term', 'Term 1')
    year           = request.form.get('year', str(datetime.now().year))

    try:
        df = pd.read_excel(file)
        df.columns = [str(c).strip() for c in df.columns]

        # Always-required core columns
        core = ['NAME', 'REG NO', 'CLASS']
        df_upper = {c.upper(): c for c in df.columns}

        # Map core columns (case-insensitive)
        core_map = {}
        for req in core:
            for actual_upper, actual in df_upper.items():
                if req in actual_upper or actual_upper in req:
                    core_map[req] = actual
                    break

        missing_core = [c for c in core if c not in core_map]
        if missing_core:
            return jsonify({'error': f'Missing required columns: {", ".join(missing_core)}'}), 400

        # Map school-defined custom columns
        col_map = {}
        missing_custom = []
        for col in columns:
            col_name = col['name']
            matched = None
            for actual_upper, actual in df_upper.items():
                if col_name.upper() in actual_upper or actual_upper in col_name.upper():
                    matched = actual
                    break
            if matched:
                col_map[col_name] = matched
            else:
                missing_custom.append(col_name)

        if missing_custom:
            return jsonify({'error': f'Columns not found in Excel: {", ".join(missing_custom)}. Check your column names match your settings.'}), 400

        # Optional mapped columns
        opt_map = {}
        for opt_key in ['COMMENT', 'SIGNATURE']:
            if optional.get(opt_key.lower(), False):
                for actual_upper, actual in df_upper.items():
                    if opt_key in actual_upper:
                        opt_map[opt_key] = actual
                        break

        # Build students list
        students = []
        score_cols = [c['name'] for c in columns if c['type'] == 'score']

        for _, row in df.iterrows():
            name = str(row[core_map['NAME']]).strip()
            if not name or name.lower() == 'nan':
                continue

            # Scores
            scores = {}
            total = 0
            for col in columns:
                raw = row.get(col_map[col['name']], '')
                if col['type'] == 'score':
                    try:
                        val = float(raw) if pd.notna(raw) else 0
                    except:
                        val = 0
                    scores[col['name']] = val
                    total += val
                else:
                    scores[col['name']] = str(raw).strip() if pd.notna(raw) else ''

            max_score = len(score_cols) * 100
            grade = get_grade(total, max_score)

            student = {
                'name':    name,
                'reg_no':  str(row[core_map['REG NO']]).strip(),
                'class':   str(row[core_map['CLASS']]).strip(),
                'scores':  scores,
                'total':   round(total, 1),
                'grade':   grade,
                'comment': str(row[opt_map['COMMENT']]).strip() if 'COMMENT' in opt_map and pd.notna(row.get(opt_map['COMMENT'], '')) else '',
                'signature': str(row[opt_map['SIGNATURE']]).strip() if 'SIGNATURE' in opt_map and pd.notna(row.get(opt_map.get('SIGNATURE',''), '')) else '',
                'position': 0
            }
            students.append(student)

        # Rank by total
        students.sort(key=lambda x: x['total'], reverse=True)
        for i, s in enumerate(students):
            s['position'] = i + 1

        meta = {
            'school_name':  school['school_name'],
            'address':      school.get('address', ''),
            'motto':        school.get('motto', ''),
            'accent_color': school.get('accent_color', '#c89b3c'),
            'badge_url':    school.get('badge_url', ''),
            'columns':      columns,
            'optional':     optional,
            'term':         term,
            'year':         year,
            'class_name':   students[0]['class'] if students else '',
            'total_students': len(students),
            'generated_at': datetime.now().strftime('%B %d, %Y'),
            'score_cols':   score_cols,
        }

        # Save upload record
        if session.get('user_id') != 'admin':
            try:
                supabase.table('uploads').insert({
                    'school_id':  session['school_id'],
                    'term':       term,
                    'year':       year,
                    'class_name': meta['class_name'],
                    'student_count': len(students),
                    'created_at': datetime.utcnow().isoformat()
                }).execute()
            except:
                pass  # non-critical

        return jsonify({'success': True, 'students': students, 'meta': meta})

    except Exception as e:
        return jsonify({'error': f'Error reading file: {str(e)}'}), 500


# ── Settings ──────────────────────────────────────────────────────────────────

@app.route('/settings')
@login_required
def settings():
    if 'school_id' not in session:
        return redirect(url_for('setup'))
    school = get_school(session['school_id'])
    school['columns']         = json.loads(school.get('columns', '[]'))
    school['optional_fields'] = json.loads(school.get('optional_fields', '{}'))
    return render_template('settings.html', school=school)


@app.route('/settings/save', methods=['POST'])
@login_required
def save_settings():
    try:
        data = request.get_json()
        badge_b64    = data.pop('badge_base64', '')
        badge_url    = data.get('badge_url', '')

        if badge_b64 and badge_b64.startswith('data:'):
            header, encoded = badge_b64.split(',', 1)
            ext = 'png' if 'png' in header else 'jpg'
            img_bytes = base64.b64decode(encoded)
            filename = f"{session['user_id']}/badge.{ext}"
            supabase.storage.from_('badges').upload(
                filename, img_bytes,
                file_options={'content-type': f'image/{ext}', 'upsert': 'true'}
            )
            badge_url = supabase.storage.from_('badges').get_public_url(filename)

        update = {
            'school_name':    data.get('school_name'),
            'address':        data.get('address'),
            'motto':          data.get('motto'),
            'accent_color':   data.get('accent_color'),
            'columns':        json.dumps(data.get('columns', [])),
            'optional_fields': json.dumps(data.get('optional_fields', {})),
            'badge_url':      badge_url,
        }
        
        if session.get('user_id') == 'admin':
            ADMIN_SCHOOL.update(update)
            return jsonify({'success': True})

        supabase.table('schools').update(update).eq('id', session['school_id']).execute()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ── Report page ───────────────────────────────────────────────────────────────

@app.route('/reports')
@login_required
def reports():
    return render_template('report.html')


if __name__ == '__main__':
    app.run(debug=True, port=5000)
