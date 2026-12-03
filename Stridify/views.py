from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q
from runners.models import RunnerProfile
from playlists.models import Playlist
from music.models import Genre
import decimal
from urllib.parse import urlencode
import os
from music.services.spotify_service import SpotifyService


def landing(request):
    """Landing page - redirect to dashboard if logged in"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'landing.html')


@require_http_methods(["GET", "POST"])
def login_view(request):
    """Login view"""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'auth/login.html')


@require_http_methods(["GET", "POST"])
def register_view(request):
    """Register view"""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')

        # Validation
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'auth/register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'auth/register.html')

        if password != password2:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'auth/register.html')

        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters.')
            return render(request, 'auth/register.html')

        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        # Auto-login
        login(request, user)
        messages.success(request, 'Account created successfully!')
        return redirect('profile_setup')

    return render(request, 'auth/register.html')


@login_required(login_url='login')
def logout_view(request):
    """Logout view"""
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('landing')


def spotify_login(request):
    """Redirect to Spotify OAuth"""
    if not request.user.is_authenticated:
        return redirect('login')

    import uuid
    from runners.models import SpotifyOAuthState
    from django.conf import settings

    # Generate a secure random state
    state = str(uuid.uuid4())

    # Store state in database for retrieval in callback
    SpotifyOAuthState.objects.filter(user=request.user).delete()
    SpotifyOAuthState.objects.create(user=request.user, state=state)

    # Build authorization URL manually with state parameter
    client_id = settings.SPOTIFY_CLIENT_ID
    redirect_uri = settings.SPOTIFY_REDIRECT_URI
    scope = 'playlist-modify-private playlist-modify-public user-library-read'

    auth_url = (
        f"https://accounts.spotify.com/authorize?"
        f"client_id={client_id}&"
        f"response_type=code&"
        f"redirect_uri={redirect_uri}&"
        f"scope={scope}&"
        f"state={state}"
    )

    return redirect(auth_url)


@csrf_exempt
def spotify_callback(request):
    """Handle Spotify OAuth callback

    CSRF exempt because this is called by Spotify redirect, not a user form submission
    """
    from runners.models import SpotifyAuth, SpotifyOAuthState
    from music.services.library_sync import sync_user_library, LibrarySyncRequest
    from playlists.services.auto_generator import auto_generate_playlists
    from django.utils import timezone
    from datetime import timedelta

    code = request.GET.get('code')
    state = request.GET.get('state')
    error = request.GET.get('error')

    if error:
        messages.error(request, f'Spotify auth error: {error}')
        return redirect('dashboard')

    if not code:
        messages.error(request, 'No authorization code received from Spotify')
        return redirect('dashboard')

    # Look up user from OAuth state
    if not state:
        messages.error(request, 'No OAuth state - authorization failed')
        return redirect('dashboard')

    try:
        oauth_state = SpotifyOAuthState.objects.get(state=state)
        user = oauth_state.user
        # Clean up state after use
        oauth_state.delete()
    except SpotifyOAuthState.DoesNotExist:
        messages.error(request, 'Invalid OAuth state - please try again')
        return redirect('dashboard')

    try:
        # Exchange code for token
        service = SpotifyService()
        oauth = service.get_oauth_handler()
        token_info = oauth.get_access_token(code)

        # Get user profile
        user_profile = service.get_user_profile(token_info['access_token'])
        if not user_profile:
            raise Exception("Could not fetch Spotify profile")

        # Save auth
        spotify_auth, created = SpotifyAuth.objects.update_or_create(
            user=user,
            defaults={
                'spotify_user_id': user_profile['id'],
                'access_token': token_info['access_token'],
                'refresh_token': token_info.get('refresh_token', ''),
                'token_expires_at': timezone.now() + timedelta(seconds=token_info['expires_in']),
            }
        )

        # Sync library
        sync_result = sync_user_library(LibrarySyncRequest(user=user))
        messages.success(request, f'Spotify connected! Synced {sync_result.total_tracks_synced} tracks.')

        # Auto-generate playlists
        playlists = auto_generate_playlists(user)
        messages.success(request, f'Generated {len(playlists)} playlists automatically!')

        return redirect('dashboard')

    except Exception as e:
        messages.error(request, f'Error connecting Spotify: {str(e)}')
        import traceback
        traceback.print_exc()
        return redirect('dashboard')


@login_required(login_url='login')
def dashboard(request):
    """Dashboard/home view"""
    try:
        profile = RunnerProfile.objects.get(user=request.user)
    except RunnerProfile.DoesNotExist:
        profile = None

    # Check if Spotify is connected
    spotify_connected = False
    try:
        from runners.models import SpotifyAuth
        spotify_auth = SpotifyAuth.objects.get(user=request.user)
        # Connected if we have a refresh token (even if access token is expired, we can refresh it)
        spotify_connected = bool(spotify_auth.refresh_token)
    except SpotifyAuth.DoesNotExist:
        spotify_connected = False
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error checking Spotify auth for user {request.user.id}: {e}", exc_info=True)
        spotify_connected = False

    playlists = Playlist.objects.filter(user=request.user).order_by('-created_at')[:5]
    total_playlists = Playlist.objects.filter(user=request.user).count()

    # Get user's pace preference for display
    pace_unit = profile.pace_unit if profile else 'km'

    # Convert pace display for each playlist
    from decimal import Decimal
    KM_PER_MILE = Decimal("1.60934")

    for playlist in playlists:
        if playlist.target_pace_seconds:
            if pace_unit == 'miles':
                # Convert from seconds/km to seconds/mile
                display_seconds = int(playlist.target_pace_seconds * KM_PER_MILE)
                minutes = display_seconds // 60
                seconds = display_seconds % 60
                playlist.pace_display = f"{minutes}:{seconds:02d}/mile"
            else:
                # Display in km
                minutes = playlist.target_pace_seconds // 60
                seconds = playlist.target_pace_seconds % 60
                playlist.pace_display = f"{minutes}:{seconds:02d}/km"

    context = {
        'profile': profile,
        'spotify_connected': spotify_connected,
        'playlists': playlists,
        'total_playlists': total_playlists,
    }
    return render(request, 'dashboard.html', context)


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def profile_setup(request):
    """Setup or edit runner profile"""
    try:
        profile = RunnerProfile.objects.get(user=request.user)
    except RunnerProfile.DoesNotExist:
        profile = None

    # Build context with profile data and parsed pace values
    context = {'profile': profile}

    if profile:
        # Add unit and race type to context
        context['pace_unit'] = profile.pace_unit
        context['race_type'] = profile.race_type

        # Conversion factor
        KM_PER_MILE = 1.60934

        # Parse each pace type into minutes and seconds for display
        pace_fields = {
            'easy': profile.pace_easy_seconds,
            'tempo': profile.pace_tempo_seconds,
            'threshold': profile.pace_threshold_seconds,
            'interval': profile.pace_interval_seconds,
            'long': profile.pace_long_seconds,
            'race': profile.pace_race_seconds,
        }

        for pace_type, pace_seconds in pace_fields.items():
            if pace_seconds:
                # If user prefers miles, convert from km to miles for display
                display_seconds = pace_seconds
                if profile.pace_unit == 'miles':
                    display_seconds = round(pace_seconds * KM_PER_MILE)

                minutes = display_seconds // 60
                seconds = display_seconds % 60

                # Round seconds to nearest 5-second interval for dropdown matching
                rounded_seconds = round(seconds / 5) * 5
                if rounded_seconds >= 60:
                    minutes += 1
                    rounded_seconds = 0

                context[f'pace_{pace_type}_minutes'] = minutes
                context[f'pace_{pace_type}_seconds'] = rounded_seconds

    if request.method == 'POST':
        # Get measurements
        height_inches = request.POST.get('height_inches')
        leg_length_inches = request.POST.get('leg_length_inches')
        pace_unit = request.POST.get('pace_unit', 'km')
        race_type = request.POST.get('race_type', '')

        # Get pace values (already converted to seconds/km by JavaScript)
        pace_easy = request.POST.get('pace_easy_seconds_km')
        pace_tempo = request.POST.get('pace_tempo_seconds_km')
        pace_threshold = request.POST.get('pace_threshold_seconds_km')
        pace_interval = request.POST.get('pace_interval_seconds_km')
        pace_long = request.POST.get('pace_long_seconds_km')
        pace_race = request.POST.get('pace_race_seconds_km')

        try:
            profile, created = RunnerProfile.objects.get_or_create(user=request.user)

            # Store measurements (optional)
            if height_inches:
                profile.height_inches = decimal.Decimal(height_inches)
            if leg_length_inches:
                profile.leg_length_inches = decimal.Decimal(leg_length_inches)

            # Store unit and race type preferences
            profile.pace_unit = pace_unit
            profile.race_type = race_type

            # Store all pace types
            if pace_easy:
                profile.pace_easy_seconds = int(pace_easy)
            if pace_tempo:
                profile.pace_tempo_seconds = int(pace_tempo)
            if pace_threshold:
                profile.pace_threshold_seconds = int(pace_threshold)
            if pace_interval:
                profile.pace_interval_seconds = int(pace_interval)
            if pace_long:
                profile.pace_long_seconds = int(pace_long)
            if pace_race:
                profile.pace_race_seconds = int(pace_race)

            # Store the primary pace (we'll use easy or first available for backward compatibility)
            if pace_easy:
                profile.target_pace_seconds = int(pace_easy)
            elif pace_tempo:
                profile.target_pace_seconds = int(pace_tempo)
            elif pace_threshold:
                profile.target_pace_seconds = int(pace_threshold)
            elif pace_interval:
                profile.target_pace_seconds = int(pace_interval)
            elif pace_long:
                profile.target_pace_seconds = int(pace_long)
            elif pace_race:
                profile.target_pace_seconds = int(pace_race)

            profile.save()
            messages.success(request, 'Profile saved successfully!')
            return redirect('dashboard')
        except Exception as e:
            messages.error(request, f'Error saving profile: {str(e)}')

    return render(request, 'profile/setup.html', context)


@login_required(login_url='login')
def playlist_list(request):
    """List user's playlists"""
    playlists = Playlist.objects.filter(user=request.user).order_by('-created_at')

    # Get user's pace preference for display
    try:
        profile = RunnerProfile.objects.get(user=request.user)
        pace_unit = profile.pace_unit
    except RunnerProfile.DoesNotExist:
        pace_unit = 'km'

    # Convert pace display for each playlist
    from decimal import Decimal
    KM_PER_MILE = Decimal("1.60934")

    for playlist in playlists:
        if playlist.target_pace_seconds:
            if pace_unit == 'miles':
                # Convert from seconds/km to seconds/mile
                display_seconds = int(playlist.target_pace_seconds * KM_PER_MILE)
                minutes = display_seconds // 60
                seconds = display_seconds % 60
                playlist.pace_display = f"{minutes}:{seconds:02d}/mile"
            else:
                # Display in km
                minutes = playlist.target_pace_seconds // 60
                seconds = playlist.target_pace_seconds % 60
                playlist.pace_display = f"{minutes}:{seconds:02d}/km"

    context = {
        'playlists': playlists,
        'pace_unit': pace_unit,
    }
    return render(request, 'playlists/list.html', context)


