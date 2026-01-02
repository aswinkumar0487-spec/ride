import os
import sys
import django

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rides.settings')
django.setup()

from django.contrib.auth import get_user_model

def setup_admin():
    User = get_user_model()
    email = 'admin@gmail.com'
    username = 'admin'
    password = 'password123'

    user = User.objects.filter(email=email).first()
    if not user:
        user = User.objects.filter(username=username).first()

    if user:
        print(f"Update: User '{user.username}' found.")
        user.is_staff = True
        user.is_superuser = True
        user.email = email 
        user.save()
        print(f"Success: '{user.username}' is now a superuser with full access.")
    else:
        print(f"Create: User '{username}' not found. Creating new superuser...")
        try:
            user = User.objects.create_superuser(username=username, email=email, password=password)
            print(f"Success: Superuser '{username}' created.")
            print(f"Email: {email}")
            print(f"Password: {password}")
        except Exception as e:
            print(f"Error creating user: {e}")

if __name__ == '__main__':
    setup_admin()
