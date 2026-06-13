"""
EduSphere – Flask Web Application (Tier 2)
==========================================
Endpoints:
  GET  /              → Login page (HTML form)
  POST /login         → Validate student ID + course code
  GET  /resources     → Show download page (requires session)
  GET  /download      → Serve ZIP file (placeholder in PoC)
  GET  /health        → Health check (used by Docker + Nginx)
  GET  /logs          → View recent access logs (admin view)
"""

import os
import socket
from datetime import datetime

import psycopg2
from flask import Flask, request, session, render_template_string, redirect, url_for, jsonify

app = Flask(__name__)
app.secret_key = "edusphere-dev-secret-change-in-prod"

INSTANCE_ID = os.environ.get("INSTANCE_ID", socket.gethostname())
DB_CONFIG = {
    "host":     os.environ.get("DB_HOST", "localhost"),
    "port":     int(os.environ.get("DB_PORT", 5432)),
    "dbname":   os.environ.get("DB_NAME", "edusphere"),
    "user":     os.environ.get("DB_USER", "edusphere_user"),
    "password": os.environ.get("DB_PASSWORD", ""),
}

# ── Database helper ────────────────────────────────────────────────────────
def get_db():
    return psycopg2.connect(**DB_CONFIG)

# ── HTML Templates ─────────────────────────────────────────────────────────
BASE_STYLE = """
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: Arial, sans-serif; }
  body { background: #f0f4fa; min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; }
  .card { background: white; border-radius: 12px; box-shadow: 0 4px 24px rgba(0,0,0,0.10); padding: 40px; width: 100%; max-width: 440px; }
  h1 { color: #1F3864; font-size: 1.8rem; margin-bottom: 4px; }
  h2 { color: #2E75B6; font-size: 1.1rem; font-weight: normal; margin-bottom: 28px; }
  label { display: block; color: #333; font-size: 0.85rem; font-weight: bold; margin-bottom: 6px; margin-top: 16px; }
  input { width: 100%; padding: 10px 14px; border: 1.5px solid #ccd6e8; border-radius: 7px; font-size: 1rem; transition: border 0.2s; }
  input:focus { border-color: #2E75B6; outline: none; }
  button { width: 100%; margin-top: 24px; padding: 12px; background: #2E75B6; color: white; border: none; border-radius: 7px; font-size: 1rem; font-weight: bold; cursor: pointer; }
  button:hover { background: #1F3864; }
  .error { color: #c0392b; background: #fde8e8; border-radius: 6px; padding: 10px 14px; margin-top: 16px; font-size: 0.9rem; }
  .success { color: #1a7a4a; background: #e6f9ef; border-radius: 6px; padding: 10px 14px; margin-bottom: 16px; font-size: 0.9rem; }
  .meta { margin-top: 20px; font-size: 0.75rem; color: #aaa; text-align: center; }
  table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
  th { background: #1F3864; color: white; padding: 8px 12px; text-align: left; }
  td { padding: 8px 12px; border-bottom: 1px solid #e0e8f0; }
  tr:nth-child(even) td { background: #f0f4fa; }
  .badge { display: inline-block; background: #2E75B6; color: white; border-radius: 20px; padding: 2px 10px; font-size: 0.75rem; }
  a.btn { display: inline-block; margin-top: 16px; padding: 10px 24px; background: #2E75B6; color: white; border-radius: 7px; text-decoration: none; font-weight: bold; }
  a.btn:hover { background: #1F3864; }
</style>
"""

LOGIN_TMPL = BASE_STYLE + """
<div class="card">
  <h1>🎓 EduSphere</h1>
  <h2>Cloud Learning Resource Manager</h2>
  {% if error %}<div class="error">{{ error }}</div>{% endif %}
  <form method="POST" action="/login">
    <label>Student ID</label>
    <input name="student_id" placeholder="e.g. 12345678" required>
    <label>Course Code</label>
    <input name="course_code" placeholder="e.g. 6503SEPA" required>
    <button type="submit">Access My Resources</button>
  </form>
  <p class="meta">Served by {{ instance }} &nbsp;·&nbsp; EduSphere PoC v1.0</p>
</div>
"""

RESOURCES_TMPL = BASE_STYLE + """
<div class="card">
  <h1>🎓 EduSphere</h1>
  <h2>Your Course Resources</h2>
  <div class="success">✔ Authenticated as <strong>{{ student_id }}</strong> — Course: <span class="badge">{{ course_code }}</span></div>
  <p style="color:#555;font-size:0.9rem;margin-bottom:16px;">Your personalised resource pack is ready. Click below to download your ZIP file containing PDF notes, links, and video tutorial references.</p>
  <a class="btn" href="/download">⬇ Download Resources ZIP</a>
  <p style="margin-top:16px;font-size:0.85rem;color:#888;">Your access has been logged. <a href="/">Log out</a></p>
  <p class="meta">Served by {{ instance }}</p>
</div>
"""

