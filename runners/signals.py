from django.db.models.signals import post_save
from django.dispatch import receiver
from runners.models import RunnerProfile
from playlists.models import Playlist


@receiver(post_save, sender=RunnerProfile)
def regenerate_playlists_on_pace_change(sender, instance, created, update_fields, **kwargs):
    """
    When runner profile paces change, delete and regenerate playlists.

    This ensures playlists always match the current target paces.
    """
    import logging
    logger = logging.getLogger(__name__)

    if created:
        # New profile - no playlists to regenerate yet
        logger.info(f"New profile created for user {instance.user.id}, skipping regeneration")
        return

    # Check if any pace fields were updated
    pace_fields = {
        'pace_easy_seconds',
        'pace_tempo_seconds',
        'pace_threshold_seconds',
        'pace_interval_seconds',
        'pace_long_seconds',
        'pace_race_seconds',
    }

    # If update_fields is None, all fields were updated (safe to assume paces changed)
    paces_changed = update_fields is None or bool(pace_fields & set(update_fields or []))

    logger.info(f"Profile update for user {instance.user.id}: update_fields={update_fields}, paces_changed={paces_changed}")

    if paces_changed:
        logger.info(f"Paces changed for user {instance.user.id}, regenerating playlists...")
        # Delete old playlists
        deleted_count, _ = Playlist.objects.filter(user=instance.user).delete()
        logger.info(f"Deleted {deleted_count} old playlists")

        # Regenerate new playlists with updated paces
        try:
            from playlists.services.auto_generator import auto_generate_playlists
            auto_generate_playlists(instance.user)
            logger.info(f"Successfully regenerated playlists for user {instance.user.id}")
        except Exception as e:
            # Log error but don't fail the profile save
            logger.error(f"Failed to regenerate playlists for user {instance.user.id}: {e}", exc_info=True)
