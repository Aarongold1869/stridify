#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from playlists.models import Playlist
from django.contrib.auth.models import User

user = User.objects.get(username='aaron')
playlists = Playlist.objects.filter(user=user)
print(f'Total playlists for aaron: {playlists.count()}\n')

print('Playlists by pace:')
paces = {}
for p in playlists:
    pace_secs = p.target_pace_seconds
    if pace_secs not in paces:
        paces[pace_secs] = []
    paces[pace_secs].append(p.name)

for pace_secs in sorted(paces.keys()):
    mins = pace_secs // 60
    secs = pace_secs % 60
    print(f'\n  {mins}:{secs:02d}/km: {len(paces[pace_secs])} playlists')
    for name in paces[pace_secs][:3]:
        print(f'    - {name}')
