#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile
from runners.services.cadence import resolve_runner_cadence

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

# Test all paces
paces = [
    ('easy', profile.pace_easy_seconds),
    ('tempo', profile.pace_tempo_seconds),
    ('threshold', profile.pace_threshold_seconds),
    ('interval', profile.pace_interval_seconds),
    ('long', profile.pace_long_seconds),
    ('race', profile.pace_race_seconds),
]

print("Testing cadence calculation with stride fix:\n")
for name, pace_seconds in paces:
    result = resolve_runner_cadence(
        target_pace_seconds=pace_seconds,
        height_inches=float(profile.height_inches) if profile.height_inches else None,
    )
    print(f"{name:12} {pace_seconds:5}s/km -> {result.cadence_spm:6.1f} SPM")

print("\nExpected range: 160-180 SPM for normal running")
