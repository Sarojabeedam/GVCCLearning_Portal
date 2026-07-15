document.addEventListener('DOMContentLoaded', () => {
    // 1. DOM Elements
    const video = document.getElementById('main-video-player');
    const securityWrapper = document.getElementById('video-security-wrapper');
    const watermark = document.getElementById('video-watermark');
    const securityOverlay = document.getElementById('security-overlay');
    const btnResumeFocus = document.getElementById('btn-resume-focus');
    
    const sidebarProgressBar = document.getElementById('sidebar-progress-bar');
    const progressPercentageLabel = document.getElementById('progress-percentage-label');
    const progressStatusBadge = document.getElementById('progress-status-badge');
    
    const btnAddBookmarkTrigger = document.getElementById('btn-add-bookmark-trigger');
    const btnCurrentTimeLabel = document.getElementById('btn-current-time');
    const bookmarkFormBox = document.getElementById('bookmark-form-box');
    const bookmarkNameInput = document.getElementById('bookmark-name-input');
    const bookmarkTimestampLabel = document.getElementById('bookmark-timestamp-label');
    const btnBookmarkCancel = document.getElementById('btn-bookmark-cancel');
    const btnBookmarkSave = document.getElementById('btn-bookmark-save');
    
    const bookmarkList = document.getElementById('bookmark-list');
    const bookmarkCountBadge = document.getElementById('bookmark-count-badge');
    const emptyBookmarksMsg = document.getElementById('empty-bookmarks-msg');

    // Configuration from backend
    const config = window.portalConfig || {};
    let lastSavedTime = 0;
    let progressTimer = null;
    let bookmarkTime = 0; // The time captured for bookmarking

    if (!video) return;

    // Helper: Format seconds into MM:SS
    function formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = Math.floor(seconds % 60);
        return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }

    // Helper: Get CSRF token
    function getCsrfToken() {
        const meta = document.querySelector('meta[name="csrf-token"]');
        return meta ? meta.getAttribute('content') : '';
    }

    // ==========================================================================
    // 2. Playback Synchronization & Auto-saving watch progress
    // ==========================================================================
    
    // Seek to previous watch position once metadata loads
    video.addEventListener('loadedmetadata', () => {
        if (config.initialTimestamp && config.initialTimestamp > 0) {
            // Only seek if it is less than duration (with a small buffer)
            if (config.initialTimestamp < video.duration - 2) {
                video.currentTime = config.initialTimestamp;
            }
        }
    });

    // Throttled watch progress save
    function saveProgress() {
        const currentTime = video.currentTime;
        // Don't save if there's no major change (less than 1s difference) to save database writes
        if (Math.abs(currentTime - lastSavedTime) < 1) return;

        lastSavedTime = currentTime;

        fetch(config.updateProgressUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                video_id: config.videoId,
                timestamp: currentTime
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                // Update Sidebar Indicators
                const pct = data.progress.percentage;
                if (sidebarProgressBar) sidebarProgressBar.style.width = `${pct}%`;
                if (progressPercentageLabel) progressPercentageLabel.textContent = `${pct}% Watched`;
                
                if (progressStatusBadge) {
                    if (data.progress.is_completed) {
                        progressStatusBadge.textContent = 'Completed';
                        progressStatusBadge.className = 'progress-badge completed';
                    } else {
                        progressStatusBadge.textContent = 'In Progress';
                        progressStatusBadge.className = 'progress-badge in-progress';
                    }
                }
            }
        })
        .catch(err => console.error("Error saving progress:", err));
    }

    // Trigger progress report on intervals, pauses, and seeks
    video.addEventListener('play', () => {
        progressTimer = setInterval(saveProgress, 5000); // Save every 5 seconds
    });

    video.addEventListener('pause', () => {
        clearInterval(progressTimer);
        saveProgress();
    });

    video.addEventListener('seeking', saveProgress);

    // Save final progress when navigating away
    window.addEventListener('beforeunload', () => {
        saveProgress();
    });
    
    // Periodically update the "Bookmark Current Time" trigger label
    video.addEventListener('timeupdate', () => {
        btnCurrentTimeLabel.textContent = formatTime(video.currentTime);
    });

    // ==========================================================================
    // 3. Screenshot Protection & Anti-Leaking Measures
    // ==========================================================================

    // Focus Loss Protection (Blur & Pause)
    function triggerSecurityOverlay() {
        if (!video.paused) {
            video.pause();
        }
        securityOverlay.style.display = 'flex';
    }

    function removeSecurityOverlay() {
        securityOverlay.style.display = 'none';
        video.focus();
    }

    window.addEventListener('blur', () => {
        triggerSecurityOverlay();
    });

    btnResumeFocus.addEventListener('click', (e) => {
        e.stopPropagation();
        removeSecurityOverlay();
        video.play().catch(err => console.log("Playback resume rejected:", err));
    });

    // Right-Click Context Menu Prevention on the video component
    securityWrapper.addEventListener('contextmenu', (e) => {
        e.preventDefault();
        return false;
    });

    // Keyboard Shortcuts Blocker (F12, Inspect, Save, Print)
    document.addEventListener('keydown', (e) => {
        // Block F12
        if (e.key === 'F12') {
            e.preventDefault();
            triggerSecurityOverlay();
            return false;
        }

        // Block Ctrl+Shift+I / Ctrl+Shift+J (DevTools)
        if (e.ctrlKey && e.shiftKey && (e.key === 'I' || e.key === 'i' || e.key === 'J' || e.key === 'j')) {
            e.preventDefault();
            triggerSecurityOverlay();
            return false;
        }

        // Block Ctrl+U (View Source)
        if (e.ctrlKey && (e.key === 'U' || e.key === 'u')) {
            e.preventDefault();
            triggerSecurityOverlay();
            return false;
        }

        // Block Ctrl+S (Save Page)
        if (e.ctrlKey && (e.key === 'S' || e.key === 's')) {
            e.preventDefault();
            return false;
        }

        // Block Ctrl+P (Print Page)
        if (e.ctrlKey && (e.key === 'P' || e.key === 'p')) {
            e.preventDefault();
            return false;
        }

        // Discourage PrintScreen
        if (e.key === 'PrintScreen') {
            triggerSecurityOverlay();
            // Clear clipboard to deter screenshots if possible (limited browser support)
            navigator.clipboard.writeText("Protected Content");
        }
    });

    // Monitor for clipboard copying activity (clearing content)
    document.addEventListener('copy', (e) => {
        e.preventDefault();
        alert("Copying content from this learning portal is restricted.");
    });

    // ==========================================================================
    // 4. Moving Watermark Algorithm (DVD Screensaver Drift Bounce)
    // ==========================================================================
    if (watermark) {
        let posX = Math.random() * 50; // Initial percentage coordinates
        let posY = Math.random() * 50;
        let velX = 0.15; // Velocity increments
        let velY = 0.2;

        function animateWatermark() {
            const wrapperWidth = securityWrapper.clientWidth;
            const wrapperHeight = securityWrapper.clientHeight;
            const markWidth = watermark.clientWidth;
            const markHeight = watermark.clientHeight;

            // Convert velocity to actual pixels for computation
            let pxX = (posX / 100) * wrapperWidth;
            let pxY = (posY / 100) * wrapperHeight;

            pxX += velX * 5; // Scaling velocity speed
            pxY += velY * 5;

            // Boundary collision handling
            if (pxX <= 0) {
                pxX = 0;
                velX = -velX;
            } else if (pxX + markWidth >= wrapperWidth) {
                pxX = wrapperWidth - markWidth;
                velX = -velX;
            }

            if (pxY <= 0) {
                pxY = 0;
                velY = -velY;
            } else if (pxY + markHeight >= wrapperHeight) {
                pxY = wrapperHeight - markHeight;
                velY = -velY;
            }

            // Convert back to percentages to handle window resizing nicely
            posX = (pxX / wrapperWidth) * 100;
            posY = (pxY / wrapperHeight) * 100;

            watermark.style.left = `${posX}%`;
            watermark.style.top = `${posY}%`;

            requestAnimationFrame(animateWatermark);
        }

        // Start drifting once metadata loads and size is resolved
        video.addEventListener('loadeddata', () => {
            setTimeout(animateWatermark, 1000);
        });
    }

    // ==========================================================================
    // 5. Bookmark Interactions (Create, Jump, Delete)
    // ==========================================================================

    // Trigger Bookmarking inputs
    btnAddBookmarkTrigger.addEventListener('click', () => {
        // Pause the video to let user type a title comfortably
        if (!video.paused) {
            video.pause();
        }
        
        bookmarkTime = video.currentTime;
        bookmarkTimestampLabel.textContent = formatTime(bookmarkTime);
        bookmarkFormBox.style.display = 'flex';
        bookmarkNameInput.focus();
    });

    // Cancel Bookmark Creation
    btnBookmarkCancel.addEventListener('click', () => {
        bookmarkFormBox.style.display = 'none';
        bookmarkNameInput.value = '';
    });

    // Save Bookmark AJAX API
    btnBookmarkSave.addEventListener('click', () => {
        const bookmarkName = bookmarkNameInput.value.trim();

        fetch(config.saveBookmarkUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                video_id: config.videoId,
                timestamp: bookmarkTime,
                name: bookmarkName
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const bm = data.bookmark;
                
                // Hide empty state if first bookmark
                if (emptyBookmarksMsg) {
                    emptyBookmarksMsg.style.display = 'none';
                }

                // Create new list item
                const li = document.createElement('li');
                li.className = 'bookmark-item';
                li.setAttribute('data-id', bm.id);
                li.setAttribute('data-timestamp', bm.timestamp);
                li.id = `bookmark-item-${bm.id}`;
                li.innerHTML = `
                    <div class="bookmark-click-area" title="Click to jump to ${bm.formatted}">
                        <i class="fa-solid fa-play bookmark-play-icon"></i>
                        <div class="bookmark-details">
                            <span class="bookmark-title">${bm.name || "Unnamed Bookmark"}</span>
                            <span class="bookmark-time">${bm.formatted}</span>
                        </div>
                    </div>
                    <button class="bookmark-delete-btn" data-id="${bm.id}" title="Delete bookmark">
                        <i class="fa-solid fa-trash-can"></i>
                    </button>
                `;

                // Add event listeners on new elements
                li.querySelector('.bookmark-click-area').addEventListener('click', () => {
                    video.currentTime = bm.timestamp;
                    video.play().catch(err => console.log(err));
                });

                li.querySelector('.bookmark-delete-btn').addEventListener('click', (e) => {
                    e.stopPropagation();
                    deleteBookmark(bm.id);
                });

                // Append to list, maintaining timestamp ordering
                const items = bookmarkList.querySelectorAll('.bookmark-item');
                let inserted = false;
                for (let item of items) {
                    const itemTs = parseFloat(item.getAttribute('data-timestamp'));
                    if (bm.timestamp < itemTs) {
                        bookmarkList.insertBefore(li, item);
                        inserted = true;
                        break;
                    }
                }
                if (!inserted) {
                    bookmarkList.appendChild(li);
                }

                // Reset and Close Form
                bookmarkFormBox.style.display = 'none';
                bookmarkNameInput.value = '';
                
                // Update Count Badge
                updateBookmarkCount();
            } else {
                alert("Failed to save bookmark: " + (data.error || "Unknown error"));
            }
        })
        .catch(err => console.error("Error saving bookmark:", err));
    });

    // Delete Bookmark AJAX API
    function deleteBookmark(bookmarkId) {
        fetch(config.deleteBookmarkUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                bookmark_id: bookmarkId
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const item = document.getElementById(`bookmark-item-${bookmarkId}`);
                if (item) {
                    item.remove();
                }
                
                // Update count and show empty state if necessary
                updateBookmarkCount();
            } else {
                alert("Failed to delete bookmark: " + (data.error || "Unknown error"));
            }
        })
        .catch(err => console.error("Error deleting bookmark:", err));
    }

    // Update Bookmark Counter badge
    function updateBookmarkCount() {
        const count = bookmarkList.querySelectorAll('.bookmark-item').length;
        if (bookmarkCountBadge) {
            bookmarkCountBadge.textContent = count;
        }

        if (count === 0 && emptyBookmarksMsg) {
            emptyBookmarksMsg.style.display = 'flex';
        }
    }

    // Attach Click Handlers to pre-rendered bookmarks
    document.querySelectorAll('.bookmark-item').forEach(item => {
        const clickArea = item.querySelector('.bookmark-click-area');
        const deleteBtn = item.querySelector('.bookmark-delete-btn');
        const ts = parseFloat(item.getAttribute('data-timestamp'));
        const id = parseInt(item.getAttribute('data-id'));

        if (clickArea) {
            clickArea.addEventListener('click', () => {
                video.currentTime = ts;
                video.play().catch(err => console.log(err));
            });
        }

        if (deleteBtn) {
            deleteBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                deleteBookmark(id);
            });
        }
    });

});
