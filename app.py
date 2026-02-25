from flask import Flask, render_template, request, jsonify, send_from_directory
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import sys
from flask_cloudflared import run_with_cloudflared

app = Flask(__name__)
run_with_cloudflared(app) # Automatically exposes on Cloudflare!

# Email configuration
SENDER_EMAIL = "sidhesh464@gmail.com"
SENDER_PASSWORD = "uwzsvojnvrhhzjyo"  # Updated for sidhesh464@gmail.com
RECIPIENT_EMAIL = "sidhesh464@gmail.com"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/robots.txt')
def robots():
    return send_from_directory(app.static_folder, 'robots.txt')

@app.route('/sitemap.xml')
def sitemap():
    return send_from_directory(app.static_folder, 'sitemap.xml')

import threading
import json
import os
from datetime import datetime

LEADS_FILE = 'leads.json'

def save_lead_to_file(data, timestamp):
    leads = []
    if os.path.exists(LEADS_FILE):
        try:
            with open(LEADS_FILE, 'r') as f:
                leads = json.load(f)
        except:
            leads = []
    
    data['timestamp'] = timestamp
    leads.append(data)
    
    with open(LEADS_FILE, 'w') as f:
        json.dump(leads, f, indent=4)

def send_email_async(name, phone, age):
    try:
        subject = f"🚨 URGENT: New Star Health Lead - {name}"
        body = f"NEW LEAD RECEIVED IMMEDIATELY\n\nName: {name}\nPhone: {phone}\nAge: {age}"
        
        # Using Port 465 (SMTP_SSL) is significantly faster for Gmail
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = RECIPIENT_EMAIL
        msg['Subject'] = subject
        msg['X-Priority'] = '1 (Highest)'
        msg.attach(MIMEText(body, 'plain'))
        
        server.send_message(msg)
        server.quit()
        print(f">>> ✅ Instant Email sent for {name}", file=sys.stderr)
    except Exception as email_err:
        print(f">>> ❌ Email failed: {email_err}", file=sys.stderr)



@app.route('/dashboard')
def dashboard():
    leads = []
    if os.path.exists(LEADS_FILE):
        with open(LEADS_FILE, 'r') as f:
            leads = json.load(f)
    return render_template('dashboard.html', leads=reversed(leads))

@app.route('/submit_lead', methods=['POST'])
def submit_lead():
    # Capture timestamp IMMEDIATELY to ensure 100% accuracy
    arrival_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f">>> Received lead at {arrival_time}", file=sys.stderr)
    
    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"status": "error", "message": "Invalid request format"}), 400

        name = data.get('name')
        phone = data.get('phone')
        age = data.get('age')

        if not all([name, phone, age]):
            return jsonify({"status": "error", "message": "All fields are required"}), 400

        # Save lead to file with the exact arrival time
        save_lead_to_file(data, arrival_time)

        # Start email in background thread
        thread = threading.Thread(target=send_email_async, args=(name, phone, age))
        thread.start()

        return jsonify({"status": "success", "message": "Lead submitted successfully"})

    except Exception as e:
        print(f">>> 💥 Critical Error: {e}", file=sys.stderr)
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    print(">>> Starting server on http://0.0.0.0:5000", file=sys.stderr)
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
