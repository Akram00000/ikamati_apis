import os
from cryptography.fernet import Fernet


key = os.getenv('ENCRYPTION_KEY')
fernet = Fernet(key)

# Encrypt passwords
passwords = {
    "password1": fernet.encrypt("password1".encode()).decode(),
    "password2": fernet.encrypt("password2".encode()).decode(),
    "password3": fernet.encrypt("password3".encode()).decode(),
    "password4": fernet.encrypt("password4".encode()).decode(),
}

print(passwords)
