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

# Get a sample genre
user_tracks = Track.objects.filter(provider_mappings__user=user).distinct()
genres = set()
for track in user_tracks:
    for genre in track.genres.all():
        genres.add(genre)

sample_genre = list(genres)[0]
print(f"Testing with genre: {sample_genre.name}\n")

# Try to generate a playlist for interval + sample_genre
pace_seconds = profile.pace_interval_seconds  # 604
print(f"Pace: {pace_seconds}s/km (interval)")

result = resolve_runner_cadence(
    target_pace_seconds=pace_seconds,
    height_inches=float(profile.height_inches) if profile.height_inches else None,
)
target_bpm = calculate_target_bpm(result.cadence_spm, SyncRatio.ONE_TO_ONE)
print(f"Cadence: {result.cadence_spm} SPM")
print(f"Target BPM: {target_bpm}\n")

# Get tracks matching this genre
matching_tracks = Track.objects.filter(
    genres=sample_genre,
    provider_mappings__user=user,
).distinct()

print(f"Tracks in genre '{sample_genre.name}': {matching_tracks.count()}\n")

# Score and rank tracks
target_bpm_1_0 = calculate_target_bpm(result.cadence_spm, SyncRatio.ONE_TO_ONE)
target_bpm_2_0 = calculate_target_bpm(result.cadence_spm, SyncRatio.DOUBLE_TIME)
bpm_tolerance = target_bpm_1_0 * Decimal("0.05")

print(f"Target BPM (1.0): {target_bpm_1_0}")
print(f"Target BPM (2.0): {target_bpm_2_0}")
print(f"BPM tolerance: {bpm_tolerance}\n")

scored_tracks = []
for track in matching_tracks:
    if not track.bpm:
        print(f"  {track.title} - NO BPM")
        continue

    track_bpm = Decimal(str(track.bpm))
    bpm_diff_1_0 = abs(track_bpm - target_bpm_1_0)

    if bpm_diff_1_0 <= bpm_tolerance:
        sync_ratio = SyncRatio.ONE_TO_ONE
        score = 1.0 - float(bpm_diff_1_0 / target_bpm_1_0)
        print(f"  ✓ {track.title} - {track.bpm} BPM (diff: {bpm_diff_1_0}, score: {score:.3f})")
        scored_tracks.append({
            'track': track,
            'score': score,
            'sync_ratio': sync_ratio,
        })
    else:
        bpm_diff_2_0 = abs(track_bpm - target_bpm_2_0)
        if bpm_diff_2_0 <= bpm_tolerance:
            sync_ratio = SyncRatio.DOUBLE_TIME
            score = 0.6 - float(bpm_diff_2_0 / target_bpm_2_0) * 0.1
            print(f"  ~ {track.title} - {track.bpm} BPM (2.0 ratio, diff: {bpm_diff_2_0}, score: {score:.3f})")
            scored_tracks.append({
                'track': track,
                'score': score,
                'sync_ratio': sync_ratio,
            })

print(f"\nTotal matches: {len(scored_tracks)}")
