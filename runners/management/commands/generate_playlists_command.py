#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from playlists.services.auto_generator import auto_generate_playlists
from runners.models import SpotifyAuth
from music.models import Track

# Get the user with Spotify auth
auth = SpotifyAuth.objects.first()
if not auth:
    print("No user with Spotify auth found")
    exit(1)

user = auth.user
print(f"Generating playlists for: {user.username}")

# First, associate existing tracks with this user
from music.models import TrackProviderMapping
track_mappings = TrackProviderMapping.objects.filter(provider='spotify', user__isnull=True)
count = 0
for mapping in track_mappings:
    mapping.user = user
    mapping.save()
    count += 1

if count > 0:
    print(f"Associated {count} existing tracks with user")

# Generate playlists
print("\nGenerating playlists...")
playlists = auto_generate_playlists(user)
print(f"Generated {len(playlists)} playlists!")

# Show summary
for playlist in playlists[:5]:
    print(f"  - {playlist.name}")
    print(f"    Tracks: {playlist.playlist_tracks.count()}, Duration: {playlist.duration_minutes}min")

if len(playlists) > 5:
    print(f"  ... and {len(playlists) - 5} more")
