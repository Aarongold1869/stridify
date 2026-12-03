#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile
from playlists.models import Playlist, PlaylistTrack

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

print("=== PROFILE PACE GOALS ===")
print(f"Preferred unit: {profile.pace_unit}")
print(f"Stored in database (seconds/km):")
print(f"  easy: {profile.pace_easy_seconds}s")
print(f"  tempo: {profile.pace_tempo_seconds}s")
print(f"  threshold: {profile.pace_threshold_seconds}s")
print(f"  interval: {profile.pace_interval_seconds}s")
print(f"  long: {profile.pace_long_seconds}s")
print(f"  race: {profile.pace_race_seconds}s")

print("\n=== GENERATED PLAYLISTS ===")
playlists = Playlist.objects.filter(user=user)
print(f"Total playlists: {playlists.count()}\n")

for playlist in playlists[:3]:
    track_count = playlist.playlist_tracks.count()
    mins = playlist.target_pace_seconds // 60
    secs = playlist.target_pace_seconds % 60
    print(f"Playlist: {playlist.name}")
    print(f"  Target pace: {mins}:{secs:02d}/km")
    print(f"  Target BPM: {playlist.target_bpm}")
    print(f"  Tracks: {track_count}")
    print()
