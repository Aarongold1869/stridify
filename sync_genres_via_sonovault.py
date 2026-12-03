#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from music.models import Track, Genre
from music.services.sonovault_service import SonoVaultService
from django.contrib.auth.models import User

user = User.objects.get(username='aaron')

# Get tracks without genres that have ISRC codes
tracks_to_enrich = Track.objects.filter(
    provider_mappings__user=user,
    genres__isnull=True,
    isrc__isnull=False,
).exclude(isrc='').distinct()

print(f"Found {tracks_to_enrich.count()} tracks without genres but with ISRC codes")

enriched = 0
failed = 0
genres_found = {}

for i, track in enumerate(tracks_to_enrich[:50], 1):  # Limit to 50 for now
    result = SonoVaultService.get_track_by_isrc(track.isrc)

    if result and result.get('genres'):
        genres_list = result['genres']
        print(f"{i:3}. {track.title:40} -> {', '.join(genres_list)}")

        # Ensure genres exist in DB
        for genre_name in genres_list:
            if genre_name not in genres_found:
                genre_obj, _ = Genre.objects.get_or_create(name=genre_name)
                genres_found[genre_name] = genre_obj
            track.genres.add(genres_found[genre_name])

        enriched += 1
    else:
        failed += 1
        if i <= 5:  # Show first few failures
            print(f"{i:3}. {track.title:40} -> NO GENRE")

print(f"\nSummary:")
print(f"  Enriched: {enriched}")
print(f"  Failed: {failed}")
print(f"  Genres created: {len(genres_found)}")

# Check total coverage
all_user_tracks = Track.objects.filter(provider_mappings__user=user).distinct()
tracks_with_genres = Track.objects.filter(
    provider_mappings__user=user,
    genres__isnull=False,
).distinct().count()

print(f"\nGenre coverage: {tracks_with_genres}/{all_user_tracks.count()} tracks")
