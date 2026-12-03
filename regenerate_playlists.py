#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from playlists.models import Playlist
from playlists.services.auto_generator import auto_generate_playlists

# Get user
user = User.objects.get(username='aaron')

# Delete old playlists
old_count = Playlist.objects.filter(user=user).count()
Playlist.objects.filter(user=user).delete()
print(f"Deleted {old_count} old playlists")

# Regenerate playlists
playlists = auto_generate_playlists(user)
print(f"\nGenerated {len(playlists)} new playlists with correct units!")

# Show sample playlists
print("\nSample playlists:")
for playlist in playlists[:6]:
    print(f"  - {playlist.name}")
    print(f"    Tracks: {playlist.playlist_tracks.count()}")
