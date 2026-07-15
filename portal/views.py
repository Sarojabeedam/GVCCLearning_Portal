import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.contrib import messages
from .models import Video, Bookmark, WatchProgress

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR', '127.0.0.1')
    return ip

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome, {user.username}! Your account has been created.")
            return redirect('dashboard')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field.capitalize()}: {error}")
    else:
        form = UserCreationForm()
    
    return render(request, 'portal/signup.html', {'form': form})

@login_required
def dashboard_view(request):
    videos = Video.objects.all()
    
    # Get user watch progress mapped by video ID
    progresses = WatchProgress.objects.filter(user=request.user)
    progress_dict = {p.video_id: p for p in progresses}
    
    # Populate progress details on video objects
    for video in videos:
        progress = progress_dict.get(video.id)
        video.user_progress = progress
    
    # Filter recently watched (in progress or completed, sorted by update date)
    recently_watched = [
        p.video for p in progresses.order_by('-updated_at')
    ]
    # Keep only unique videos and limit to 4
    seen_videos = set()
    recently_watched_filtered = []
    for video in recently_watched:
        if video.id not in seen_videos:
            seen_videos.add(video.id)
            # Find the progress for this video
            video.user_progress = progress_dict.get(video.id)
            recently_watched_filtered.append(video)
            if len(recently_watched_filtered) >= 4:
                break

    context = {
        'videos': videos,
        'recently_watched': recently_watched_filtered,
    }
    return render(request, 'portal/dashboard.html', context)

@login_required
@ensure_csrf_cookie
def video_detail_view(request, video_id):
    video = get_object_or_404(Video, pk=video_id)
    
    # Ensure watch progress exists for tracking
    progress, created = WatchProgress.objects.get_or_create(
        user=request.user, 
        video=video,
        defaults={'timestamp': 0.0}
    )
    
    bookmarks = Bookmark.objects.filter(user=request.user, video=video)
    client_ip = get_client_ip(request)
    
    context = {
        'video': video,
        'progress': progress,
        'bookmarks': bookmarks,
        'client_ip': client_ip,
    }
    return render(request, 'portal/video_detail.html', context)

@login_required
def save_bookmark(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            video_id = data.get('video_id')
            timestamp = float(data.get('timestamp'))
            name = data.get('name', '').strip()
            
            video = get_object_or_404(Video, pk=video_id)
            
            bookmark = Bookmark.objects.create(
                user=request.user,
                video=video,
                name=name if name else None,
                timestamp=timestamp
            )
            
            return JsonResponse({
                'success': True,
                'bookmark': {
                    'id': bookmark.id,
                    'name': bookmark.name,
                    'timestamp': bookmark.timestamp,
                    'formatted': bookmark.timestamp_formatted
                }
            })
        except (ValueError, TypeError, KeyError) as e:
            return JsonResponse({'success': False, 'error': 'Invalid request parameters'}, status=400)
    return JsonResponse({'success': False, 'error': 'Invalid HTTP method'}, status=405)

@login_required
def delete_bookmark(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            bookmark_id = data.get('bookmark_id')
            
            bookmark = get_object_or_404(Bookmark, pk=bookmark_id, user=request.user)
            bookmark.delete()
            
            return JsonResponse({'success': True})
        except (ValueError, KeyError) as e:
            return JsonResponse({'success': False, 'error': 'Invalid request parameters'}, status=400)
    return JsonResponse({'success': False, 'error': 'Invalid HTTP method'}, status=405)

@login_required
def update_progress(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            video_id = data.get('video_id')
            timestamp = float(data.get('timestamp'))
            
            video = get_object_or_404(Video, pk=video_id)
            progress, created = WatchProgress.objects.get_or_create(user=request.user, video=video)
            
            # Check if user has finished the video
            is_completed = progress.is_completed
            if video.duration and timestamp >= (video.duration - 5): # user is within last 5 seconds
                is_completed = True
            
            progress.timestamp = timestamp
            progress.is_completed = is_completed
            progress.save()
            
            return JsonResponse({
                'success': True,
                'progress': {
                    'timestamp': progress.timestamp,
                    'is_completed': progress.is_completed,
                    'percentage': progress.progress_percentage
                }
            })
        except (ValueError, TypeError, KeyError) as e:
            return JsonResponse({'success': False, 'error': 'Invalid request parameters'}, status=400)
    return JsonResponse({'success': False, 'error': 'Invalid HTTP method'}, status=405)
