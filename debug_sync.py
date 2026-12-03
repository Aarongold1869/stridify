#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile, SpotifyAuth
from music.models import Track, Genre, TrackProviderMapping
from playlists.models import Playlist

# Get the authenticated user (testrunner or whoever just connected)
users_with_spotify = SpotifyAuth.objects.all()
print(f"Users with Spotify auth: {users_with_spotify.count()}")

for auth in users_with_spotify:
    user = auth.user
    print(f"\n=== User: {user.username} ===")

    # Check profile
    try:
        profile = RunnerProfile.objects.get(user=user)
        paces = [
            ('easy', profile.pace_easy_seconds),
            ('tempo', profile.pace_tempo_seconds),
            ('threshold', profile.pace_threshold_seconds),
            ('interval', profile.pace_interval_seconds),
            ('long', profile.pace_long_seconds),
            ('race', profile.pace_race_seconds),
        ]
        paces_set = sum(1 for _, p in paces if p)
        print(f"Profile paces set: {paces_set}/6")
        for pace_name, pace_val in paces:
            if pace_val:
                mins = pace_val // 60
                secs = pace_val % 60
                print(f"  - {pace_name}: {mins}:{secs:02d}/km")
    except RunnerProfile.DoesNotExist:
        print("No profile found!")
        continue

    # Check synced tracks via TrackProviderMapping
    track_mappings = TrackProviderMapping.objects.filter(provider='spotify', user=user)
    synced_tracks = Track.objects.filter(provider_mappings__user=user).distinct()
    print(f"Synced tracks: {synced_tracks.count()}")

    # Check genres
    genres_in_tracks = set()
    for track in synced_tracks:
        for genre in track.genres.all():
            genres_in_tracks.add(genre.name)

    print(f"Genres found: {len(genres_in_tracks)}")
    if genres_in_tracks:
        print(f"  Genres: {', '.join(sorted(genres_in_tracks)[:10])}")
    else:
        print("  NO GENRES FOUND IN LIBRARY!")

    # Check if any tracks have BPM
    tracks_with_bpm = synced_tracks.filter(bpm__isnull=False).count()
    print(f"Tracks with BPM: {tracks_with_bpm}/{synced_tracks.count()}")

    # Check generated playlists
    playlists = Playlist.objects.filter(user=user)
    print(f"Generated playlists: {playlists.count()}")

    # Show sample tracks
    if synced_tracks.count() > 0:
        print("\nSample tracks:")
        for track in synced_tracks[:3]:
            genres = ', '.join([g.name for g in track.genres.all()]) or "NO GENRE"
            print(f"  - {track.title} by {track.artist} (BPM: {track.bpm}) - Genres: {genres}")
