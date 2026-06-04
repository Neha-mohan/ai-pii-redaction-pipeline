import io
import os
import random
import smtplib
from email.message import EmailMessage

from flask import Flask, render_template, request, redirect, url_for, session, send_file
import cv2
import numpy as np
from PIL import Image
from dotenv import load_dotenv

# Advanced detection suites
from sahi import AutoDetectionModel
from sahi.predict import get_sliced_prediction
import easyocr
import re

# Load variables from the hidden .env file into system environment memory
load_dotenv()

app = Flask(__name__)
app.secret_key = 'super_secret_session_encryption_key'  # Set this to a random secret string

# --- MULTI-LAYERED COMPUTER VISION MODEL INITIALIZATION ---

# Initialize SAHI YOLO model wrapper
sahi_model = AutoDetectionModel.from_pretrained(
    model_type='ultralytics',
    model_path='models/best.pt',
    confidence_threshold=0.25,
    device='cpu'
)

# Initialize EasyOCR Reader for the fallback text checking layer
reader = easyocr.Reader(['en'])

# Target Regular Expressions for checking Indian document identifiers
aadhaar_regex = re.compile(r'\b\d{4}[ \-]?\d{4}[ \-]?\d{4}\b')
pan_regex = re.compile(r'\b[A-Z]{5}\d{4}[A-Z]{1}\b', re.IGNORECASE)


# --- ROUTE 1: THE LOGIN PORTAL (SENDER INTERACTION) ---

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # Grab whatever email string the user typed into the input field
        user_email = request.form.get('email')
        
        if user_email:
            # Generate a unique 6-digit random verification code
            generated_otp = str(random.randint(100000, 999999))
            
            # Commit the values to the session cookies so the server remembers them across page reloads
            session['email'] = user_email
            session['otp'] = generated_otp
            
            try:
                # 1. Structure the email container metadata
                msg = EmailMessage()
                msg.set_content(f"Your PII Redactor Verification Code is: {generated_otp}\n\nThis security code is temporary and expires shortly.")
                msg['Subject'] = 'Your Secure Access Verification Code'
                msg['From'] = os.environ.get('SENDER_EMAIL')
                msg['To'] = user_email  # This targets the dynamic user input address
                
                # 2. Open an encrypted SSL network pipeline directly to Gmail's server
                server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
                
                # 3. Securely authenticate your backend using your saved environment secrets
                server.login(os.environ.get('SENDER_EMAIL'), os.environ.get('EMAIL_APP_PASSWORD'))
                
                # 4. Transmit the email package over the internet and disconnect clean
                server.send_message(msg)
                server.quit()
                
                print(f"\n[STAGING NETWORK LOG] Verification code safely sent to: {user_email}\n")
                return redirect(url_for('verify'))
                
            except Exception as e:
                print(f"[SYSTEM NETWORK ERROR] Failed to route SMTP traffic: {e}")
                return "Internal Mail Error: Ensure your .env credentials match your Google app configuration password.", 500
                
    return render_template('login.html')


# --- ROUTE 2: CODE VERIFICATION CHECKER ---

@app.route('/verify', methods=['GET', 'POST'])
def verify():
    if 'email' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        user_otp = request.form.get('otp')
        
        # Match the user submission against the valid record saved inside session memory
        if user_otp == session.get('otp'):
            session['authenticated'] = True
            session.pop('otp', None)  # Wipe the active token immediately for safety
            return redirect(url_for('dashboard'))
        else:
            return render_template('verify.html', error="Invalid verification code. Please request a new token.")
            
    return render_template('verify.html')


# --- ROUTE 3: LOGOUT ROUTINE ---

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# --- ROUTE 4: APPLICATION DASHBOARD ---

@app.route('/dashboard')
def dashboard():
    if not session.get('authenticated'):
        return redirect(url_for('login'))
    return render_template('dashboard.html')


# --- ROUTE 5: COMPUTER VISION DATA PROCESSING PIPELINE ---

@app.route('/redact', methods=['POST'])
def redact_image():
    if not session.get('authenticated'):
        return redirect(url_for('login'))

    if 'photo' not in request.files:
        return "No file uploaded", 400

    file = request.files['photo']
    if file.filename == '':
        return "No selected file", 400

    # Read binary media content cleanly to RAM buffer structures
    file_bytes = file.read()
    nparr = np.frombuffer(file_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return "Invalid image format", 400

    # LAYER 1: Sliced Model Execution via SAHI Grid Windows
    sliced_results = get_sliced_prediction(
        img,
        sahi_model,
        slice_height=416,
        slice_width=416,
        overlap_height_ratio=0.2,
        overlap_width_ratio=0.2
    )

    for object_prediction in sliced_results.object_prediction_list:
        bbox = object_prediction.bbox.to_xyxy()
        x1, y1, x2, y2 = map(int, bbox)
        
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(img.shape[1], x2), min(img.shape[0], y2)
        
        roi = img[y1:y2, x1:x2]
        if roi.size > 0:
            img[y1:y2, x1:x2] = cv2.GaussianBlur(roi, (99, 99), 0)

    # LAYER 2: OCR String Search with Targeted Regex Filters
    text_results = reader.readtext(img)

    for (bbox, text, prob) in text_results:
        clean_text = text.strip()
        is_aadhaar = aadhaar_regex.search(clean_text)
        is_pan = pan_regex.search(clean_text)

        if is_aadhaar or is_pan:
            (top_left, top_right, bottom_right, bottom_left) = bbox
            x1, y1 = map(int, top_left)
            x2, y2 = map(int, bottom_right)
            
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(img.shape[1], x2), min(img.shape[0], y2)
            
            text_roi = img[y1:y2, x1:x2]
            if text_roi.size > 0:
                img[y1:y2, x1:x2] = cv2.GaussianBlur(text_roi, (45, 45), 0)

    # Package output back to network streams
    success, encoded_img = cv2.imencode('.jpg', img)
    if not success:
        return "Error packaging image", 500

    return send_file(
        io.BytesIO(encoded_img.tobytes()),
        mimetype='image/jpeg',
        as_attachment=True,
        download_name='redacted_social_upload.jpg'
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)