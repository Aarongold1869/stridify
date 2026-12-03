#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile
from music.models import Track, Genre
from runners.services.cadence import resolve_runner_cadence
from music.services.tempo import calculate_target_bpm
from music.choices import SyncRatio
from decimal import Decimal

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

print("="*70)
print("AUTO_GENERATE_PLAYLISTS DEBUG")
print("="*70)

# Step 1: Check profile exists
print(f"\n1. Profile exists: {profile is not None}")

# Step 2: Check user tracks
user_tracks = Track.objects.filter(
    provider_mappings__user=user
).distinct()
print(f"2. User tracks: {user_tracks.count()}")

# Step 3: Check genres
genres = set()
for track in user_tracks:
    track_genres = track.genres.all()
    for genre in track_genres:
        genres.add(genre)

print(f"3. Genres found: {len(genres)}")
if genres:
    for g in list(genres)[:5]:
        print(f"     - {g.name}")

# Step 4: Check pace_options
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

print(f"4. Pace options: {len(pace_options)}")

# Step 5: Try one combo (easy + first genre)
if pace_options and genres:
    pace_name, pace_seconds, pace_label = pace_options[0]
    genre = list(genres)[0]

    print(f"\n5. Testing: {pace_name} pace ({pace_seconds}s/km) + {genre.name} genre")

    # Get tracks for this genre
    genre_tracks = Track.objects.filter(
        genres=genre,
        provider_mappings__user=user,
    ).distinct()
    print(f"   Tracks in genre: {genre_tracks.count()}")

    # Calculate cadence
    result = resolve_runner_cadence(
        target_pace_seconds=pace_seconds,
        height_inches=float(profile.height_inches) if profile.height_inches else None,
    )
    target_bpm = calculate_target_bpm(result.cadence_spm, SyncRatio.ONE_TO_ONE)

    print(f"   Cadence: {result.cadence_spm} SPM")
    print(f"   Target BPM: {target_bpm}")

    # Check BPM matching
    bpm_tolerance = target_bpm * Decimal("0.05")
    print(f"   Tolerance: ±{bpm_tolerance}")

    scored = 0
    for track in genre_tracks:
        if not track.bpm:
            continue
        track_bpm = Decimal(str(track.bpm))
        if abs(track_bpm - target_bpm) <= bpm_tolerance:
            scored += 1

    print(f"   Tracks matching BPM: {scored}")
