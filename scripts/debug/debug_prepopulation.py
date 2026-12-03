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
print("CURRENT DATABASE STATE")
print("="*70)
print(f"\nStored paces (seconds/km):")
print(f"  easy:      {profile.pace_easy_seconds}")
print(f"  tempo:     {profile.pace_tempo_seconds}")
print(f"  threshold: {profile.pace_threshold_seconds}")
print(f"  interval:  {profile.pace_interval_seconds}")
print(f"  long:      {profile.pace_long_seconds}")
print(f"  race:      {profile.pace_race_seconds}")

print(f"\nPreferred unit: {profile.pace_unit}")

print("\n" + "="*70)
print("WHAT THE FORM WILL DISPLAY (prepopulation)")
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
        # This is the logic from views.py lines 267-284
        display_seconds = pace_seconds
        if profile.pace_unit == 'miles':
            display_seconds = round(pace_seconds / KM_PER_MILE)

        minutes = display_seconds // 60
        seconds = display_seconds % 60

        # Round seconds to nearest 5-second interval for dropdown matching
        rounded_seconds = round(seconds / 5) * 5
        if rounded_seconds >= 60:
            minutes += 1
            rounded_seconds = 0

        print(f"\n{pace_type}:")
        print(f"  Stored (km): {pace_seconds} seconds")
        print(f"  Display value: {display_seconds} seconds")
        print(f"  As MM:SS: {minutes}:{seconds:02d}")
        print(f"  Rounded for dropdown: {minutes}:{int(rounded_seconds):02d}")
    else:
        print(f"\n{pace_type}: NOT SET")
