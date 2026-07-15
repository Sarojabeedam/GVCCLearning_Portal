import json
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from portal.models import Video, Bookmark, WatchProgress

class LearningPortalTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Create a test student
        self.username = "teststudent"
        self.password = "studentpass123"
        self.user = User.objects.create_user(
            username=self.username, 
            email="teststudent@example.com", 
            password=self.password
        )
        
        # Create a test video
        self.video = Video.objects.create(
            title="Introduction to Cyber Security Test",
            description="Testing description details",
            video_file="videos/test.mp4",
            duration=60
        )

    # ==========================================================================
    # 1. Authentication & Navigation Tests
    # ==========================================================================
    def test_anonymous_user_redirected_to_login(self):
        """Verify that pages require user authentication."""
        dashboard_url = reverse('dashboard')
        response = self.client.get(dashboard_url)
        self.assertRedirects(response, f"/login/?next={dashboard_url}")

        detail_url = reverse('video_detail', args=[self.video.id])
        response = self.client.get(detail_url)
        self.assertRedirects(response, f"/login/?next={detail_url}")

    def test_student_login(self):
        """Test authentication flow."""
        login_url = reverse('login')
        response = self.client.post(login_url, {
            'username': self.username,
            'password': self.password
        })
        self.assertRedirects(response, reverse('dashboard'))

    def test_student_signup(self):
        """Test registration flow."""
        signup_url = reverse('signup')
        # Django's UserCreationForm standard validation
        response = self.client.post(signup_url, {
            'username': 'newstudent',
            'password1': 'secureshadow_99_pw',
            'password2': 'secureshadow_99_pw'
        })
        # Check if user is created and redirected to dashboard
        self.assertTrue(User.objects.filter(username='newstudent').exists())

    # ==========================================================================
    # 2. Page Render & Context Tests
    # ==========================================================================
    def test_dashboard_renders_for_logged_in_user(self):
        """Test dashboard loads courses and progress info."""
        self.client.login(username=self.username, password=self.password)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'portal/dashboard.html')
        self.assertContains(response, self.video.title)

    def test_video_detail_renders_with_progress_setup(self):
        """Test detailed course viewer and initial progress generation."""
        self.client.login(username=self.username, password=self.password)
        
        detail_url = reverse('video_detail', args=[self.video.id])
        response = self.client.get(detail_url)
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'portal/video_detail.html')
        
        # Verify watch progress model was automatically initialized
        progress_exists = WatchProgress.objects.filter(user=self.user, video=self.video).exists()
        self.assertTrue(progress_exists)

    # ==========================================================================
    # 3. Bookmark CRUD Endpoint Tests
    # ==========================================================================
    def test_create_bookmark_via_api(self):
        """Test creating a bookmark using JSON post request."""
        self.client.login(username=self.username, password=self.password)
        
        url = reverse('save_bookmark')
        payload = {
            'video_id': self.video.id,
            'timestamp': 14.5,
            'name': 'Key Concept'
        }
        
        response = self.client.post(
            url, 
            data=json.dumps(payload), 
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        
        # Confirm object exists in DB
        bookmark = Bookmark.objects.get(id=data['bookmark']['id'])
        self.assertEqual(bookmark.user, self.user)
        self.assertEqual(bookmark.video, self.video)
        self.assertEqual(bookmark.timestamp, 14.5)
        self.assertEqual(bookmark.name, 'Key Concept')

    def test_delete_bookmark_via_api(self):
        """Test deleting a bookmark using JSON post request."""
        self.client.login(username=self.username, password=self.password)
        
        # Create a bookmark first
        bookmark = Bookmark.objects.create(
            user=self.user,
            video=self.video,
            name='Temporary Bookmark',
            timestamp=25.0
        )
        
        url = reverse('delete_bookmark')
        payload = {
            'bookmark_id': bookmark.id
        }
        
        response = self.client.post(
            url, 
            data=json.dumps(payload), 
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        
        # Check database
        self.assertFalse(Bookmark.objects.filter(id=bookmark.id).exists())

    # ==========================================================================
    # 4. Progress Sync Endpoint Tests
    # ==========================================================================
    def test_update_progress_sync(self):
        """Test periodically saving user's playback position."""
        self.client.login(username=self.username, password=self.password)
        
        url = reverse('update_progress')
        payload = {
            'video_id': self.video.id,
            'timestamp': 45.2
        }
        
        response = self.client.post(
            url, 
            data=json.dumps(payload), 
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        
        # Verify database record
        progress = WatchProgress.objects.get(user=self.user, video=self.video)
        self.assertEqual(progress.timestamp, 45.2)
        self.assertFalse(progress.is_completed)

    def test_update_progress_auto_complete(self):
        """Verify video completion is auto-triggered near the end."""
        self.client.login(username=self.username, password=self.password)
        
        url = reverse('update_progress')
        # Video duration is 60s, checking at 58s (within 5s buffer)
        payload = {
            'video_id': self.video.id,
            'timestamp': 58.0
        }
        
        response = self.client.post(
            url, 
            data=json.dumps(payload), 
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        self.assertTrue(data['progress']['is_completed'])
        
        # Check database record
        progress = WatchProgress.objects.get(user=self.user, video=self.video)
        self.assertTrue(progress.is_completed)
