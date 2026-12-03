# Stridify Debug & Utility Scripts

This directory contains debugging and inspection scripts organized by purpose.

## `/debug` - Debugging & Inspection Scripts

These are one-off scripts used for investigating specific issues or inspecting database state. They don't modify data (or do so carefully) and are useful for troubleshooting.

### Usage

Run any debug script directly:

```bash
cd /c/Users/aaron/dev/Stridify
python scripts/debug/check_pace_storage.py
python scripts/debug/debug_auto_generate.py
python scripts/debug/verify_pace_fix.py
```

### Available Scripts

**Check scripts** - Inspect database state:
- `check_pace_storage.py` - Verify pace storage format and conversions
- `check_pace_mismatch.py` - Find pace mismatches between UI and DB
- `check_playlist_tracks.py` - Analyze playlist track composition
- `check_genre_distribution.py` - Show genre distribution in library
- `check_users.py` - Inspect user data

**Debug scripts** - Trace execution and diagnose issues:
- `debug_auto_generate.py` - Trace playlist auto-generation
- `debug_bpm_matching.py` - Debug BPM track matching
- `debug_stride.py` - Verify stride calculations
- `debug_track_selection.py` - Trace track selection logic
- `debug_generator_inputs.py` - Check generator input data
- `debug_prepopulation.py` - Debug prepopulation issues
- `debug_sync.py` - Debug library sync process
- `debug_generation.py` - Trace generation process

**Verify scripts** - Validate fixes:
- `verify_pace_fix.py` - Verify pace unit fix
- `verify_prepopulation.py` - Verify prepopulation works
- `verify_playlists.py` - Check playlist structure

**Trace scripts** - Follow detailed execution:
- `trace_auto_generate.py` - Detailed trace of playlist generation

## Management Commands (in `../runners/management/commands/`)

These are Django management commands for administrative tasks:

```bash
python manage.py final_regenerate          # Regenerate all playlists
python manage.py regenerate_playlists      # Regenerate playlists for user
python manage.py sync_genres_via_sonovault # Sync genres from SonoVault API
python manage.py reset_paces               # Reset user paces
python manage.py generate_playlists        # Generate playlists
python manage.py spotify_reauth            # Re-authenticate Spotify
```

## Unit Tests (in `../tests/`)

Test files for validating functionality:
- `test_cadence_fix.py` - Verify cadence calculation
- `test_sonovault_genres.py` - Test SonoVault genre sync
- `test_oauth.py` - Test OAuth flow
- `test_oauth_state.py` - Test OAuth state handling
- `test_admin.py` - Test admin interface

Run with:
```bash
python manage.py test tests.test_cadence_fix
```

## Notes

- All debug scripts assume `DJANGO_SETTINGS_MODULE` and initialize Django automatically
- These scripts are **not** part of the application - they're development utilities
- Safe to delete after issues are resolved
- When creating new debug scripts, follow the pattern: `scripts/debug/purpose_description.py`
