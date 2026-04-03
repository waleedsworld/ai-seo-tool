from models.base_model import BaseModel


def _aggregate_scroll_depth_from_scrolls(scrolls_df):
    """Build scroll-depth milestone counts from a dataframe of scroll events only."""
    import pandas as pd

    if scrolls_df.empty:
        return {
            "avg_depth": 0.0,
            "max_depth": 0.0,
            "25_pct_reached": 0,
            "50_pct_reached": 0,
            "75_pct_reached": 0,
            "100_pct_reached": 0,
            "total_scroll_events": 0,
        }

    depths = pd.to_numeric(scrolls_df["scroll_depth"], errors="coerce").dropna()
    if depths.empty:
        return {
            "avg_depth": 0.0,
            "max_depth": 0.0,
            "25_pct_reached": 0,
            "50_pct_reached": 0,
            "75_pct_reached": 0,
            "100_pct_reached": 0,
            "total_scroll_events": 0,
        }

    return {
        "avg_depth": round(float(depths.mean()), 1),
        "max_depth": round(float(depths.max()), 1),
        "25_pct_reached": int(len(depths[depths >= 25])),
        "50_pct_reached": int(len(depths[depths >= 50])),
        "75_pct_reached": int(len(depths[depths >= 75])),
        "100_pct_reached": int(len(depths[depths >= 100])),
        "total_scroll_events": int(len(depths)),
    }


class Analytics(BaseModel):
    CSV_FILE = "analytics.csv"
    COLUMNS = [
        "id", "blog_id", "brand_id", "page_url", "session_id",
        "event_type",  # pageview, click, scroll, swipe, time_on_page, bounce, cta_click, form_submit, video_play, share, print, copy, hover, focus, resize
        "event_data",  # JSON with event-specific data
        "scroll_depth",  # percentage 0-100
        "click_element", "click_x", "click_y",
        "swipe_direction",  # up, down, left, right
        "time_on_page",  # seconds
        "referrer", "utm_source", "utm_medium", "utm_campaign",
        "user_agent", "ip_hash", "country", "city",
        "device_type",  # mobile, desktop, tablet
        "browser", "os",
        "screen_width", "screen_height",
        "created_at", "updated_at",
    ]
    SEARCHABLE = ["page_url", "event_type", "referrer", "country", "city"]
    SORTABLE = ["created_at", "event_type"]

    @classmethod
    def get_scroll_depth_aggregate(cls, blog_id):
        """Scroll-depth milestones for one blog (same shape as site-wide funnel)."""
        df = cls._read()
        if df.empty:
            return _aggregate_scroll_depth_from_scrolls(df.iloc[0:0])
        scrolls = df[(df["event_type"] == "scroll") & (df["blog_id"] == str(blog_id))]
        return _aggregate_scroll_depth_from_scrolls(scrolls)

    @classmethod
    def get_by_blog(cls, blog_id):
        return cls.get_by_field("blog_id", blog_id)

    @classmethod
    def get_dashboard(cls):
        """Get dashboard analytics."""
        import pandas as pd
        df = cls._read()
        if df.empty:
            return {
                "total_events": 0, "total_pageviews": 0,
                "total_clicks": 0, "total_scrolls": 0,
                "total_swipes": 0,
                "unique_sessions": 0,
                "top_pages": [], "top_referrers": [],
                "device_breakdown": {}, "country_breakdown": {},
                "events_by_type": {},
                "swipe_by_direction": {},
                "site_wide_scroll_depth": _aggregate_scroll_depth_from_scrolls(
                    df[df["event_type"] == "scroll"]
                ),
            }

        pageviews = df[df["event_type"] == "pageview"]
        clicks = df[df["event_type"] == "click"]
        scrolls = df[df["event_type"] == "scroll"]
        swipes = df[df["event_type"] == "swipe"]

        swipe_dirs = {}
        if not swipes.empty and "swipe_direction" in swipes.columns:
            swipe_dirs = swipes[swipes["swipe_direction"].astype(str).str.len() > 0]["swipe_direction"].value_counts().to_dict()

        return {
            "total_events": len(df),
            "total_pageviews": len(pageviews),
            "total_clicks": len(clicks),
            "total_scrolls": len(scrolls),
            "total_swipes": len(swipes),
            "unique_sessions": df["session_id"].nunique(),
            "top_pages": pageviews["page_url"].value_counts().head(20).to_dict(),
            "top_referrers": df["referrer"].value_counts().head(20).to_dict(),
            "device_breakdown": df["device_type"].value_counts().to_dict(),
            "country_breakdown": df["country"].value_counts().head(20).to_dict(),
            "events_by_type": df["event_type"].value_counts().to_dict(),
            "swipe_by_direction": swipe_dirs,
            "site_wide_scroll_depth": _aggregate_scroll_depth_from_scrolls(scrolls),
        }

    @classmethod
    def get_blog_analytics(cls, blog_id):
        """Detailed analytics for a specific blog."""
        import pandas as pd
        df = cls._read()
        blog_df = df[df["blog_id"] == str(blog_id)]
        if blog_df.empty:
            return {
                "blog_id": blog_id, "total_events": 0,
                "pageviews": 0, "unique_visitors": 0,
                "avg_time_on_page": 0, "avg_scroll_depth": 0,
                "clicks": 0, "swipes": 0, "scroll_events": 0,
                "swipe_by_direction": {},
                "scroll_depth_funnel": _aggregate_scroll_depth_from_scrolls(
                    blog_df[blog_df["event_type"] == "scroll"]
                ),
                "events_timeline": [],
            }

        pageviews = blog_df[blog_df["event_type"] == "pageview"]
        time_events = blog_df[blog_df["event_type"] == "time_on_page"]
        scroll_events = blog_df[blog_df["event_type"] == "scroll"]
        swipe_events = blog_df[blog_df["event_type"] == "swipe"]

        avg_time = 0
        if not time_events.empty:
            avg_time = pd.to_numeric(time_events["time_on_page"], errors="coerce").mean()

        avg_scroll = 0
        if not scroll_events.empty:
            avg_scroll = pd.to_numeric(scroll_events["scroll_depth"], errors="coerce").mean()

        swipe_dirs = {}
        if not swipe_events.empty and "swipe_direction" in swipe_events.columns:
            swipe_dirs = swipe_events[swipe_events["swipe_direction"].astype(str).str.len() > 0]["swipe_direction"].value_counts().to_dict()

        return {
            "blog_id": blog_id,
            "total_events": len(blog_df),
            "pageviews": len(pageviews),
            "unique_visitors": blog_df["session_id"].nunique(),
            "avg_time_on_page": round(avg_time, 2),
            "avg_scroll_depth": round(avg_scroll, 2),
            "clicks": len(blog_df[blog_df["event_type"] == "click"]),
            "swipes": len(swipe_events),
            "scroll_events": len(scroll_events),
            "swipe_by_direction": swipe_dirs,
            "scroll_depth_funnel": _aggregate_scroll_depth_from_scrolls(scroll_events),
            "events_by_type": blog_df["event_type"].value_counts().to_dict(),
            "device_breakdown": blog_df["device_type"].value_counts().to_dict(),
            "referrer_breakdown": blog_df["referrer"].value_counts().head(10).to_dict(),
            "click_heatmap": blog_df[blog_df["event_type"] == "click"][["click_x", "click_y", "click_element"]].to_dict("records"),
        }


