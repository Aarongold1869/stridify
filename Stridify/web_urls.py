from django.urls import path
from Stridify.views import (
    landing,
    login_view,
    register_view,
    logout_view,
    dashboard,
    profile_setup,
    playlist_list,
    playlist_detail,
    playlist_generate,
    playlist_delete,
    playlist_export_spotify,
    spotify_login,
    spotify_callback,
)

urlpatterns = [
    # Landing
    path('', landing, name='landing'),

    # Auth
    path('login/', login_view, name='login'),
    path('register/', register_view, name='register'),
    path('logout/', logout_view, name='logout'),

    # Spotify Auth
    path('auth/spotify/login/', spotify_login, name='spotify_login'),
    path('auth/spotify/callback/', spotify_callback, name='spotify_callback'),

    # Dashboard
    path('dashboard/', dashboard, name='dashboard'),

    # Profile
    path('profile/', profile_setup, name='profile_setup'),

    # Playlists
    path('playlists/', playlist_list, name='playlist_list'),
    path('playlists/<int:playlist_id>/', playlist_detail, name='playlist_detail'),
    path('playlists/<int:playlist_id>/export_spotify/', playlist_export_spotify, name='playlist_export_spotify'),
    path('playlists/generate/', playlist_generate, name='playlist_generate'),
    path('playlists/<int:playlist_id>/delete/', playlist_delete, name='playlist_delete'),
]
