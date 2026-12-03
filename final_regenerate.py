#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from playlists.models import Playlist
from playlists.services.auto_generator import auto_generate_playlists

user = User.objects.get(username='aaron')

print("Deleting all playlists...")
old_count = Playlist.objects.filter(user=user).count()
Playlist.objects.filter(user=user).delete()
print(f"Deleted {old_count} playlists\n")

print("Regenerating with improved genre coverage...\n")
playlists = auto_generate_playlists(user)

print(f"Generated {len(playlists)} playlists total\n")

# Verify none are empty
empty_count = sum(1 for p in playlists if p.playlist_tracks.count() == 0)
print(f"Empty playlists: {empty_count}")
print(f"Playlists with tracks: {len(playlists) - empty_count}\n")

# Show by pace
by_pace = {}
for p in playlists:
    pace = p.target_pace_seconds
    if pace not in by_pace:
        by_pace[pace] = []
    by_pace[pace].append(p)

print("Playlists by pace:\n")
for pace in sorted(by_pace.keys()):
    mins, secs = pace // 60, pace % 60
    plist = by_pace[pace]
    print(f"  {mins}:{secs:02d}/km: {len(plist)} playlists")
    for p in plist[:2]:
        tracks = p.playlist_tracks.count()
        print(f"    - {p.name:50} ({tracks} tracks)")
    if len(plist) > 2:
        print(f"    ... +{len(plist)-2} more")

print(f"\nDone!")
