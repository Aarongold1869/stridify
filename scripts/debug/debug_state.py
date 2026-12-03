#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from music.services.spotify_service import SpotifyService
from urllib.parse import urlparse, parse_qs

service = SpotifyService()
oauth = service.get_oauth_handler()
auth_url = oauth.get_authorize_url()

print('Authorization URL:')
print(auth_url)
print()

# Parse to verify state is included
parsed = urlparse(auth_url)
params = parse_qs(parsed.query)
print('Query Parameters:')
for key, value in params.items():
    if key == 'state':
        print(f'  {key}: {value[0][:30]}...')
    else:
        print(f'  {key}: {value[0]}')

state = params.get('state', [''])[0]
if state:
    print(f'\n[OK] State parameter present: {state[:20]}...')
else:
    print('\n[ERROR] No state parameter!')
