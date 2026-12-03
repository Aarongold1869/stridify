#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile
from playlists.models import Playlist

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

print("Clearing all pace data for fresh entry...\n")

# Clear paces
profile.pace_easy_seconds = None
profile.pace_tempo_seconds = None
profile.pace_threshold_seconds = None
profile.pace_interval_seconds = None
profile.pace_long_seconds = None
profile.pace_race_seconds = None
profile.target_pace_seconds = None

profile.save()

print("Paces cleared! Go to /profile/ and re-enter your paces.")
print("\nThe form is now fixed:")
print("  - Select your preferred unit (miles or km)")
print("  - Use the MM:SS dropdowns to enter your pace")
print("  - Values will be stored correctly in seconds/km")
print("\nExample:")
print("  Select: miles")
print("  Easy pace: 9 minutes : 00 seconds")
print("  This will store correctly as: 337 seconds/km (5:37/km)")

# Also delete playlists since they can't be regenerated without paces
old_count = Playlist.objects.filter(user=user).count()
Playlist.objects.filter(user=user).delete()
print(f"\nAlso deleted {old_count} playlists to regenerate after you re-enter paces.")
