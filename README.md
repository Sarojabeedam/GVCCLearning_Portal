# EduShield - Learning Portal with Screenshot Protection & Video Bookmarks

EduShield is a modern, high-fidelity Learning Portal built with Django, Python, HTML5, custom CSS, and JavaScript. It provides a secure space for students to view educational video contents with persistent watch progress tracking, bookmarking functionalities, and robust multi-layered screenshot prevention and deterrence mechanisms.

---

## Technical Stack
- **Backend:** Python (3.12+), Django (5.0+)
- **Database:** SQLite
- **Frontend:** Vanilla HTML5, custom CSS (Dark/Indigo theme), Vanilla JavaScript
- **Utilities:** Pillow (dynamic thumbnail generation), django-cleanup (media lifecycle handling)

---

## Key Features

### 1. Student Dashboard
- **Welcome Section:** Dynamic user welcome header.
- **Continue Watching Section:** Displays videos currently in progress with progress bar indicators and quick resume actions.
- **Lesson Course Grid:** Beautiful grid cards for all lessons showing active statuses (e.g. `New`, `In Progress`, `Completed`) and custom generated thumbnail designs.

### 2. Multi-Layer Screenshot Prevention & Deterrence
To protect educational content from being copied or recorded:
- **Drifting Watermark:** A floating, semi-transparent watermark containing the active student's username and IP address bounces slowly across the video player (similar to the DVD screensaver effect). This makes screenshotted or recorded contents immediately traceable back to the perpetrator.
- **Focus Loss Shield:** The video player immediately pauses and is blurred under a "Content Protected" shield when the browser window loses focus (e.g. when the user clicks off-screen or opens a screenshot/snip tool).
- **Keyboard Shortcuts Blocker:** Detects and intercepts keyboard commands for Developer Tools (`F12`, `Ctrl+Shift+I`, `Ctrl+Shift+J`), View Source (`Ctrl+U`), Save Page (`Ctrl+S`), and Print Page (`Ctrl+P`).
- **Context Menu Blocker:** Disables right-clicks on the video player container to prevent saving or inspecting elements.
- **Print stylesheet:** Prevents page printing or exporting as PDF using CSS `@media print` rules.

### 3. Video Bookmarking System
- **Create Bookmarks:** Students can capture specific timestamps during playback and optionally assign titles/notes (e.g., "02:02 - Initial Setup").
- **Quick Jump:** Clicking any item in the bookmarks list immediately jumps the playhead to that exact timestamp and resumes playback.
- **Sorting:** Bookmarks list is ordered chronologically by timestamp.
- **Management:** Students can easily delete bookmarks directly from the sidebar interface.

### 4. Watch Progress Tracking
- **Auto-Save:** Progress is periodically reported to the backend every 5 seconds, when paused, when seeking, or when the user navigates away from the page.
- **Automatic Completion:** When a student watches up to the final 5 seconds of the video, it is automatically marked as "Completed".

---

## Installation & Local Setup

Follow these steps to get the portal running locally on your machine:

### 1. Create a Python Virtual Environment
```bash
python -m venv .venv
```

### 2. Activate the Virtual Environment
- **On Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
- **On macOS/Linux:**
  ```bash
  source .venv/bin/activate
  ```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run Database Migrations
```bash
python manage.py migrate
```

### 5. Seed the Database
EduShield includes a database seeder that configures default accounts, creates custom thumbnails, downloads sample MP4 files, and populates the database entries.
```bash
python manage.py seed_portal
```

### 6. Run the Test Suite
Ensure everything is correctly configured by running the unit tests:
```bash
python manage.py test
```

### 7. Launch the Local Server
```bash
python manage.py runserver
```
Visit `http://127.0.0.1:8000` in your web browser.

---

## Seeded Accounts

The seeder command creates the following default accounts for testing:

### Student Account (For viewing lessons & bookmarks)
- **Username:** `student`
- **Password:** `student123`

### Administrator Account (For Django Admin)
- **Username:** `admin`
- **Password:** `admin123`
- **Admin Dashboard URL:** `http://127.0.0.1:8000/admin`