@login_required(login_url='login')
def playlist_detail(request, playlist_id):
    """View playlist details"""
    try:
        playlist = Playlist.objects.get(id=playlist_id, user=request.user)
    except Playlist.DoesNotExist:
        messages.error(request, 'Playlist not found.')
        return redirect('playlist_list')

    # Get user's pace preference for display
    try:
        profile = RunnerProfile.objects.get(user=request.user)
        pace_unit = profile.pace_unit
    except RunnerProfile.DoesNotExist:
        pace_unit = 'km'

    # Convert pace display
    from decimal import Decimal
    KM_PER_MILE = Decimal("1.60934")

    if playlist.target_pace_seconds:
        if pace_unit == 'miles':
            display_seconds = int(playlist.target_pace_seconds * KM_PER_MILE)
            minutes = display_seconds // 60
            seconds = display_seconds % 60
            pace_display = f"{minutes}:{seconds:02d}/mile"
        else:
            minutes = playlist.target_pace_seconds // 60
            seconds = playlist.target_pace_seconds % 60
            pace_display = f"{minutes}:{seconds:02d}/km"
    else:
        pace_display = "N/A"

    # Get playlist tracks
    tracks = playlist.playlist_tracks.all().order_by('position')

    context = {
        'playlist': playlist,
        'tracks': tracks,
        'pace_display': pace_display,
        'pace_unit': pace_unit,
    }
    return render(request, 'playlists/detail.html', context)


