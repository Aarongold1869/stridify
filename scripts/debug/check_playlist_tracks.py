#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from music.models import Track
from playlists.models import PlaylistTrack
from decimal import Decimal

user = User.objects.get(username='aaron')

# Get all playlists for this user
from playlists.models import Playlist
playlists = Playlist.objects.filter(user=user)

print("="*70)
print("PLAYLIST TRACKS")
print("="*70)

track_ids = set()
for playlist in playlists:
    tracks = playlist.playlist_tracks.all()
    if tracks.exists():
        print(f"\n{playlist.name}:")
        for pt in tracks:
            print(f"  - {pt.track.title} ({pt.track.bpm} BPM)")
            track_ids.add(pt.track.id)

print("\n" + "="*70)
print(f"UNIQUE TRACKS USED: {len(track_ids)}")
print("="*70)

# Check library's 160 BPM tracks
print("\nAll 160 BPM tracks in library:")
tracks_160 = Track.objects.filter(
    provider_mappings__user=user,
    bpm=Decimal("160.00")
).distinct()

for track in tracks_160:
    genres = [g.name for g in track.genres.all()]
    print(f"  - {track.title} | {', '.join(genres) if genres else 'No genres'}")

print(f"\nTotal 160 BPM tracks: {tracks_160.count()}")

# Check BPM distribution
print("\n" + "="*70)
print("BPM DISTRIBUTION IN LIBRARY")
print("="*70)

all_tracks = Track.objects.filter(provider_mappings__user=user).distinct()
bpm_counts = {}
for track in all_tracks:
    if track.bpm:
        bpm = float(track.bpm)
        if bpm not in bpm_counts:
            bpm_counts[bpm] = 0
        bpm_counts[bpm] += 1

for bpm in sorted(bpm_counts.keys()):
    print(f"  {bpm:6.2f} BPM: {bpm_counts[bpm]:3d} tracks")
