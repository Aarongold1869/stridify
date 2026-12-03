from django.contrib.auth.models import User
from runners.models import RunnerProfile, UserGenrePreference
from playlists.models import Playlist, PlaylistTrack
from music.models import Track, Genre
from decimal import Decimal
from runners.services.cadence import resolve_runner_cadence
from music.services.tempo import calculate_target_bpm
from music.choices import SyncRatio


def auto_generate_playlists(user: User, duration_minutes: int = 30) -> list:
    """
    Automatically generate playlists for each pace × genre combination.

    For each target pace defined in the user's profile:
        For each genre in their liked songs:
            Create a playlist matching that pace and genre
            Name it automatically (e.g., "30 min hip hop tempo - 7:40/mile")
    """
    try:
        profile = RunnerProfile.objects.get(user=user)
    except RunnerProfile.DoesNotExist:
        return []

    # Get user's liked tracks (from library sync)
    user_tracks = Track.objects.filter(
        provider_mappings__user=user
    ).distinct()

    if not user_tracks.exists():
        return []

    # Analyze genres from liked songs
    genres = set()
    for track in user_tracks:
        track_genres = track.genres.all()
        for genre in track_genres:
            genres.add(genre)

    # If no genres found, use a default
    if not genres:
        genres = {Genre.objects.first()} if Genre.objects.exists() else set()

    if not genres:
        return []

    playlists_created = []

    # Define pace options
    pace_options = []
    if profile.pace_easy_seconds:
        pace_options.append(('easy', profile.pace_easy_seconds, 'easy run'))
    if profile.pace_tempo_seconds:
        pace_options.append(('tempo', profile.pace_tempo_seconds, 'tempo'))
    if profile.pace_threshold_seconds:
        pace_options.append(('threshold', profile.pace_threshold_seconds, 'threshold'))
    if profile.pace_interval_seconds:
        pace_options.append(('interval', profile.pace_interval_seconds, 'intervals'))
    if profile.pace_long_seconds:
        pace_options.append(('long', profile.pace_long_seconds, 'long run'))
    if profile.pace_race_seconds:
        pace_options.append(('race', profile.pace_race_seconds, 'race'))

    # For each pace × genre combo, create a playlist
    for pace_name, pace_seconds, pace_label in pace_options:
        for genre in genres:
            try:
                # Calculate cadence and BPM
                result = resolve_runner_cadence(
                    target_pace_seconds=pace_seconds,
                    height_inches=float(profile.height_inches) if profile.height_inches else None,
                )
                target_bpm = calculate_target_bpm(result.cadence_spm, SyncRatio.ONE_TO_ONE)

                # Convert pace to display format respecting user's unit preference
                display_seconds = pace_seconds
                unit_label = "km"

                if profile.pace_unit == "miles":
                    # Convert from seconds/km to seconds/mile
                    KM_PER_MILE = 1.60934
                    display_seconds = round(pace_seconds * KM_PER_MILE)
                    unit_label = "mile"

                minutes = display_seconds // 60
                seconds = display_seconds % 60
                pace_display = f"{minutes}:{seconds:02d}/{unit_label}"

                # Create playlist name
                playlist_name = f"{duration_minutes}min {genre.name.lower()} {pace_label} - {pace_display}"

                # Generate playlist using recommendation engine
                playlist = _generate_playlist_for_pace_and_genre(
                    user=user,
                    target_pace_seconds=pace_seconds,
                    target_bpm=target_bpm,
                    cadence_spm=result.cadence_spm,
                    genre=genre,
                    duration_minutes=duration_minutes,
                    playlist_name=playlist_name,
                )

                if playlist:
                    playlists_created.append(playlist)

            except Exception as e:
                print(f"Error generating playlist for {genre.name} {pace_label}: {e}")
                continue

    return playlists_created


def _generate_playlist_for_pace_and_genre(
    user: User,
    target_pace_seconds: int,
    target_bpm: Decimal,
    cadence_spm: Decimal,
    genre: Genre,
    duration_minutes: int,
    playlist_name: str,
) -> Playlist:
    """
    Generate a single playlist for a specific pace, BPM, and genre.
    Prioritizes 1.0:1.0 sync ratio matches, allows 2.0, excludes 0.5.

    If genre has few tracks, includes untagged tracks (tracks without any genres).
    """
    from music.choices import SyncRatio

    # Get tracks matching this genre OR tracks without genres (fallback)
    genre_tracks = Track.objects.filter(
        genres=genre,
        provider_mappings__user=user,
    ).distinct()

    # If not enough tracks with this genre, include untagged tracks
    if genre_tracks.count() < 10:
        untagged_tracks = Track.objects.filter(
            genres__isnull=True,
            provider_mappings__user=user,
        ).distinct()
        matching_tracks = genre_tracks | untagged_tracks
    else:
        matching_tracks = genre_tracks

    if not matching_tracks.exists():
        return None

    # Score and rank tracks, preferring 1.0 sync ratio
    # Calculate target BPMs for different sync ratios
    target_bpm_1_0 = calculate_target_bpm(cadence_spm, SyncRatio.ONE_TO_ONE)
    target_bpm_2_0 = calculate_target_bpm(cadence_spm, SyncRatio.DOUBLE_TIME)

    # Allow ±10% tolerance for BPM matching (increased from 5% to handle smaller libraries)
    bpm_tolerance = target_bpm_1_0 * Decimal("0.10")

    scored_tracks = []
    for track in matching_tracks:
        if not track.bpm:
            continue

        track_bpm = Decimal(str(track.bpm))

        # Prefer 1.0 sync ratio (exact match or very close)
        bpm_diff_1_0 = abs(track_bpm - target_bpm_1_0)
        if bpm_diff_1_0 <= bpm_tolerance:
            sync_ratio = SyncRatio.ONE_TO_ONE
            score = 1.0 - float(bpm_diff_1_0 / target_bpm_1_0)
        # Also consider 2.0 ratio but with lower priority
        else:
            bpm_diff_2_0 = abs(track_bpm - target_bpm_2_0)
            if bpm_diff_2_0 <= bpm_tolerance:
                sync_ratio = SyncRatio.DOUBLE_TIME
                score = 0.6 - float(bpm_diff_2_0 / target_bpm_2_0) * 0.1
            else:
                # Skip 0.5 ratio and poor matches
                continue

        scored_tracks.append({
            'track': track,
            'score': score,
            'sync_ratio': sync_ratio,
            'bpm_diff': bpm_diff_1_0 if sync_ratio == SyncRatio.ONE_TO_ONE else bpm_diff_2_0,
        })

    # Only create playlist if we have matching tracks
    if not scored_tracks:
        return None

    # Create playlist
    playlist = Playlist.objects.create(
        user=user,
        name=playlist_name,
        target_pace_seconds=target_pace_seconds,
        target_cadence_spm=cadence_spm,
        target_bpm=target_bpm,
        duration_minutes=duration_minutes,
    )

    # Sort by score (highest first)
    scored_tracks.sort(key=lambda x: x['score'], reverse=True)

    # Add top tracks to playlist
    total_duration = 0
    position = 1

    for item in scored_tracks:
        track = item['track']

        # Stop if we've exceeded duration
        if total_duration >= duration_minutes * 60:
            break

        # Create playlist track entry
        playlist_track = PlaylistTrack.objects.create(
            playlist=playlist,
            track=track,
            position=position,
            sync_ratio=item['sync_ratio'].value,
            match_score=Decimal(str(min(item['score'], 1.0))),
        )

        total_duration += track.duration_seconds or 180  # default 3min if no duration
        position += 1

    playlist.save()
    return playlist if position > 1 else None
