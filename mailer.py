import smtplib
import os
import socket
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

# --- CONFIGURATION ---
SENDER_EMAIL = "jinaljayswal282@gmail.com" 
# CRITICAL: Replace the string below with your 16-character Google App Password (no spaces)
APP_PASSWORD = "your-16-char-app-password-here" 
RESUME_PATH = "resume.pdf" # Make sure this file exists in this exact folder!

def send_job_applications():
    # Check if email list file exists
    if not os.path.exists("recruiter_emails.txt"):
        print("Error: recruiter_emails.txt not found. Run the scraper first.")
        return

    # Read target email addresses
    with open("recruiter_emails.txt", "r") as f:
        recipients = [line.strip() for line in f if line.strip()]

    if not recipients:
        print("No emails found inside recruiter_emails.txt to send to.")
        return

    print(f"Preparing to send applications to {len(recipients)} recruiters...")

    try:
        # Establish a secure connection with Gmail's SMTP Server 
        # Forcing IPv4 prevents classic WinError 10060 timeout loops caused by IPv6 routing quirks
        print("[*] Resolving smtp.gmail.com IPv4 address...")
        try:
            ipv4_address = socket.getaddrinfo("smtp.gmail.com", 587, socket.AF_INET)[0][4][0]
            print(f"[*] Connecting to Gmail SMTP server IPv4 [{ipv4_address}] via Port 587...")
            server = smtplib.SMTP(ipv4_address, 587, timeout=20)
        except Exception as dns_err:
            print("[!] IPv4 force failed or timed out. Attempting standard connection fallback...")
            server = smtplib.SMTP("smtp.gmail.com", 587, timeout=20)

        server.starttls()  # Secure the connection upgrade
        server.login(SENDER_EMAIL, APP_PASSWORD)
        print("[✔] Authentication successful! Sending emails...")

        for recipient in recipients:
            try:
                # Create container email message
                msg = MIMEMultipart()
                msg["From"] = SENDER_EMAIL
                msg["To"] = recipient
                msg["Subject"] = "Application for Java Developer (Contract) Role"

                # Formal message body
                body = """Dear Recruiter,

I hope this email finds you well. 

I am writing to express my strong interest in the Contract Java Developer position you posted recently on LinkedIn. With solid foundational experience in Java development, object-oriented design, and database workflows, I am confident in my ability to hit the ground running and add immediate value to your project.

Please find attached my resume detailing my technical qualifications and academic projects. I look forward to the possibility of discussing how my skills align with your current project requirements.

Thank you for your time and consideration.

Best regards,
Jinal Jayswal
Engineering Student
"""
                msg.attach(MIMEText(body, "plain"))

                # Handle the PDF Attachment
                try:
                    with open(RESUME_PATH, "rb") as attachment:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(attachment.read())
                    
                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f"attachment; filename={os.path.basename(RESUME_PATH)}",
                    )
                    msg.attach(part)
                except Exception as attachment_err:
                    print(f"[❌] Failed to attach resume. Skipping {recipient}. Error: {attachment_err}")
                    continue

                # Send Email
                server.sendmail(SENDER_EMAIL, recipient, msg.as_string())
                print(f"[✔] Successfully sent application to: {recipient}")
                
            except Exception as single_mail_err:
                print(f"[❌] Could not send to {recipient}: {single_mail_err}")
                continue # Keeps the loop running even if one email in the list fails

        server.quit()
        print("\n[✔] All applications processed successfully!")

    except Exception as e:
        print(f"\n[❌] An error occurred while connecting to the mail server: {e}")
        print("Tip: Double-check that your Google App Password is correct and contains no spaces.")

if __name__ == "__main__":
    send_job_applications()