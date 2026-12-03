#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

print('='*70)
print('CURRENT DATABASE STATE')
print('='*70)
print(f'\nStored paces (database - seconds/km):')
print(f'  easy: {profile.pace_easy_seconds}s')
print(f'  tempo: {profile.pace_tempo_seconds}s')
print(f'  threshold: {profile.pace_threshold_seconds}s')
print(f'  interval: {profile.pace_interval_seconds}s')
print(f'  long: {profile.pace_long_seconds}s')
print(f'  race: {profile.pace_race_seconds}s')

print(f'\nPreferred unit: {profile.pace_unit}')

# Convert back to miles to show what user sees
print('\n' + '='*70)
print('CONVERTED TO MILES (What user entered):')
print('='*70)
KM_PER_MILE = 1.60934
for pace_name in ['easy', 'tempo', 'threshold', 'interval', 'long', 'race']:
    pace_km_sec = getattr(profile, f'pace_{pace_name}_seconds')
    pace_mile_sec = pace_km_sec * KM_PER_MILE
    mins = int(pace_mile_sec // 60)
    secs = int(pace_mile_sec % 60)
    print(f'  {pace_name:12}: {mins}:{secs:02d}/mile')

print('\n' + '='*70)
print('EXAMPLE - What should be stored:')
print('='*70)
print('\nUser entered (from image): 8:50 per mile (race pace)')
print(f'  In seconds: 8*60 + 50 = 530 seconds/mile')
print(f'  Convert to km: 530 / 1.60934 = 329.4 seconds/km')
print(f'  Should be in DB: 329 seconds/km')
print(f'  Actually in DB: {profile.pace_race_seconds} seconds/km')
print(f'  ERROR: Difference of {profile.pace_race_seconds - 329} seconds!')
