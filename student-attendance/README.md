# Student Attendance

A separate Flask app for a teacher to manage a student roster, record daily
present/absent status, review a date, and export a CSV report.

## Deploy as a separate Vercel project

1. Create a Supabase project.
2. In its SQL Editor, run [`schema.sql`](schema.sql).
3. Create a new Vercel project using the same GitHub repository, and set
   **Root Directory** to `student-attendance`.
4. Add these Vercel environment variables for Production (and Preview if used):
   - `SUPABASE_URL`: the Supabase project URL.
   - `SUPABASE_SERVICE_ROLE_KEY`: the service-role key. Keep it only in Vercel
     environment variables; never commit it or put it in browser code.
   - `FLASK_SECRET_KEY`: a long, random secret used to sign login sessions.
   - `TEACHER_PASSWORD`: a strong, unique password for the teacher login.
5. Redeploy after setting the environment variables.

The app uses a server-side service-role key and protects pages with a teacher
password. Keep the Supabase key and teacher password private. The SQL schema
enables row-level security and does not grant table access to public roles.

## Run locally

```powershell
cd student-attendance
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:TEACHER_PASSWORD = "choose-a-local-password"
python app.py
```

Without `VERCEL` set, the app uses a local SQLite database named
`attendance.db`. This local database is for development only; the deployed app
uses Supabase for persistent records.
