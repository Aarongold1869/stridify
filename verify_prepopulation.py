#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile
from decimal import Decimal

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

print("="*70)
print("CORRECTED FORM DISPLAY VALUES")
print("="*70)

KM_PER_MILE = Decimal("1.60934")

pace_fields = {
    'easy': profile.pace_easy_seconds,
    'tempo': profile.pace_tempo_seconds,
    'threshold': profile.pace_threshold_seconds,
    'interval': profile.pace_interval_seconds,
    'long': profile.pace_long_seconds,
    'race': profile.pace_race_seconds,
}

for pace_type, pace_seconds in pace_fields.items():
    if pace_seconds:
        # CORRECTED logic (multiply, not divide)
        display_seconds = pace_seconds
        if profile.pace_unit == 'miles':
            display_seconds = round(pace_seconds * KM_PER_MILE)

        minutes = display_seconds // 60
        seconds = display_seconds % 60

        rounded_seconds = round(seconds / 5) * 5
        if rounded_seconds >= 60:
            minutes += 1
            rounded_seconds = 0

        print(f"\n{pace_type}:")
        print(f"  Stored: {pace_seconds}s/km")
        print(f"  Display: {display_seconds}s/mile = {minutes}:{int(seconds):02d}/mile")
        print(f"  Dropdown values: {minutes} min : {int(rounded_seconds):02d} sec")
