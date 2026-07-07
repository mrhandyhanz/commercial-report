# EduReport — Multi-School Report Generator

A complete web system where schools register, configure their own branding and custom columns, upload Excel sheets, and generate beautiful print-ready report cards.

---

## What's included

| File | Purpose |
|------|---------|
| `app.py` | Flask backend — all routes and logic |
| `templates/landing.html` | Login & register page |
| `templates/register.html` | School setup wizard (4 steps) |
| `templates/dashboard.html` | Upload Excel, view history |
| `templates/settings.html` | Update logo, columns, colours |
| `templates/report.html` | View & print student reports |
| `static/css/style.css` | Shared styles |
| `supabase_setup.sql` | Database tables + security rules |
| `.env.example` | Template for your credentials |
| `requirements.txt` | Python packages |
| `Procfile` | For Railway deployment |

---

## Step 1 — Create your Supabase account (free database + auth)

1. Go to **https://supabase.com** and click **Start your project**
2. Sign up with GitHub or email
3. Click **New Project** — give it a name like `edureport`
4. Wait ~2 minutes for it to set up
5. Go to **SQL Editor** → **New Query**
6. Paste the entire contents of `supabase_setup.sql` and click **Run**
7. Go to **Storage** → **New Bucket**
   - Name: `badges`
   - Check: **Public bucket** ✓
   - Click Save
8. Go to **Settings** → **API**
   - Copy the **Project URL** (looks like `https://xxxx.supabase.co`)
   - Copy the **anon public** key (long string starting with `eyJ...`)

---

## Step 2 — Set up your credentials

1. Copy `.env.example` and rename it to `.env`
2. Open `.env` and fill in:

```
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_ANON_KEY=eyJ...your-anon-key...
SECRET_KEY=any-long-random-string-you-make-up
```

---

## Step 3 — Run locally

```bash
# Install packages
pip install -r requirements.txt

# Run the server
python app.py
```

Open your browser at: **http://localhost:5000**

---

## Step 4 — Deploy to Railway (free hosting, gets a real URL)

1. Go to **https://railway.app** and sign up (free)
2. Click **New Project** → **Deploy from GitHub Repo**
   - Push your project folder to GitHub first, then connect it
   - OR click **New Project** → **Deploy from local** and drag your folder
3. In Railway, go to your project → **Variables** → add:
   - `SUPABASE_URL` = your Supabase URL
   - `SUPABASE_ANON_KEY` = your Supabase key
   - `SECRET_KEY` = your secret string
4. Railway will automatically build and deploy
5. Click **Settings** → **Domains** → **Generate Domain**
6. You get a URL like `edureport-production.railway.app` — share this with schools!

---

## How schools use it

### First time
1. Go to your URL
2. Click **Create Account** — enter email + password
3. Complete the **4-step setup wizard**:
   - Step 1: School name, address, motto
   - Step 2: Upload school badge (PNG), pick accent colour
   - Step 3: Define custom columns (e.g. Maths, English, Science)
   - Step 4: Turn on optional fields (comments, position, signature...)
4. Arrive at Dashboard

### Every term
1. Log in
2. Prepare Excel file with columns matching what was set up
3. Upload on Dashboard
4. View and print all reports with school branding

### Updating settings
- Go to **Settings** to change logo, columns, colours anytime
- Changes apply to next upload

---

## Excel file format

The Excel file must have exactly these columns (case-insensitive):

```
NAME | REG NO | CLASS | [your custom columns...]
```

Example with Maths, English, Science defined:
```
NAME          | REG NO    | CLASS | MATHS | ENGLISH | SCIENCE | COMMENT    | SIGNATURE
John Mukasa   | S001/2025 | S.4A  | 87    | 92      | 78      | Excellent  | Mr. Okello
```

---

## Grading scale

| Percentage | Grade | Description  |
|------------|-------|-------------|
| 90 – 100%  | A+    | Distinction  |
| 80 – 89%   | A     | Excellent    |
| 70 – 79%   | B     | Very Good    |
| 60 – 69%   | C     | Good         |
| 50 – 59%   | D     | Average      |
| Below 50%  | F     | Below Average|

---

## Selling to schools — pricing ideas

| Plan | Price | What they get |
|------|-------|---------------|
| Per term | UGX 100,000/term | Unlimited uploads that term |
| Annual | UGX 300,000/year | Unlimited all year |
| One-time | UGX 500,000 | Lifetime access |

Collect payment via Mobile Money, then manually create their account
or give them a registration link.
