import os
import urllib.request
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.conf import settings
from portal.models import Video
from PIL import Image, ImageDraw, ImageFont

class Command(BaseCommand):
    help = 'Seeds the database with default users, sample video files, and course thumbnails.'

    def handle(self, *args, **options):
        self.stdout.write("Starting database seeding process...")

        # 1. Define paths
        media_dir = settings.MEDIA_ROOT
        videos_dir = os.path.join(media_dir, 'videos')
        thumbnails_dir = os.path.join(media_dir, 'thumbnails')

        os.makedirs(videos_dir, exist_ok=True)
        os.makedirs(thumbnails_dir, exist_ok=True)

        # 2. Create default accounts
        self.stdout.write("Configuring default user accounts...")
        
        # Superuser
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
            self.stdout.write(self.style.SUCCESS("Superuser created: admin / admin123"))
        else:
            self.stdout.write("Superuser 'admin' already exists.")

        # Student user
        if not User.objects.filter(username='student').exists():
            User.objects.create_user('student', 'student@example.com', 'student123')
            self.stdout.write(self.style.SUCCESS("Student user created: student / student123"))
        else:
            self.stdout.write("Student user 'student' already exists.")

        # 3. Sample video data definitions
        lessons = [
            {
                'title': 'Introduction to Cyber Security',
                'description': 'A high-level introduction to cyber threats, vulnerabilities, security principles (CIA triad), and defensive fundamentals. Ideal for beginners starting their security path.',
                'url': 'https://www.w3schools.com/html/mov_bbb.mp4',
                'filename': 'cyber_security_intro.mp4',
                'thumbnail_filename': 'cyber_security_intro.jpg',
                'duration': 10,
                'color': '#312e81' # Deep Indigo
            },
            {
                'title': 'Advanced Defensive Strategies',
                'description': 'Dive deep into structural network defense frameworks, firewalls, intrusion detection systems, log analysis pipelines, and proactive incident response methodologies.',
                'url': 'https://www.w3schools.com/html/movie.mp4',
                'filename': 'defensive_strategies.mp4',
                'thumbnail_filename': 'defensive_strategies.jpg',
                'duration': 3,
                'color': '#064e3b' # Deep Emerald
            },
            {
                'title': 'Secure Coding Principles',
                'description': 'Understand common software vulnerabilities like injections, buffer overflows, and cross-site scripting (XSS). Learn mitigation practices to protect code at compile and runtime.',
                'url': 'https://www.w3schools.com/html/mov_bbb.mp4',
                'filename': 'secure_coding.mp4',
                'thumbnail_filename': 'secure_coding.jpg',
                'duration': 10,
                'color': '#581c87' # Deep Purple
            }
        ]

        # 4. Seed Lessons
        for idx, lesson in enumerate(lessons, start=1):
            self.stdout.write(f"Processing lesson {idx}: {lesson['title']}...")

            # A. Setup video file
            video_path = os.path.join(videos_dir, lesson['filename'])
            if not os.path.exists(video_path) or os.path.getsize(video_path) < 100:
                self.stdout.write(f"  Downloading video from: {lesson['url']}")
                try:
                    # Download video with user agent to avoid bot blocks
                    req = urllib.request.Request(
                        lesson['url'], 
                        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
                    )

                    with urllib.request.urlopen(req) as response, open(video_path, 'wb') as out_file:
                        out_file.write(response.read())
                    self.stdout.write(f"  Saved video: {video_path}")
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f"  Failed downloading video: {e}. Writing mock placeholder file instead."))
                    # Fallback to write an empty mock mp4 file
                    with open(video_path, 'wb') as out_file:
                        out_file.write(b'\x00\x00\x00\x18ftypmp42')

            # B. Generate thumbnail image
            thumb_path = os.path.join(thumbnails_dir, lesson['thumbnail_filename'])
            if not os.path.exists(thumb_path):
                self.stdout.write("  Generating custom thumbnail image...")
                try:
                    img = Image.new('RGB', (640, 360), color=lesson['color'])
                    draw = ImageDraw.Draw(img)
                    
                    # Draw a nice layout title
                    draw.text((40, 140), f"Lesson {idx}", fill="#f8fafc")
                    draw.text((40, 180), lesson['title'], fill="#6366f1")
                    
                    img.save(thumb_path, 'JPEG')
                    self.stdout.write(f"  Saved thumbnail: {thumb_path}")
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f"  Failed generating thumbnail: {e}"))

            # C. Create database entry
            video_file_rel = f"videos/{lesson['filename']}"
            thumb_file_rel = f"thumbnails/{lesson['thumbnail_filename']}"

            # Update or create the Video model
            video, created = Video.objects.update_or_create(
                title=lesson['title'],
                defaults={
                    'description': lesson['description'],
                    'video_file': video_file_rel,
                    'thumbnail': thumb_file_rel,
                    'duration': lesson['duration']
                }
            )

            if created:
                self.stdout.write(self.style.SUCCESS(f"  Created video entry: {video.title}"))
            else:
                self.stdout.write(f"  Updated video entry: {video.title}")

        self.stdout.write(self.style.SUCCESS("Database seeding completed successfully!"))
