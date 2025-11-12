// Reusable Notification System

// Notification queue to handle multiple notifications
let notificationQueue = [];
let isShowingNotification = false;

/**
 * Show a notification pop-up
 * @param {Object} options - Notification options
 * @param {string} options.type - Type: 'success', 'error', 'warning', 'info'
 * @param {string} options.title - Notification title
 * @param {string} options.message - Notification message
 * @param {number} options.duration - Auto-dismiss duration in ms (default: 5000)
 * @param {boolean} options.dismissible - Show close button (default: true)
 */
function showNotification(options) {
    const {
        type = 'info',
        title = 'Notification',
        message = '',
        duration = 5000,
        dismissible = true
    } = options;

    // Create notification container if it doesn't exist
    let container = document.getElementById('notification-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'notification-container';
        container.className = 'notification-container';
        document.body.appendChild(container);
    }

    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    
    // Get icon based on type
    const icons = {
        success: '<i class="fas fa-check-circle"></i>',
        error: '<i class="fas fa-times-circle"></i>',
        warning: '<i class="fas fa-exclamation-triangle"></i>',
        info: '<i class="fas fa-info-circle"></i>'
    };

    notification.innerHTML = `
        <div class="notification-icon">
            ${icons[type] || icons.info}
        </div>
        <div class="notification-content">
            <div class="notification-title">${escapeHtml(title)}</div>
            <div class="notification-message">${escapeHtml(message)}</div>
        </div>
        ${dismissible ? '<button class="notification-close" aria-label="Close">&times;</button>' : ''}
        <div class="notification-progress" style="animation-duration: ${duration}ms;"></div>
    `;

    // Add to container
    container.appendChild(notification);

    // Close button handler
    if (dismissible) {
        const closeBtn = notification.querySelector('.notification-close');
        closeBtn.addEventListener('click', () => {
            dismissNotification(notification);
        });
    }

    // Auto-dismiss
    if (duration > 0) {
        setTimeout(() => {
            dismissNotification(notification);
        }, duration);
    }

    // Play sound (optional)
    playNotificationSound(type);

    return notification;
}

/**
 * Dismiss a notification
 */
function dismissNotification(notification) {
    if (!notification || !notification.parentNode) return;
    
    notification.classList.add('slide-out');
    setTimeout(() => {
        if (notification.parentNode) {
            notification.parentNode.removeChild(notification);
        }
    }, 300);
}

/**
 * Show modal notification (for important alerts)
 */
function showNotificationModal(options) {
    const {
        type = 'info',
        title = 'Notification',
        message = '',
        details = '',
        buttons = []
    } = options;

    // Create overlay
    const overlay = document.createElement('div');
    overlay.className = 'notification-modal-overlay';
    
    // Create modal
    const modal = document.createElement('div');
    modal.className = 'notification-modal';
    
    const icons = {
        success: '<i class="fas fa-check-circle text-success"></i>',
        error: '<i class="fas fa-times-circle text-danger"></i>',
        warning: '<i class="fas fa-exclamation-triangle text-warning"></i>',
        info: '<i class="fas fa-info-circle text-primary"></i>'
    };

    modal.innerHTML = `
        <div class="notification-modal-header">
            <div class="d-flex align-items-center gap-3">
                <div style="font-size: 24px;">${icons[type] || icons.info}</div>
                <div class="notification-modal-title">${escapeHtml(title)}</div>
            </div>
            <button class="notification-modal-close" aria-label="Close">&times;</button>
        </div>
        <div class="notification-modal-body">
            <p class="mb-3">${escapeHtml(message)}</p>
            ${details ? `<div class="alert alert-light">${escapeHtml(details)}</div>` : ''}
        </div>
        <div class="notification-modal-footer">
            ${buttons.map(btn => `
                <button class="btn btn-${btn.class || 'primary'}" onclick="${btn.onclick || ''}">
                    ${escapeHtml(btn.text)}
                </button>
            `).join('')}
            ${buttons.length === 0 ? '<button class="btn btn-primary" onclick="closeNotificationModal()">OK</button>' : ''}
        </div>
    `;

    overlay.appendChild(modal);
    document.body.appendChild(overlay);

    // Close handlers
    const closeBtn = modal.querySelector('.notification-modal-close');
    closeBtn.addEventListener('click', closeNotificationModal);
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
            closeNotificationModal();
        }
    });

    // Store reference
    window.currentNotificationModal = overlay;

    return overlay;
}

/**
 * Close notification modal
 */
function closeNotificationModal() {
    const modal = window.currentNotificationModal;
    if (modal) {
        modal.style.animation = 'fadeOut 0.2s ease-out';
        setTimeout(() => {
            if (modal.parentNode) {
                modal.parentNode.removeChild(modal);
            }
            window.currentNotificationModal = null;
        }, 200);
    }
}

/**
 * Play notification sound
 */
function playNotificationSound(type) {
    // Check if sounds are enabled (can be stored in localStorage)
    const soundsEnabled = localStorage.getItem('notificationSounds') !== 'false';
    if (!soundsEnabled) return;

    // Create audio context for simple beep sounds
    try {
        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const oscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);

        // Different frequencies for different types
        const frequencies = {
            success: 800,
            error: 400,
            warning: 600,
            info: 500
        };

        oscillator.frequency.value = frequencies[type] || 500;
        oscillator.type = 'sine';
        gainNode.gain.setValueAtTime(0.1, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.2);

        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.2);
    } catch (e) {
        // Audio not supported or error
        console.log('Audio notification not available');
    }
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Update notification badge count
 */
function updateNotificationBadge(count) {
    const badge = document.getElementById('notification-badge-count');
    if (badge) {
        if (count > 0) {
            badge.textContent = count > 99 ? '99+' : count;
            badge.style.display = 'block';
        } else {
            badge.style.display = 'none';
        }
    }
}

/**
 * Load notification count via AJAX
 */
function loadNotificationCount() {
    fetch('/student/notifications/unread')
        .then(response => response.json())
        .then(data => {
            if (data.count !== undefined) {
                updateNotificationBadge(data.count);
            }
        })
        .catch(error => {
            console.error('Error loading notification count:', error);
        });
}

// Auto-load notification count on page load
document.addEventListener('DOMContentLoaded', function() {
    // Load notification count if on student pages
    if (window.location.pathname.includes('/student')) {
        loadNotificationCount();
        // Refresh every 30 seconds
        setInterval(loadNotificationCount, 30000);
    }
});

// Export for use in other scripts
window.showNotification = showNotification;
window.showNotificationModal = showNotificationModal;
window.closeNotificationModal = closeNotificationModal;
window.updateNotificationBadge = updateNotificationBadge;