LOGS_TMPL = BASE_STYLE + """
<div style="max-width:800px;width:100%;padding:20px;">
  <h1 style="color:#1F3864;margin-bottom:16px;">📋 EduSphere – Access Logs</h1>
  <table>
    <tr><th>#</th><th>Student ID</th><th>Course Code</th><th>Timestamp</th><th>Instance</th></tr>
    {% for log in logs %}
    <tr>
      <td>{{ loop.index }}</td>
      <td>{{ log[0] }}</td>
      <td><span class="badge">{{ log[1] }}</span></td>
      <td>{{ log[2] }}</td>
      <td>{{ log[3] }}</td>
    </tr>
    {% endfor %}
  </table>
  <p style="margin-top:16px;"><a href="/">← Back to Login</a></p>
</div>
"""

# ── Routes ─────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template_string(LOGIN_TMPL, error=None, instance=INSTANCE_ID)

@app.route("/login", methods=["POST"])
def login():
    student_id  = request.form.get("student_id", "").strip()
    course_code = request.form.get("course_code", "").strip().upper()

    if not student_id or not course_code:
        return render_template_string(LOGIN_TMPL, error="Please enter both Student ID and Course Code.", instance=INSTANCE_ID)

    try:
        conn = get_db()
        cur  = conn.cursor()

        # Check enrolment
        cur.execute(
            "SELECT 1 FROM students WHERE student_id = %s AND course_code = %s",
            (student_id, course_code)
        )
        if not cur.fetchone():
            cur.close(); conn.close()
            return render_template_string(LOGIN_TMPL, error="Student ID or Course Code not recognised. Please try again.", instance=INSTANCE_ID)

        # Log access
        cur.execute(
            "INSERT INTO access_logs (student_id, course_code, accessed_at, served_by) VALUES (%s, %s, %s, %s)",
            (student_id, course_code, datetime.utcnow(), INSTANCE_ID)
        )
        conn.commit()
        cur.close(); conn.close()

        session["student_id"]  = student_id
        session["course_code"] = course_code
        return redirect(url_for("resources"))

    except Exception as e:
        return render_template_string(LOGIN_TMPL, error=f"Database error: {e}", instance=INSTANCE_ID)

@app.route("/resources")
def resources():
    if "student_id" not in session:
        return redirect(url_for("index"))
    return render_template_string(
        RESOURCES_TMPL,
        student_id=session["student_id"],
        course_code=session["course_code"],
        instance=INSTANCE_ID
    )

@app.route("/download")
def download():
    """In the PoC, returns a simple placeholder text file as the 'ZIP'.
    In production, this would generate a signed SAS URL to Azure Blob Storage."""
    if "student_id" not in session:
        return redirect(url_for("index"))
    content = (
        f"EduSphere Resource Pack\n"
        f"=======================\n"
        f"Student ID:  {session['student_id']}\n"
        f"Course Code: {session['course_code']}\n"
        f"Generated:   {datetime.utcnow().isoformat()}Z\n\n"
        f"In production, this ZIP would contain:\n"
        f"  - PDF lecture notes\n"
        f"  - Curated web links\n"
        f"  - Video tutorial references\n\n"
        f"Served by: {INSTANCE_ID}\n"
    )
    from flask import Response
    return Response(
        content,
        mimetype="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename=edusphere_{session['course_code']}.txt"}
    )

@app.route("/logs")
def logs():
    try:
        conn = get_db()
        cur  = conn.cursor()
        cur.execute("SELECT student_id, course_code, accessed_at, served_by FROM access_logs ORDER BY accessed_at DESC LIMIT 50")
        rows = cur.fetchall()
        cur.close(); conn.close()
        return render_template_string(LOGS_TMPL, logs=rows)
    except Exception as e:
        return f"<p>Error fetching logs: {e}</p>", 500

@app.route("/health")
def health():
    """Health check used by Docker and Nginx upstream probes."""
    try:
        conn = get_db()
        conn.close()
        db_ok = True
    except Exception:
        db_ok = False
    status = "ok" if db_ok else "degraded"
    code   = 200 if db_ok else 503
    return jsonify({"status": status, "instance": INSTANCE_ID, "db_connected": db_ok}), code

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
