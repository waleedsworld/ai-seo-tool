"""Analytics Service - tracking and reporting."""

import json
from datetime import datetime, timezone
from models.analytics import Analytics
from models.blog import Blog


class AnalyticsService:
    """Handles event tracking and analytics reporting."""

    @staticmethod
    def track_event(event_data):
        """Track a web analytics event."""
        return Analytics.create({
            "blog_id": event_data.get("blog_id", ""),
            "brand_id": event_data.get("brand_id", ""),
            "page_url": event_data.get("page_url", ""),
            "session_id": event_data.get("session_id", ""),
            "event_type": event_data.get("event_type", "pageview"),
            "event_data": json.dumps(event_data.get("event_data", {})) if isinstance(event_data.get("event_data"), dict) else event_data.get("event_data", ""),
            "scroll_depth": str(event_data.get("scroll_depth", "")),
            "click_element": event_data.get("click_element", ""),
            "click_x": str(event_data.get("click_x", "")),
            "click_y": str(event_data.get("click_y", "")),
            "swipe_direction": event_data.get("swipe_direction", ""),
            "time_on_page": str(event_data.get("time_on_page", "")),
            "referrer": event_data.get("referrer", ""),
            "utm_source": event_data.get("utm_source", ""),
            "utm_medium": event_data.get("utm_medium", ""),
            "utm_campaign": event_data.get("utm_campaign", ""),
            "user_agent": event_data.get("user_agent", ""),
            "ip_hash": event_data.get("ip_hash", ""),
            "country": event_data.get("country", ""),
            "city": event_data.get("city", ""),
            "device_type": event_data.get("device_type", ""),
            "browser": event_data.get("browser", ""),
            "os": event_data.get("os", ""),
            "screen_width": str(event_data.get("screen_width", "")),
            "screen_height": str(event_data.get("screen_height", "")),
        })

    @staticmethod
    def track_batch(events):
        """Track multiple events at once."""
        results = []
        for event in events:
            results.append(AnalyticsService.track_event(event))
        return results

    @staticmethod
    def get_dashboard():
        """Get admin dashboard analytics."""
        dashboard = Analytics.get_dashboard()
        blog_stats = Blog.get_stats()
        dashboard["blog_stats"] = blog_stats
        return dashboard

    @staticmethod
    def get_blog_analytics(blog_id):
        """Get analytics for a specific blog."""
        data = Analytics.get_blog_analytics(blog_id)
        blog = Blog.get_by_id(str(blog_id))
        if blog:
            data["title"] = blog.get("title", "")
            data["slug"] = blog.get("slug", "")
        return data

    @staticmethod
    def get_top_blogs(limit=20):
        """Get top blogs by pageviews."""
        df = Analytics._read()
        if df.empty:
            return []
        pageviews = df[df["event_type"] == "pageview"]
        top = pageviews["blog_id"].value_counts().head(limit)

        results = []
        for blog_id, views in top.items():
            blog = Blog.get_by_id(str(blog_id))
            results.append({
                "blog_id": str(blog_id),
                "title": blog.get("title", "") if blog else "",
                "slug": blog.get("slug", "") if blog else "",
                "views": int(views),
            })
        return results

    @staticmethod
    def get_top_locations(limit=20):
        """Get top locations by pageviews."""
        df = Analytics._read()
        if df.empty:
            return []
        pageviews = df[df["event_type"] == "pageview"]
        return pageviews["city"].value_counts().head(limit).to_dict()

    @staticmethod
    def get_top_referrers(limit=20):
        """Get top referrers."""
        df = Analytics._read()
        if df.empty:
            return []
        return df["referrer"].value_counts().head(limit).to_dict()

    @staticmethod
    def get_events_by_type(blog_id=None):
        """Get event counts by type, optionally scoped to one blog."""
        df = Analytics._read()
        if df.empty:
            return {}
        if blog_id:
            df = df[df["blog_id"] == str(blog_id)]
            if df.empty:
                return {}
        return df["event_type"].value_counts().to_dict()

    @staticmethod
    def get_real_time(minutes=5):
        """Get real-time analytics (events in last N minutes)."""
        import pandas as pd
        df = Analytics._read()
        if df.empty:
            return {
                "active_users": 0,
                "events_count": 0,
                "pages_viewed": {},
                "events_by_type": {},
                "interaction_events": 0,
            }

        now = datetime.now(timezone.utc)
        try:
            created_dt = pd.to_datetime(df["created_at"], errors="coerce", utc=True)
            cutoff = now - pd.Timedelta(minutes=minutes)
            recent = df[created_dt >= cutoff]
            recent_interactions = recent[recent["event_type"].isin(
                ["click", "scroll", "swipe", "cta_click", "form_submit", "time_on_page"]
            )]
            return {
                "active_users": recent["session_id"].nunique(),
                "events_count": len(recent),
                "pages_viewed": recent[recent["event_type"] == "pageview"]["page_url"].value_counts().head(10).to_dict(),
                "events_by_type": recent["event_type"].value_counts().head(15).to_dict(),
                "interaction_events": len(recent_interactions),
            }
        except Exception:
            return {
                "active_users": 0,
                "events_count": 0,
                "pages_viewed": {},
                "events_by_type": {},
                "interaction_events": 0,
            }

    @staticmethod
    def _parse_click_event_data(raw):
        """Parse event_data JSON stored on click rows (tag, text, href from blog.js)."""
        if raw is None:
            return {}
        if isinstance(raw, dict):
            return raw
        s = str(raw).strip()
        if not s:
            return {}
        try:
            return json.loads(s)
        except (json.JSONDecodeError, TypeError):
            return {}

    @staticmethod
    def get_heatmap_data(blog_id):
        """Click positions + target metadata for scatter viz and detail table."""
        import pandas as pd

        df = Analytics._read()
        clicks = df[(df["blog_id"] == str(blog_id)) & (df["event_type"] == "click")]
        if clicks.empty:
            return {"clicks": [], "bounds": None, "meta": {"count": 0}}

        records = []
        xs, ys = [], []
        max_sw, max_sh = 0, 0

        for _, row in clicks.iterrows():
            parsed = AnalyticsService._parse_click_event_data(row.get("event_data"))
            cx = float(pd.to_numeric(row.get("click_x"), errors="coerce") or 0)
            cy = float(pd.to_numeric(row.get("click_y"), errors="coerce") or 0)
            xs.append(cx)
            ys.append(cy)

            sw = int(pd.to_numeric(row.get("screen_width"), errors="coerce") or 0)
            sh = int(pd.to_numeric(row.get("screen_height"), errors="coerce") or 0)
            max_sw = max(max_sw, sw)
            max_sh = max(max_sh, sh)

            text_preview = (parsed.get("text") or "").replace("\n", " ").strip()
            if not text_preview and parsed.get("title"):
                text_preview = f"(title) {parsed.get('title', '')}".strip()
            if not text_preview and parsed.get("aria_label"):
                text_preview = f"(aria-label) {parsed.get('aria_label', '')}".strip()
            text_preview = text_preview[:200]
            href = (parsed.get("href") or "")[:800]
            tag = (parsed.get("tag") or "").strip()

            records.append({
                "click_x": cx,
                "click_y": cy,
                "click_element": str(row.get("click_element", "") or ""),
                "target_tag": tag,
                "text_preview": text_preview,
                "link_href": href,
                "screen_width": sw or None,
                "screen_height": sh or None,
                "created_at": str(row.get("created_at", "") or ""),
            })

        pad = 32.0
        min_x, max_x = min(xs) - pad, max(xs) + pad
        min_y, max_y = min(ys) - pad, max(ys) + pad
        if max_x - min_x < 100:
            mid = (min_x + max_x) / 2.0
            min_x, max_x = mid - 200, mid + 200
        if max_y - min_y < 100:
            mid = (min_y + max_y) / 2.0
            min_y, max_y = mid - 200, mid + 200

        bounds = {
            "min_x": float(min_x),
            "max_x": float(max_x),
            "min_y": float(min_y),
            "max_y": float(max_y),
            "ref_width": int(max_sw) if max_sw else None,
            "ref_height": int(max_sh) if max_sh else None,
        }

        return {"clicks": records, "bounds": bounds, "meta": {"count": len(records)}}

    @staticmethod
    def get_scroll_depth_data(blog_id):
        """Get scroll depth distribution for a blog."""
        return Analytics.get_scroll_depth_aggregate(blog_id)

