#!/usr/bin/env python
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
import django
django.setup()

from music.models import Track
from music.services.sonovault_service import SonoVaultService
from sonovault import SonoVault
from django.conf import settings

# Get a track with ISRC
track = Track.objects.filter(isrc__isnull=False).exclude(isrc='').first()

if track:
    print(f"Testing SonoVault with track: {track.title}")
    print(f"ISRC: {track.isrc}\n")

    # Get raw response from SonoVault
    try:
        client = SonoVault(api_key=settings.SONOVAULT_API_KEY)
        result = client.tracks.by_isrc(track.isrc)

        if result:
            track_data = result[0] if isinstance(result, list) else result
            print("Full SonoVault response:")
            import json
            print(json.dumps(track_data, indent=2, default=str))
    except Exception as e:
        print(f"Error: {e}")
else:
    print("No tracks with ISRC found")
