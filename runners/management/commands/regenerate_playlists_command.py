#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from playlists.models import Playlist
from playlists.services.auto_generator import auto_generate_playlists

user = User.objects.get(username='aaron')

# Delete old playlists
old_count = Playlist.objects.filter(user=user).count()
Playlist.objects.filter(user=user).delete()
print(f"Deleted {old_count} old playlists\n")

# Regenerate playlists (only those with matching tracks)
print("Regenerating playlists (only creating those with matching songs)...\n")
playlists = auto_generate_playlists(user)

print(f"Generated {len(playlists)} playlists:\n")

# Group by pace and show results
by_pace = {}
for p in playlists:
    pace_key = p.target_pace_seconds
    if pace_key not in by_pace:
        by_pace[pace_key] = []
    by_pace[pace_key].append(p)

for pace_key in sorted(by_pace.keys()):
    pace_list = by_pace[pace_key]
    mins = pace_key // 60
    secs = pace_key % 60
    print(f"{mins}:{secs:02d}/km: {len(pace_list)} playlists")
    for p in pace_list[:2]:
        tracks = p.playlist_tracks.count()
        print(f"  - {p.name} ({tracks} tracks)")
