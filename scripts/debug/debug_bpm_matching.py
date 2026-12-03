#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile
from music.models import Track
from runners.services.cadence import resolve_runner_cadence
from music.services.tempo import calculate_target_bpm
from music.choices import SyncRatio
from decimal import Decimal

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

# Get all track BPMs
all_tracks = Track.objects.filter(provider_mappings__user=user).distinct()
bpms = sorted(set([t.bpm for t in all_tracks if t.bpm]))

print("Available BPMs in library:")
print(f"  {bpms}\n")

# Test each pace
paces = [
    ('easy', profile.pace_easy_seconds),
    ('tempo', profile.pace_tempo_seconds),
    ('threshold', profile.pace_threshold_seconds),
    ('interval', profile.pace_interval_seconds),
    ('long', profile.pace_long_seconds),
    ('race', profile.pace_race_seconds),
]

print("Target BPMs by pace:\n")
for name, pace_seconds in paces:
    result = resolve_runner_cadence(
        target_pace_seconds=pace_seconds,
        height_inches=float(profile.height_inches) if profile.height_inches else None,
    )
    target_bpm = calculate_target_bpm(result.cadence_spm, SyncRatio.ONE_TO_ONE)
    target_bpm_2_0 = calculate_target_bpm(result.cadence_spm, SyncRatio.DOUBLE_TIME)
    bpm_tolerance = target_bpm * Decimal("0.05")

    print(f"{name:12} target: {target_bpm:6.1f} (±{bpm_tolerance:.1f})")
    print(f"             range: {target_bpm - bpm_tolerance:.1f} - {target_bpm + bpm_tolerance:.1f}")
    print(f"             2.0x:  {target_bpm_2_0:6.1f} (±{bpm_tolerance:.1f})")
    print(f"             2.0x range: {target_bpm_2_0 - bpm_tolerance:.1f} - {target_bpm_2_0 + bpm_tolerance:.1f}")

    # Check which library BPMs match
    matching = []
    for bpm in bpms:
        bpm_dec = Decimal(str(bpm))
        if abs(bpm_dec - target_bpm) <= bpm_tolerance:
            matching.append(f"{bpm}(1.0x)")
        elif abs(bpm_dec - target_bpm_2_0) <= bpm_tolerance:
            matching.append(f"{bpm}(2.0x)")

    if matching:
        print(f"             matches: {matching}\n")
    else:
        print(f"             matches: NONE\n")
