#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from runners.models import RunnerProfile
from music.models import Track, Genre

user = User.objects.get(username='aaron')
profile = RunnerProfile.objects.get(user=user)

print(f"User: {user.username}")
print(f"Pace unit: {profile.pace_unit}")
print()

# Check if we can get genres
user_tracks = Track.objects.filter(
    provider_mappings__user=user
).distinct()

print(f"User tracks: {user_tracks.count()}")

genres = set()
for track in user_tracks:
    track_genres = track.genres.all()
    for genre in track_genres:
        genres.add(genre)

print(f"Genres: {len(genres)}")
if not genres:
    print("  NO GENRES FOUND!")
    # Check if there's a default
    if Genre.objects.exists():
        default_genre = Genre.objects.first()
        print(f"  Default genre available: {default_genre.name}")
else:
    for g in genres:
        print(f"  - {g.name}")

# Try to generate
print("\nTrying to generate playlists...")
try:
    from playlists.services.auto_generator import auto_generate_playlists
    playlists = auto_generate_playlists(user)
    print(f"Generated: {len(playlists)}")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
