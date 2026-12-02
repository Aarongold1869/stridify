import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile

print('=== All Users and Their Pace Data ===\n')
for user in User.objects.all():
    print(f'User: {user.username}')
    try:
        profile = RunnerProfile.objects.get(user=user)
        print(f'  Pace Unit: {profile.pace_unit}')
        print(f'  Easy: {profile.pace_easy_seconds}s')
        print(f'  Tempo: {profile.pace_tempo_seconds}s')
        print(f'  Threshold: {profile.pace_threshold_seconds}s')
        print(f'  Interval: {profile.pace_interval_seconds}s')
        print(f'  Long: {profile.pace_long_seconds}s')
        print(f'  Race: {profile.pace_race_seconds}s')
    except RunnerProfile.DoesNotExist:
        print('  No profile')
    print()
