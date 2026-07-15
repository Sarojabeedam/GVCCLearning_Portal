from django.db import models
from django.contrib.auth.models import User

class Video(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    video_file = models.FileField(upload_to='videos/')
    thumbnail = models.ImageField(upload_to='thumbnails/', null=True, blank=True)
    duration = models.PositiveIntegerField(help_text="Duration in seconds", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def duration_formatted(self):
        if not self.duration:
            return "00:00"
        minutes = self.duration // 60
        seconds = self.duration % 60
        return f"{minutes:02d}:{seconds:02d}"



class Bookmark(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookmarks')
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name='bookmarks')
    name = models.CharField(max_length=150, blank=True, null=True)
    timestamp = models.FloatField(help_text="Video timestamp in seconds")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        name_str = f" ({self.name})" if self.name else ""
        return f"{self.user.username} - {self.video.title} @ {self.timestamp_formatted}{name_str}"

    @property
    def timestamp_formatted(self):
        total_seconds = int(self.timestamp)
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes:02d}:{seconds:02d}"


class WatchProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='watch_progress')
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name='watch_progress')
    timestamp = models.FloatField(default=0.0, help_text="Last watched timestamp in seconds")
    is_completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'video')

    def __str__(self):
        return f"{self.user.username} - {self.video.title} @ {self.timestamp}s ({'Completed' if self.is_completed else 'In Progress'})"

    @property
    def progress_percentage(self):
        if not self.video.duration:
            return 0
        percentage = int((self.timestamp / self.video.duration) * 100)
        return min(max(percentage, 0), 100)
