# AI-Driven PII Redaction Pipeline for Social Media


https://github.com/user-attachments/assets/4fb7db9a-1ddc-43c2-baeb-cbb706ad9023


An end-to-end web application that secures user uploads by automatically detecting and masking Personal Identifiable Information (PII) before redistribution. 

Designed with strict privacy constraints, this architecture processes all media entirely in volatile RAM, guaranteeing zero persistent disk writes.

## 🚀 Key Features

* **Zero-Persistence Architecture:** Media streams are handled purely via Python's `io.BytesIO` memory buffers. Images are flushed immediately upon download, leaving no artifacts on the server.
* **Sliced Object Detection (SAHI):** Integrates Slicing Aided Hyper Inference over a custom YOLOv11 model. This preserves native high-resolution canvas details, radically improving the detection of small, distant background documents that standard downsampling drops.
* **Biometric Bypass:** Structurally designed to obscure document identifiers (PAN, Aadhaar) while explicitly avoiding the redaction of faces and biometric data to preserve social context.
* **Smart OCR Fallback:** Utilizes `EasyOCR` paired with targeted Regular Expression (Regex) matching as a secondary safety net to catch leaked 12-digit or alphanumeric sequences that evade geometric object detection.
* **Secure Email 2FA:** Features a custom-built SMTP email verification loop, generating and validating session-based OTPs to authorize dashboard access.

## 🛠️ Tech Stack

* **Backend:** Python, Flask
* **Computer Vision:** Ultralytics YOLOv11, OpenCV, Slicing Aided Hyper Inference (SAHI)
* **OCR & Filtering:** EasyOCR, Python Regex (`re`)
* **Authentication:** `smtplib`, Flask-Session

## Team Project and My Contribution

Final year project built with Sooraj M P, Sreedevi K V, Nivedya S Dev.

I worked on the redaction part in Python. It takes each region detected by the YOLOv11 + SAHI model and applies an OpenCV Gaussian blur to it. A second pass uses EasyOCR and regex to find and blur Aadhaar and PAN numbers that the model misses.

Original repository: https://github.com/sooraj-droid/ai-pii-redaction-pipeline


## ⚙️ Local Setup for Development

1. Clone the repository:
   ```bash
   git clone [https://github.com/sooraj-droid/ai-pii-redaction-pipeline.git](https://github.com/sooraj-droid/ai-pii-redaction-pipeline.git)
   cd ai-pii-redaction-pipeline
2. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Place the trained YOLOv11 weights at `models/best.pt` (not included in this repository).

4. Create a `.env` file in the project folder for sending the OTP emails:
   ```
   SENDER_EMAIL=your_email@gmail.com
   EMAIL_APP_PASSWORD=your_gmail_app_password
   ```
5. Run the app and open http://localhost:5000:
   ```bash
   python app.py
   ```
