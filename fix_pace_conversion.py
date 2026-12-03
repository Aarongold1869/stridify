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
print("FIXING PACE CONVERSION ERROR")
print("="*70)
print("\nBefore fix (wrong conversion):")
print(f"  easy:      {profile.pace_easy_seconds}s/km")
print(f"  tempo:     {profile.pace_tempo_seconds}s/km")
print(f"  threshold: {profile.pace_threshold_seconds}s/km")
print(f"  interval:  {profile.pace_interval_seconds}s/km")
print(f"  long:      {profile.pace_long_seconds}s/km")
print(f"  race:      {profile.pace_race_seconds}s/km")

# Fix by dividing by (1.60934^2) since wrong formula multiplied
KM_PER_MILE_SQ = Decimal("2.5899")  # 1.60934^2

for pace_name in ['easy', 'tempo', 'threshold', 'interval', 'long', 'race']:
    wrong_value = getattr(profile, f'pace_{pace_name}_seconds')
    if wrong_value:
        correct_value = int(wrong_value / KM_PER_MILE_SQ)
        setattr(profile, f'pace_{pace_name}_seconds', correct_value)

profile.save()

print("\nAfter fix (correct conversion):")
print(f"  easy:      {profile.pace_easy_seconds}s/km")
print(f"  tempo:     {profile.pace_tempo_seconds}s/km")
print(f"  threshold: {profile.pace_threshold_seconds}s/km")
print(f"  interval:  {profile.pace_interval_seconds}s/km")
print(f"  long:      {profile.pace_long_seconds}s/km")
print(f"  race:      {profile.pace_race_seconds}s/km")

print("\nConverted back to miles (display):")
KM_PER_MILE = 1.60934
for pace_name in ['easy', 'tempo', 'threshold', 'interval', 'long', 'race']:
    pace_km_sec = getattr(profile, f'pace_{pace_name}_seconds')
    if pace_km_sec:
        pace_mile_sec = pace_km_sec * KM_PER_MILE
        mins = int(pace_mile_sec // 60)
        secs = int(pace_mile_sec % 60)
        print(f"  {pace_name:12}: {mins}:{secs:02d}/mile")
