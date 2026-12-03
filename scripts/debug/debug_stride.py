#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile
from runners.services.cadence import estimate_stride_from_height, calculate_cadence
from decimal import Decimal

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

print(f"Height: {profile.height_inches} inches")
print(f"Leg length: {profile.leg_length_inches} inches")
print(f"Measured step length: {profile.measured_step_length_inches} inches")

if profile.height_inches:
    stride = estimate_stride_from_height(Decimal(profile.height_inches))
    print(f"\nEstimated stride from height: {stride} inches")

    # Try calculate_cadence with easy pace
    pace_seconds_per_mile = Decimal(933) * Decimal("1.60934")  # convert from km to mile
    print(f"Easy pace in miles: {pace_seconds_per_mile}s/mile")

    cadence = calculate_cadence(int(pace_seconds_per_mile), stride)
    print(f"Calculated cadence: {cadence} SPM")

    # This is way too low. Let's check what the formula does
    print(f"\n--- Debug calculate_cadence formula ---")
    INCHES_PER_MILE = Decimal("63360")
    SECONDS_PER_MINUTE = Decimal("60")

    distance_per_minute = (
        INCHES_PER_MILE
        * SECONDS_PER_MINUTE
        / pace_seconds_per_mile
    )
    print(f"Distance per minute: {distance_per_minute} inches/min")
    print(f"Stride (step_length): {stride} inches")
    print(f"Steps per minute: {distance_per_minute / stride}")
