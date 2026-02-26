import streamlit as st
import pyotp
import time
from database import create_tables, connect_db
from auth import hash_password, verify_password, generate_otp, verify_otp
from email_utils import send_alert_email
from datetime import datetime

create_tables()

st.title("🎓 University ERP System - Secure MFA Login")

menu = ["Login", "Register"]
choice = st.sidebar.selectbox("Menu", menu)

# ================= REGISTER =================
if choice == "Register":
    st.subheader("Create Account")

    name = st.text_input("Full Name")
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")
    role = st.selectbox("Role", ["Student", "Faculty", "Admin"])

    if st.button("Register"):
        conn = connect_db()
        cursor = conn.cursor()

        secret = pyotp.random_base32()
        hashed = hash_password(password)

        try:
            cursor.execute("""
            INSERT INTO users (name, email, password_hash, role)
            VALUES (?, ?, ?, ?)
            """, (name, email, hashed, role))
            conn.commit()
            st.success("Account Created Successfully!")
        except:
            st.error("Email already exists")

        conn.close()

# ================= LOGIN =================
elif choice == "Login":
    st.subheader("Login")

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cursor.fetchone()

        if user:
            user_id, name, email_db, pass_hash, role, failed, locked = user

            # 🚫 If account already locked
            if locked == 1:
                st.error("Account is locked. Check your email.")
                
                cursor.execute("""
                INSERT INTO login_logs (email, timestamp, status)
                VALUES (?, ?, ?)
                """, (email, str(datetime.now()), "Account Locked"))
                conn.commit()

            # 🔐 If password correct
            elif verify_password(password, pass_hash):

                # Reset failed attempts
                cursor.execute("""
                UPDATE users SET failed_attempts=0 WHERE email=?
                """, (email,))
                conn.commit()

                # Generate OTP (30 sec expiry)
                secret = pyotp.random_base32()
                otp = generate_otp(secret)

                # Store secret & time in session
                st.session_state["otp_secret"] = secret
                st.session_state["otp_time"] = time.time()
                st.session_state["email"] = email

                st.success(f"OTP Sent! (Demo OTP: {otp}) Valid for 30 seconds")

                cursor.execute("""
                INSERT INTO login_logs (email, timestamp, status)
                VALUES (?, ?, ?)
                """, (email, str(datetime.now()), "Password Correct - OTP Sent"))
                conn.commit()

            # ❌ Wrong password
            else:
                failed += 1

                if failed >= 3:
                    # Lock account
                    cursor.execute("""
                    UPDATE users SET is_locked=1, failed_attempts=?
                    WHERE email=?
                    """, (failed, email))
                    conn.commit()

                    send_alert_email(email)

                    st.error("Account Locked after 3 failed attempts!")

                    cursor.execute("""
                    INSERT INTO login_logs (email, timestamp, status)
                    VALUES (?, ?, ?)
                    """, (email, str(datetime.now()), "Account Locked - 3 Failed Attempts"))
                    conn.commit()

                else:
                    cursor.execute("""
                    UPDATE users SET failed_attempts=?
                    WHERE email=?
                    """, (failed, email))
                    conn.commit()

                    st.error(f"Wrong Password! Attempts left: {3 - failed}")

                    cursor.execute("""
                    INSERT INTO login_logs (email, timestamp, status)
                    VALUES (?, ?, ?)
                    """, (email, str(datetime.now()), "Wrong Password"))
                    conn.commit()

        else:
            st.error("User not found")

            cursor.execute("""
            INSERT INTO login_logs (email, timestamp, status)
            VALUES (?, ?, ?)
            """, (email, str(datetime.now()), "User Not Found"))
            conn.commit()

        conn.close()

    # ================= OTP VERIFICATION =================

    if "otp_secret" in st.session_state:
        otp_input = st.text_input("Enter OTP")

        if st.button("Verify OTP"):

            # Check 30-second expiry
            if time.time() - st.session_state["otp_time"] > 30:
                st.error("OTP Expired! Please login again.")

                conn = connect_db()
                cursor = conn.cursor()
                cursor.execute("""
                INSERT INTO login_logs (email, timestamp, status)
                VALUES (?, ?, ?)
                """, (st.session_state["email"], str(datetime.now()), "OTP Expired"))
                conn.commit()
                conn.close()

            elif verify_otp(st.session_state["otp_secret"], otp_input):

                st.success("Login Successful 🎉")

                conn = connect_db()
                cursor = conn.cursor()
                cursor.execute("""
                INSERT INTO login_logs (email, timestamp, status)
                VALUES (?, ?, ?)
                """, (st.session_state["email"], str(datetime.now()), "Login Success"))
                conn.commit()
                conn.close()

                # Clear session
                del st.session_state["otp_secret"]
                del st.session_state["otp_time"]

            else:
                st.error("Invalid OTP")

                conn = connect_db()
                cursor = conn.cursor()
                cursor.execute("""
                INSERT INTO login_logs (email, timestamp, status)
                VALUES (?, ?, ?)
                """, (st.session_state["email"], str(datetime.now()), "Invalid OTP"))
                conn.commit()
                conn.close()