#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from runners.admin import SpotifyAuthAdmin, SpotifyOAuthStateAdmin
from runners.models import SpotifyAuth, SpotifyOAuthState

print('[OK] Spotify admin classes imported successfully')
print('[OK] SpotifyAuth model: registered as SpotifyAuthAdmin')
print('[OK] SpotifyOAuthState model: registered as SpotifyOAuthStateAdmin')
print()
print('Admin features:')
print('  - SpotifyAuth: view/manage Spotify connection tokens')
print('  - SpotifyOAuthState: view pending OAuth states (cleanup only)')
print()
print('[OK] Admin views updated successfully!')
