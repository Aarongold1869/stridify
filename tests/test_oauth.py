#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
django.setup()

# Test imports
try:
    from Stridify.views import spotify_login, spotify_callback
    from playlists.services.auto_generator import auto_generate_playlists
    print('[OK] All imports successful')
except Exception as e:
    print(f'[ERROR] Import error: {e}')
    exit(1)

# Check URLs
try:
    from django.urls import reverse
    login_url = reverse('spotify_login')
    callback_url = reverse('spotify_callback')
    print(f'[OK] spotify_login URL: {login_url}')
    print(f'[OK] spotify_callback URL: {callback_url}')
except Exception as e:
    print(f'[ERROR] URL error: {e}')
    exit(1)

# Check settings
from django.conf import settings
redirect_uri = settings.SPOTIFY_REDIRECT_URI
print(f'[OK] SPOTIFY_REDIRECT_URI: {redirect_uri}')

# Check if testrunner has profile
from django.contrib.auth.models import User
from runners.models import RunnerProfile

try:
    user = User.objects.get(username='testrunner')
    profile = RunnerProfile.objects.get(user=user)
    print(f'[OK] testrunner profile found')
    print(f'  - Paces set: easy={bool(profile.pace_easy_seconds)}, tempo={bool(profile.pace_tempo_seconds)}')
except Exception as e:
    print(f'[WARN] Profile check: {e}')

print('\n[OK] OAuth setup verified!')

