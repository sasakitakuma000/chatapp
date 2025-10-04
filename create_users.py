import os
import random

import django
from dateutil import tz
from faker import Faker

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "chat_app.settings")
django.setup()

from main.models import Talk, User

fakegen = Faker(["ja_JP"])

def create_users(n):
    
    users = [
        User(username=fakegen.user_name(), email=fakegen.ascii_safe_email())
        for _ in range(n)
    ]

    User.objects.bulk_create(users, ignore_conflicts=True)

    my_id = User.objects.get(users, ignore_conflicts=True)

    User_ids = User

if __name__ == "__main__":
    print("creating users ... ", end="")
    create_users(1000)
    print("done")