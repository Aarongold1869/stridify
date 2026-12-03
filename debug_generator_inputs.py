#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile
from music.models import Track, Genre

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

print("Profile data:")
print(f"  pace_easy_seconds: {profile.pace_easy_seconds}")
print(f"  pace_tempo_seconds: {profile.pace_tempo_seconds}")
print(f"  pace_threshold_seconds: {profile.pace_threshold_seconds}")
print(f"  pace_interval_seconds: {profile.pace_interval_seconds}")
print(f"  pace_long_seconds: {profile.pace_long_seconds}")
print(f"  pace_race_seconds: {profile.pace_race_seconds}")

# Check if pace_options would be populated
pace_options = []
if profile.pace_easy_seconds:
    pace_options.append(('easy', profile.pace_easy_seconds, 'easy run'))
if profile.pace_tempo_seconds:
    pace_options.append(('tempo', profile.pace_tempo_seconds, 'tempo'))
if profile.pace_threshold_seconds:
    pace_options.append(('threshold', profile.pace_threshold_seconds, 'threshold'))
if profile.pace_interval_seconds:
    pace_options.append(('interval', profile.pace_interval_seconds, 'intervals'))
if profile.pace_long_seconds:
    pace_options.append(('long', profile.pace_long_seconds, 'long run'))
if profile.pace_race_seconds:
    pace_options.append(('race', profile.pace_race_seconds, 'race'))

print(f"\nPace options: {len(pace_options)}")

# Check genres
user_tracks = Track.objects.filter(
    provider_mappings__user=user
).distinct()

print(f"User tracks: {user_tracks.count()}")

genres = set()
for track in user_tracks:
    track_genres = track.genres.all()
    for genre in track_genres:
        genres.add(genre)

print(f"Genres: {len(genres)}")
if genres:
    for g in list(genres)[:5]:
        print(f"  - {g.name}")
