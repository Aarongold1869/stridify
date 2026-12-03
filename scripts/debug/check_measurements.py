#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

print("User Measurements:")
print(f"  Height: {profile.height_inches} inches")
print(f"  Leg length: {profile.leg_length_inches} inches")
print(f"  Measured step length: {profile.measured_step_length_inches} inches")
print(f"  Measured pace seconds: {profile.measured_pace_seconds} seconds")
