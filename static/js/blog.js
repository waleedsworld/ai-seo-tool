/**
 * Blog Tracker - Client-side analytics tracking
 * Tracks: pageviews, clicks, scrolls, swipes, time on page, CTAs, etc.
 */
var BlogTracker = (function () {
    var config = {};
    var sessionId = '';
    var startTime = 0;
    var maxScrollDepth = 0;
    var touchStartX = 0;
    var touchStartY = 0;

    function generateSessionId() {
        return 'sess_' + Math.random().toString(36).substr(2, 16) + '_' + Date.now();
    }

    function getDeviceType() {
        var ua = navigator.userAgent;
        if (/tablet|ipad|playbook|silk/i.test(ua)) return 'tablet';
        if (/mobile|iphone|ipod|android|blackberry|opera mini|iemobile/i.test(ua)) return 'mobile';
        return 'desktop';
    }

    function getBrowser() {
        var ua = navigator.userAgent;
        if (ua.indexOf('Chrome') > -1 && ua.indexOf('Edg') === -1) return 'Chrome';
        if (ua.indexOf('Safari') > -1 && ua.indexOf('Chrome') === -1) return 'Safari';
        if (ua.indexOf('Firefox') > -1) return 'Firefox';
        if (ua.indexOf('Edg') > -1) return 'Edge';
        return 'Other';
    }

    function getOS() {
        var ua = navigator.userAgent;
        if (ua.indexOf('Win') > -1) return 'Windows';
        if (ua.indexOf('Mac') > -1) return 'macOS';
        if (ua.indexOf('Linux') > -1) return 'Linux';
        if (ua.indexOf('Android') > -1) return 'Android';
        if (ua.indexOf('iPhone') > -1 || ua.indexOf('iPad') > -1) return 'iOS';
        return 'Other';
    }

    function getUTMParams() {
        var params = new URLSearchParams(window.location.search);
        return {
            utm_source: params.get('utm_source') || '',
            utm_medium: params.get('utm_medium') || '',
            utm_campaign: params.get('utm_campaign') || ''
        };
    }

    function sendEvent(eventType, extraData) {
        if (!config.trackingEndpoint) return;

        var utm = getUTMParams();
        var payload = {
            blog_id: config.blogId || '',
            brand_id: config.brandId || '',
            page_url: config.pageUrl || window.location.href,
            session_id: sessionId,
            event_type: eventType,
            referrer: document.referrer || '',
            utm_source: utm.utm_source,
            utm_medium: utm.utm_medium,
            utm_campaign: utm.utm_campaign,
            device_type: getDeviceType(),
            browser: getBrowser(),
            os: getOS(),
            screen_width: String(window.screen.width),
            screen_height: String(window.screen.height)
        };

        if (extraData) {
            for (var key in extraData) {
                payload[key] = extraData[key];
            }
        }

        // Use sendBeacon if available (for unload events), else fetch
        var body = JSON.stringify(payload);
        if (eventType === 'time_on_page' && navigator.sendBeacon) {
            navigator.sendBeacon(config.trackingEndpoint, body);
        } else {
            fetch(config.trackingEndpoint, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: body,
                keepalive: true
            }).catch(function () { /* silent fail */ });
        }
    }

    function trackScroll() {
        var scrollTop = window.pageYOffset || document.documentElement.scrollTop;
        var docHeight = document.documentElement.scrollHeight - document.documentElement.clientHeight;
        var scrollPercent = Math.round((scrollTop / docHeight) * 100);

        if (scrollPercent > maxScrollDepth) {
            maxScrollDepth = scrollPercent;

            // Send at 25%, 50%, 75%, 100% milestones
            if ([25, 50, 75, 100].indexOf(scrollPercent) > -1) {
                sendEvent('scroll', { scroll_depth: String(scrollPercent) });
            }
        }
    }

    function trackClick(e) {
        var target = e.target;
        var tagName = (target.tagName || '').toUpperCase();
        var className = target.className || '';
        var id = target.id || '';
        var text = (target.innerText || '').trim().substring(0, 120);
        var href = target.href || '';
        var element = tagName + (id ? '#' + id : '') + (className ? '.' + String(className).split(' ')[0] : '');
        if (tagName === 'A' && (text || href)) {
            var hint = text || href;
            element = 'A: ' + hint.substring(0, 60) + (hint.length > 60 ? '…' : '');
        } else if (tagName === 'BUTTON' || tagName === 'INPUT') {
            var lab = text || target.getAttribute('aria-label') || target.getAttribute('name') || target.type || '';
            if (lab) element = tagName + ': ' + String(lab).substring(0, 60);
        }

        sendEvent('click', {
            click_element: element,
            click_x: String(e.clientX),
            click_y: String(e.clientY),
            event_data: JSON.stringify({
                tag: tagName,
                text: text,
                href: href,
                title: (target.getAttribute && target.getAttribute('title')) || '',
                aria_label: (target.getAttribute && target.getAttribute('aria-label')) || ''
            })
        });

        // Track CTA clicks specifically
        if (target.closest && (target.closest('.cta') || target.closest('[data-cta]') || tagName === 'BUTTON')) {
            sendEvent('cta_click', {
                click_element: element,
                event_data: JSON.stringify({ text: text, href: target.href || '' })
            });
        }
    }

    function trackSwipe() {
        document.addEventListener('touchstart', function (e) {
            touchStartX = e.touches[0].clientX;
            touchStartY = e.touches[0].clientY;
        }, { passive: true });

        document.addEventListener('touchend', function (e) {
            var deltaX = e.changedTouches[0].clientX - touchStartX;
            var deltaY = e.changedTouches[0].clientY - touchStartY;
            var minSwipe = 50;

            if (Math.abs(deltaX) > minSwipe || Math.abs(deltaY) > minSwipe) {
                var direction;
                if (Math.abs(deltaX) > Math.abs(deltaY)) {
                    direction = deltaX > 0 ? 'right' : 'left';
                } else {
                    direction = deltaY > 0 ? 'down' : 'up';
                }
                sendEvent('swipe', { swipe_direction: direction });
            }
        }, { passive: true });
    }

    function trackTimeOnPage() {
        window.addEventListener('beforeunload', function () {
            var timeSpent = Math.round((Date.now() - startTime) / 1000);
            sendEvent('time_on_page', {
                time_on_page: String(timeSpent),
                scroll_depth: String(maxScrollDepth)
            });
        });

        // Also send periodic pings every 30s
        setInterval(function () {
            var timeSpent = Math.round((Date.now() - startTime) / 1000);
            if (timeSpent > 0 && timeSpent % 30 === 0) {
                sendEvent('heartbeat', {
                    time_on_page: String(timeSpent),
                    scroll_depth: String(maxScrollDepth)
                });
            }
        }, 30000);
    }

    function trackVisibility() {
        document.addEventListener('visibilitychange', function () {
            if (document.hidden) {
                sendEvent('tab_hidden', {
                    time_on_page: String(Math.round((Date.now() - startTime) / 1000))
                });
            } else {
                sendEvent('tab_visible', {});
            }
        });
    }

    function trackCopy() {
        document.addEventListener('copy', function () {
            var selected = window.getSelection().toString().substring(0, 200);
            sendEvent('copy', { event_data: JSON.stringify({ copied_text: selected }) });
        });
    }

    function trackPrint() {
        window.addEventListener('beforeprint', function () {
            sendEvent('print', {});
        });
    }

    return {
        init: function (opts) {
            config = opts || {};
            sessionId = generateSessionId();
            startTime = Date.now();

            // Track pageview
            sendEvent('pageview', {});

            // Set up all trackers
            window.addEventListener('scroll', trackScroll, { passive: true });
            document.addEventListener('click', trackClick);
            trackSwipe();
            trackTimeOnPage();
            trackVisibility();
            trackCopy();
            trackPrint();
        }
    };
})();