@login_required(login_url='login')
@require_http_methods(["POST"])
def playlist_export_spotify(request, playlist_id):
    """Export playlist to Spotify and redirect back"""
    try:
        playlist = Playlist.objects.get(id=playlist_id, user=request.user)
    except Playlist.DoesNotExist:
        messages.error(request, 'Playlist not found.')
        return redirect('playlist_list')

    try:
        from runners.models import SpotifyAuth
        from music.services.spotify_service import SpotifyService

        spotify_auth = SpotifyAuth.objects.get(user=request.user)

        # Refresh token if expired
        if spotify_auth.is_expired:
            spotify_auth.refresh_access_token(SpotifyService().get_oauth_handler())

        # Get track URIs
        track_uris = []
        for entry in playlist.playlist_tracks.all():
            mapping = entry.track.provider_mappings.filter(provider='spotify').first()
            if mapping:
                track_uris.append(f"spotify:track:{mapping.provider_track_id}")

        if not track_uris:
            messages.error(request, 'No Spotify tracks found in playlist.')
            return redirect('playlist_detail', playlist_id=playlist_id)

        # Create playlist on Spotify
        service = SpotifyService()
        result = service.create_playlist(
            access_token=spotify_auth.access_token,
            playlist_name=playlist.name,
            track_uris=track_uris
        )

        if result:
            messages.success(request, f'✓ Playlist exported to Spotify: {playlist.name}')
        else:
            messages.error(request, 'Failed to create playlist on Spotify.')

    except SpotifyAuth.DoesNotExist:
        messages.error(request, 'Spotify not connected. Please authenticate first.')
    except Exception as e:
        messages.error(request, f'Error exporting to Spotify: {str(e)}')

    # Redirect back to playlist detail
    return redirect('playlist_detail', playlist_id=playlist_id)



