from django.contrib import admin
from .models import Video, Bookmark, WatchProgress

@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ('title', 'duration_formatted', 'created_at')
    search_fields = ('title', 'description')

@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ('user', 'video', 'name', 'timestamp_formatted', 'created_at')
    list_filter = ('user', 'video')
    search_fields = ('user__username', 'video__title', 'name')

@admin.register(WatchProgress)
class WatchProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'video', 'timestamp', 'is_completed', 'updated_at')
    list_filter = ('is_completed', 'user', 'video')
