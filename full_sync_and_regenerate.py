#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from music.models import Track, Genre
from playlists.models import Playlist
from music.services.sonovault_service import SonoVaultService
from playlists.services.auto_generator import auto_generate_playlists

user = User.objects.get(username='aaron')

print("="*70)
print("STEP 1: Sync SonoVault genres for all tracks")
print("="*70 + "\n")

# Get ALL tracks without genres that have ISRC codes
tracks_to_enrich = Track.objects.filter(
    provider_mappings__user=user,
    genres__isnull=True,
    isrc__isnull=False,
).exclude(isrc='').distinct()

print(f"Found {tracks_to_enrich.count()} tracks to enrich via SonoVault\n")

enriched = 0
failed = 0
genres_found = {}

for i, track in enumerate(tracks_to_enrich, 1):
    result = SonoVaultService.get_track_by_isrc(track.isrc)

    if result and result.get('genres'):
        genres_list = result['genres']
        if i <= 10 or i % 50 == 0:
            print(f"{i:3}. {track.title:40} -> {', '.join(genres_list)}")

        # Ensure genres exist in DB and add to track
        for genre_name in genres_list:
            if genre_name not in genres_found:
                slug = genre_name.lower().replace(' ', '-')
                genre_obj, _ = Genre.objects.get_or_create(
                    name=genre_name,
                    defaults={'slug': slug}
                )
                genres_found[genre_name] = genre_obj
            track.genres.add(genres_found[genre_name])

        enriched += 1
    else:
        failed += 1

print(f"\nGenre Sync Complete:")
print(f"  Enriched: {enriched}")
print(f"  Failed/No genre: {failed}")
print(f"  Total genres: {len(genres_found)}")

# Check total coverage
all_user_tracks = Track.objects.filter(provider_mappings__user=user).distinct()
tracks_with_genres = Track.objects.filter(
    provider_mappings__user=user,
    genres__isnull=False,
).distinct().count()

print(f"  Genre coverage: {tracks_with_genres}/{all_user_tracks.count()} tracks\n")

print("="*70)
print("STEP 2: Delete all existing playlists")
print("="*70 + "\n")

old_count = Playlist.objects.filter(user=user).count()
Playlist.objects.filter(user=user).delete()
print(f"Deleted {old_count} old playlists\n")

print("="*70)
print("STEP 3: Regenerate playlists with enriched genre data")
print("="*70 + "\n")

playlists = auto_generate_playlists(user)

print(f"Generated {len(playlists)} playlists\n")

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
    for p in pace_list[:3]:
        tracks = p.playlist_tracks.count()
        print(f"  - {p.name} ({tracks} tracks)")
    if len(pace_list) > 3:
        print(f"  ... and {len(pace_list) - 3} more")
    print()

print("="*70)
print("COMPLETE")
print("="*70)