@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def playlist_generate(request):
    """Generate new playlist"""
    if request.method == 'POST':
        # This will be handled via HTMX + API call
        # For now, redirect to list
        return redirect('playlist_list')

    try:
        profile = RunnerProfile.objects.get(user=request.user)
    except RunnerProfile.DoesNotExist:
        messages.error(request, 'Please set up your profile first.')
        return redirect('profile_setup')

    from runners.services.cadence import resolve_runner_cadence
    from music.services.tempo import calculate_target_bpm

    # Compute cadence options for each pace type
    pace_options = []
    if profile.pace_easy_seconds:
        result = resolve_runner_cadence(
            target_pace_seconds=profile.pace_easy_seconds,
            height_inches=float(profile.height_inches) if profile.height_inches else None,
        )
        target_bpm = calculate_target_bpm(result.cadence_spm)
        pace_options.append({
            'pace_type': 'easy',
            'label': f'Easy Run ({profile.pace_easy_seconds // 60}:{profile.pace_easy_seconds % 60:02d}/km)',
            'pace_seconds': profile.pace_easy_seconds,
            'cadence_spm': result.cadence_spm,
            'target_bpm': target_bpm,
        })

    if profile.pace_tempo_seconds:
        result = resolve_runner_cadence(
            target_pace_seconds=profile.pace_tempo_seconds,
            height_inches=float(profile.height_inches) if profile.height_inches else None,
        )
        target_bpm = calculate_target_bpm(result.cadence_spm)
        pace_options.append({
            'pace_type': 'tempo',
            'label': f'Tempo Run ({profile.pace_tempo_seconds // 60}:{profile.pace_tempo_seconds % 60:02d}/km)',
            'pace_seconds': profile.pace_tempo_seconds,
            'cadence_spm': result.cadence_spm,
            'target_bpm': target_bpm,
        })

    if profile.pace_threshold_seconds:
        result = resolve_runner_cadence(
            target_pace_seconds=profile.pace_threshold_seconds,
            height_inches=float(profile.height_inches) if profile.height_inches else None,
        )
        target_bpm = calculate_target_bpm(result.cadence_spm)
        pace_options.append({
            'pace_type': 'threshold',
            'label': f'Threshold Run ({profile.pace_threshold_seconds // 60}:{profile.pace_threshold_seconds % 60:02d}/km)',
            'pace_seconds': profile.pace_threshold_seconds,
            'cadence_spm': result.cadence_spm,
            'target_bpm': target_bpm,
        })

    if profile.pace_interval_seconds:
        result = resolve_runner_cadence(
            target_pace_seconds=profile.pace_interval_seconds,
            height_inches=float(profile.height_inches) if profile.height_inches else None,
        )
        target_bpm = calculate_target_bpm(result.cadence_spm)
        pace_options.append({
            'pace_type': 'interval',
            'label': f'Interval Run ({profile.pace_interval_seconds // 60}:{profile.pace_interval_seconds % 60:02d}/km)',
            'pace_seconds': profile.pace_interval_seconds,
            'cadence_spm': result.cadence_spm,
            'target_bpm': target_bpm,
        })

    if profile.pace_long_seconds:
        result = resolve_runner_cadence(
            target_pace_seconds=profile.pace_long_seconds,
            height_inches=float(profile.height_inches) if profile.height_inches else None,
        )
        target_bpm = calculate_target_bpm(result.cadence_spm)
        pace_options.append({
            'pace_type': 'long',
            'label': f'Long Run ({profile.pace_long_seconds // 60}:{profile.pace_long_seconds % 60:02d}/km)',
            'pace_seconds': profile.pace_long_seconds,
            'cadence_spm': result.cadence_spm,
            'target_bpm': target_bpm,
        })

    if profile.pace_race_seconds:
        result = resolve_runner_cadence(
            target_pace_seconds=profile.pace_race_seconds,
            height_inches=float(profile.height_inches) if profile.height_inches else None,
        )
        target_bpm = calculate_target_bpm(result.cadence_spm)
        pace_options.append({
            'pace_type': 'race',
            'label': f'Race Pace ({profile.pace_race_seconds // 60}:{profile.pace_race_seconds % 60:02d}/km)',
            'pace_seconds': profile.pace_race_seconds,
            'cadence_spm': result.cadence_spm,
            'target_bpm': target_bpm,
        })

    context = {
        'profile': profile,
        'pace_options': pace_options,
    }
    return render(request, 'playlists/generate.html', context)


@login_required(login_url='login')
@require_http_methods(["POST"])
def playlist_delete(request, playlist_id):
    """Delete a playlist"""
    try:
        playlist = Playlist.objects.get(id=playlist_id, user=request.user)
        playlist_name = playlist.name
        playlist.delete()
        messages.success(request, f'Playlist "{playlist_name}" deleted.')
    except Playlist.DoesNotExist:
        messages.error(request, 'Playlist not found.')

    return redirect('playlist_list')
