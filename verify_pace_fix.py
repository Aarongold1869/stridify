#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from decimal import Decimal
from runners.services.cadence import calculate_cadence, estimate_stride_from_height

# Test with easy pace: 360 seconds/km
pace_seconds_km = 360
height_inches = Decimal("69")

print("Easy Pace Test:")
print(f"  Pace: 360 seconds/km = 6:00/km")
print(f"  Height: 69 inches")
print()

# Calculate what it is in miles
pace_seconds_mile = Decimal(pace_seconds_km) * Decimal("1.60934")
print(f"  In miles: {pace_seconds_mile:.1f} seconds/mile")
mins_m = int(pace_seconds_mile // 60)
secs_m = int(pace_seconds_mile % 60)
print(f"           = {mins_m}:{secs_m:02d}/mile")
print()

# Get stride
stride = estimate_stride_from_height(height_inches)
print(f"  Stride (full gait): {stride} inches")

step = stride / Decimal("2")
print(f"  Step (single foot): {step} inches")
print()

# Calculate cadence with correct formula
# cadence = (INCHES_PER_MILE * SECONDS_PER_MINUTE / pace_seconds) / step_length
INCHES_PER_MILE = Decimal("63360")
SECONDS_PER_MINUTE = Decimal("60")

distance_per_minute = (INCHES_PER_MILE * SECONDS_PER_MINUTE / pace_seconds_mile)
print(f"  Distance per minute at this pace: {distance_per_minute:.1f} inches/min")
cadence = distance_per_minute / step
print(f"  Cadence: {cadence:.1f} SPM")
print()

print("This looks high. Let's check if the pace was intended in km or miles:")
print()

# If pace was entered as 9:39 per MILE in the form
print("If user entered 9:39/mile in the form:")
pace_miles = Decimal("579")  # 9*60 + 39
print(f"  That's {pace_miles} seconds/mile")
print(f"  Which should convert to: {pace_miles / Decimal('1.60934'):.1f} seconds/km = {int(pace_miles / Decimal('1.60934') // 60)}:{int(pace_miles / Decimal('1.60934') % 60):02d}/km")
