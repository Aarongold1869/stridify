#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from django.contrib.auth.models import User
from music.models import Track, Genre

user = User.objects.get(username='aaron')

# Check track distribution by genre
genres_dict = {}
user_tracks = Track.objects.filter(provider_mappings__user=user).distinct()

for genre in Genre.objects.all():
    count = Track.objects.filter(
        genres=genre,
        provider_mappings__user=user,
    ).distinct().count()
    if count > 0:
        genres_dict[genre.name] = count

print("Tracks per genre:")
for genre_name in sorted(genres_dict.keys(), key=lambda x: genres_dict[x], reverse=True):
    print(f"  {genre_name:15} {genres_dict[genre_name]:3} tracks")

# Check some tracks in each genre
print("\nSample tracks and BPMs by genre:")
for genre in Genre.objects.all().filter(name__in=genres_dict.keys())[:3]:
    tracks = Track.objects.filter(
        genres=genre,
        provider_mappings__user=user,
    ).distinct()[:3]
    print(f"\n{genre.name}:")
    for track in tracks:
        print(f"  {track.title} - {track.bpm} BPM")
