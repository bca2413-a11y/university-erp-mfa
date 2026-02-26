import bcrypt
import pyotp
import time
from database import connect_db

# Hash Password
def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())

# Verify Password
def verify_password(password, hashed):
    return bcrypt.checkpw(password.encode(), hashed)

# Generate OTP (30 sec expiry)
def generate_otp(secret):
    totp = pyotp.TOTP(secret, interval=30)
    return totp.now()

def verify_otp(secret, otp):
    totp = pyotp.TOTP(secret, interval=30)
    return totp.verify(otp)