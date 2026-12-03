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
print("DETAILED AUTO_GENERATE_PLAYLISTS TRACE")
print("="*70)

# Step 1: Get user tracks
user_tracks = Track.objects.filter(
    provider_mappings__user=user
).distinct()
print(f"\n1. User tracks: {user_tracks.count()}")
if not user_tracks.exists():
    print("   ERROR: No user tracks!")
    exit(1)

# Step 2: Get genres
genres = set()
for track in user_tracks:
    track_genres = track.genres.all()
    for genre in track_genres:
        genres.add(genre)

print(f"2. Genres found: {len(genres)}")
if not genres:
    genres = {Genre.objects.first()} if Genre.objects.exists() else set()
    print(f"   (Using fallback, now: {len(genres)})")

if not genres:
    print("   ERROR: No genres!")
    exit(1)

# Step 3: Get pace options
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

print(f"3. Pace options: {len(pace_options)}")
if not pace_options:
    print("   ERROR: No paces set!")
    exit(1)

for name, sec, label in pace_options:
    print(f"     - {name}: {sec}s/km")

# Step 4: Test each combo
playlists_created = 0

print(f"\n4. Testing each pace x genre combination:\n")

for pace_name, pace_seconds, pace_label in pace_options:
    print(f"{pace_name} ({pace_seconds}s/km):")

    for genre in list(genres)[:3]:  # Test first 3 genres
        # Get tracks for this genre
        genre_tracks = Track.objects.filter(
            genres=genre,
            provider_mappings__user=user,
        ).distinct()

        # Include untagged if not enough
        if genre_tracks.count() < 10:
            untagged = Track.objects.filter(
                genres__isnull=True,
                provider_mappings__user=user,
            ).distinct()
            matching_tracks = genre_tracks | untagged
        else:
            matching_tracks = genre_tracks

        if not matching_tracks.exists():
            print(f"  {genre.name}: No matching tracks")
            continue

        # Calculate cadence
        try:
            result = resolve_runner_cadence(
                target_pace_seconds=pace_seconds,
                height_inches=float(profile.height_inches) if profile.height_inches else None,
            )
            target_bpm = calculate_target_bpm(result.cadence_spm, SyncRatio.ONE_TO_ONE)
        except Exception as e:
            print(f"  {genre.name}: ERROR calculating cadence: {e}")
            continue

        bpm_tolerance = target_bpm * Decimal("0.05")

        # Score tracks
        scored_tracks = []
        for track in matching_tracks:
            if not track.bpm:
                continue

            track_bpm = Decimal(str(track.bpm))
            bpm_diff_1_0 = abs(track_bpm - target_bpm)

            if bpm_diff_1_0 <= bpm_tolerance:
                scored_tracks.append(track)
            else:
                target_bpm_2_0 = calculate_target_bpm(result.cadence_spm, SyncRatio.DOUBLE_TIME)
                bpm_diff_2_0 = abs(track_bpm - target_bpm_2_0)
                if bpm_diff_2_0 <= bpm_tolerance:
                    scored_tracks.append(track)

        status = "OK" if scored_tracks else "NO"
        print(f"  [{status}] {genre.name:15} SPM:{result.cadence_spm:6.1f} BPM:{target_bpm:6.1f} Found:{len(scored_tracks)} tracks")

        if scored_tracks:
            playlists_created += 1

    print()

print(f"="*70)
print(f"TOTAL PLAYLISTS THAT WOULD BE CREATED: {playlists_created}")
print(f"="*70)
