"""Campaign Service - orchestrates bulk blog generation campaigns."""

import json
import logging
import threading
import traceback
from datetime import datetime, timezone

from models.campaign import Campaign
from models.blog import Blog
from models.location import Location
from models.keyword import Keyword
from models.audit_log import AuditLog
from services.blog_service import BlogService

logger = logging.getLogger(__name__)

# If status is "running" but the worker stops updating last_heartbeat_at (crashed thread, Flask reload, etc.).
# Must exceed longest expected single-blog generation; increase if your LLM pipeline is slower.
STALE_CAMPAIGN_HEARTBEAT_SECONDS = 40 * 60

# Fast reset when nothing ever ran (no heartbeat from worker yet — only execute() touched the row).
STALE_NEVER_STARTED_SECONDS = 120


class CampaignService:
    """Manages bulk blog generation campaigns."""

    @staticmethod
    def create_campaign(name, brand_id, template_id=None,
                        category_ids=None, location_ids=None,
                        keyword_ids=None, target_keywords=None,
                        tone="professional", language="en", blog_length=1500,
                        auto_publish=False):
        """Create a new campaign."""

        # Calculate total blogs = locations x keywords
        locations = location_ids or []
        keywords = target_keywords or []

        if keyword_ids:
            for kid in keyword_ids:
                kw = Keyword.get_by_id(kid)
                if kw:
                    keywords.append(kw.get("keyword", ""))

        total = max(1, len(locations)) * max(1, len(keywords))

        kw_id_str = ""
        if keyword_ids:
            kw_id_str = ",".join(str(k) for k in keyword_ids)

        campaign = Campaign.create({
            "name": name,
            "slug": name.lower().replace(" ", "-"),
            "brand_id": brand_id,
            "template_id": template_id or "",
            "category_ids": ",".join(str(c) for c in category_ids) if category_ids else "",
            "location_ids": ",".join(str(l) for l in locations),
            "keyword_ids": kw_id_str,
            "target_keywords": ",".join(keywords),
            "tone": tone,
            "language": language,
            "blog_length": str(blog_length),
            "total_blogs": str(total),
            "completed_blogs": "0",
            "failed_blogs": "0",
            "status": "pending",
            "auto_publish": "true" if auto_publish else "false",
            "last_error": "",
            "last_error_at": "",
            "last_heartbeat_at": "",
        })

        AuditLog.log("campaign", campaign["id"], "created",
                      f"Campaign created: {name} ({total} blogs)")

        return campaign

    @staticmethod
    def _parse_iso(ts: str):
        if not (ts or "").strip():
            return None
        try:
            t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
            return t
        except Exception:
            return None

    @staticmethod
    def _stale_running(campaign) -> bool:
        """True if 'running' but the background worker is almost certainly dead."""
        now = datetime.now(timezone.utc)
        hb = CampaignService._parse_iso((campaign.get("last_heartbeat_at") or "").strip())
        started = CampaignService._parse_iso((campaign.get("started_at") or "").strip())

        # Worker should bump last_heartbeat_at at the start of each blog attempt.
        ref = hb or started
        if ref is None:
            return True
        age = (now - ref).total_seconds()
        if age > STALE_CAMPAIGN_HEARTBEAT_SECONDS:
            return True

        # Legacy rows / thread never entered _run_campaign: no heartbeat, zero progress.
        completed = int((campaign.get("completed_blogs") or "0") or 0)
        failed = int((campaign.get("failed_blogs") or "0") or 0)
        if hb is None and completed == 0 and failed == 0 and started is not None:
            return (now - started).total_seconds() > STALE_NEVER_STARTED_SECONDS

        return False

    @staticmethod
    def execute_campaign(campaign_id, async_mode=True):
        """Execute a campaign - generate all blog combinations."""
        campaign = Campaign.get_by_id(campaign_id)
        if not campaign:
            return None

        if campaign.get("status") == "running":
            if CampaignService._stale_running(campaign):
                logger.warning(
                    "Campaign %s stuck in running (heartbeat stale); resetting to pending so you can Execute again.",
                    campaign_id,
                )
                Campaign.update(campaign_id, {
                    "status": "pending",
                    "started_at": "",
                    "last_heartbeat_at": "",
                })
                campaign = Campaign.get_by_id(campaign_id)
            else:
                return {"error": "Campaign is already running"}

        now_iso = datetime.now(timezone.utc).isoformat()
        Campaign.update(campaign_id, {
            "status": "running",
            "started_at": now_iso,
            "last_heartbeat_at": now_iso,
            "last_error": "",
            "last_error_at": "",
        })

        if async_mode:
            thread = threading.Thread(
                target=CampaignService._run_campaign,
                args=(campaign_id,),
                daemon=True,
            )
            thread.start()
            return {"campaign_id": campaign_id, "status": "running", "message": "Campaign started in background"}
        else:
            return CampaignService._run_campaign(campaign_id)

    @staticmethod
    def _normalize_location_id(location_id):
        if location_id is None:
            return None
        s = str(location_id).strip()
        if not s or s.lower() in ("none", "null", "undefined"):
            return None
        return s

    @staticmethod
    def _safe_int(val, default):
        try:
            return int(val)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _pair_key(keyword: str, location_id):
        """Normalize (keyword, location) for matching campaign blogs to planned slots."""
        loc = CampaignService._normalize_location_id(location_id)
        loc_key = "none" if loc is None else str(loc).strip().lower()
        return ((keyword or "").strip().lower(), loc_key)

    @staticmethod
    def _existing_pairs_for_campaign(campaign_id):
        blogs = Blog.get_by_campaign(campaign_id)
        return {CampaignService._pair_key(b.get("target_keyword") or "", b.get("location_id")) for b in blogs}

    @staticmethod
    def _run_campaign(campaign_id):
        """Internal: run the campaign generation loop (background thread)."""
        completed = 0
        failed = 0
        generated_blogs = []

        try:
            campaign = Campaign.get_by_id(campaign_id)
            if not campaign:
                return None

            if not (campaign.get("brand_id") or "").strip():
                logger.error("Campaign %s has no brand_id; aborting.", campaign_id)
                Campaign.update(campaign_id, {
                    "status": "failed",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                })
                AuditLog.log("campaign", campaign_id, "failed", "Missing brand_id")
                return None

            locations = [l.strip() for l in campaign.get("location_ids", "").split(",") if l.strip()]
            keywords = [k.strip() for k in campaign.get("target_keywords", "").split(",") if k.strip()]
            categories = [c.strip() for c in campaign.get("category_ids", "").split(",") if c.strip()]

            if not locations:
                locations = [None]
            if not keywords:
                logger.warning("Campaign %s has no keywords; nothing to generate.", campaign_id)
                Campaign.update(campaign_id, {
                    "status": "completed",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "completed_blogs": "0",
                    "failed_blogs": "0",
                })
                return {
                    "campaign_id": campaign_id,
                    "status": "completed",
                    "completed": 0,
                    "failed": 0,
                    "blog_ids": [],
                }

            locations = [CampaignService._normalize_location_id(x) for x in locations]
            word_count = CampaignService._safe_int(campaign.get("blog_length"), 1500)

            n_kw = len(keywords)
            n_loc = len(locations) if locations else 1
            auto_pub = str(campaign.get("auto_publish", "false")).lower() in ("true", "1", "yes")
            mode = "publish immediately" if auto_pub else "save as drafts (use Publish selected on campaign page)"
            msg = (
                f"[campaign {campaign_id}] Starting {n_kw} keywords × {n_loc} locations "
                f"= {n_kw * n_loc} AI generations ({mode})…"
            )
            logger.info(msg)
            print(msg, flush=True)

            pair_list = []
            for kw in keywords:
                for loc in locations:
                    if kw:
                        pair_list.append(CampaignService._pair_key(kw, loc))

            existing_done = CampaignService._existing_pairs_for_campaign(campaign_id)
            completed = sum(1 for p in pair_list if p in existing_done)
            failed = int((campaign.get("failed_blogs") or "0") or 0)

            Campaign.update(campaign_id, {
                "completed_blogs": str(completed),
                "failed_blogs": str(failed),
                "last_heartbeat_at": datetime.now(timezone.utc).isoformat(),
            })

            if pair_list and all(p in existing_done for p in pair_list):
                logger.info("Campaign %s: all %s planned posts already exist; marking completed.", campaign_id, len(pair_list))
                done_updates = {
                    "status": "completed",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "completed_blogs": str(len(pair_list)),
                    "failed_blogs": str(failed),
                    "last_heartbeat_at": "",
                }
                if failed == 0:
                    done_updates["last_error"] = ""
                    done_updates["last_error_at"] = ""
                Campaign.update(campaign_id, done_updates)
                return {
                    "campaign_id": campaign_id,
                    "status": "completed",
                    "completed": len(pair_list),
                    "failed": failed,
                    "blog_ids": [b["id"] for b in Blog.get_by_campaign(campaign_id)],
                }

            for keyword in keywords:
                for location_id in locations:
                    now_hb = datetime.now(timezone.utc).isoformat()
                    Campaign.update(campaign_id, {
                        "last_heartbeat_at": now_hb,
                        "completed_blogs": str(completed),
                        "failed_blogs": str(failed),
                    })

                    if not keyword:
                        failed += 1
                        logger.warning("Campaign %s: skipping empty keyword slot", campaign_id)
                        Campaign.update(campaign_id, {
                            "completed_blogs": str(completed),
                            "failed_blogs": str(failed),
                        })
                        continue

                    pair = CampaignService._pair_key(keyword, location_id)
                    if pair in existing_done:
                        skip_msg = (
                            f"[campaign {campaign_id}] Skipping (already have post): "
                            f"keyword={keyword[:60]!r} location_id={location_id!r}"
                        )
                        logger.info(skip_msg)
                        print(skip_msg, flush=True)
                        continue

                    try:
                        category_id = categories[0] if categories else None

                        step = f"[campaign {campaign_id}] Generating blog: keyword={keyword[:60]!r} location_id={location_id!r}"
                        logger.info(step)
                        print(step, flush=True)

                        result = BlogService.generate_blog(
                            brand_id=campaign.get("brand_id"),
                            category_id=category_id,
                            location_id=location_id,
                            target_keyword=keyword,
                            tone=campaign.get("tone", "professional"),
                            language=campaign.get("language", "en"),
                            word_count=word_count,
                            template_id=campaign.get("template_id") or None,
                            campaign_id=campaign_id,
                            auto_publish=auto_pub,
                        )

                        if result and result.get("blog"):
                            completed += 1
                            existing_done.add(pair)
                            generated_blogs.append(result["blog"]["id"])
                        else:
                            failed += 1
                            ne = "Generation returned no blog (empty AI response or pipeline short-circuit)."
                            Campaign.update(campaign_id, {
                                "last_error": ne,
                                "last_error_at": datetime.now(timezone.utc).isoformat(),
                            })
                            logger.warning("Campaign %s: generate_blog returned no blog for %r", campaign_id, keyword)
                    except Exception as e:
                        failed += 1
                        err_raw = str(e)
                        low = err_raw.lower()
                        looks_llm = (
                            "all llm providers failed" in low
                            or "api error" in low
                            or "llm" in low
                            or "openai" in low
                            or "anthropic" in low
                            or "rate limit" in low
                            or "timeout" in low
                            or "timed out" in low
                            or "connection" in low
                            or "503" in err_raw
                            or "429" in err_raw
                        )
                        if looks_llm:
                            friendly = f"AI / LLM API error: {err_raw[:600]}"
                        else:
                            friendly = f"Blog generation error: {err_raw[:600]}"
                        Campaign.update(campaign_id, {
                            "last_error": friendly,
                            "last_error_at": datetime.now(timezone.utc).isoformat(),
                            "completed_blogs": str(completed),
                            "failed_blogs": str(failed),
                        })
                        logger.exception("Campaign %s: blog generation failed for keyword=%r", campaign_id, keyword)

                    Campaign.update(campaign_id, {
                        "completed_blogs": str(completed),
                        "failed_blogs": str(failed),
                    })

            done_updates = {
                "status": "completed",
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "completed_blogs": str(completed),
                "failed_blogs": str(failed),
                "last_heartbeat_at": "",
            }
            if failed == 0:
                done_updates["last_error"] = ""
                done_updates["last_error_at"] = ""
            Campaign.update(campaign_id, done_updates)

            done_msg = f"[campaign {campaign_id}] Finished: {completed} succeeded, {failed} failed"
            logger.info(done_msg)
            print(done_msg, flush=True)

            AuditLog.log("campaign", campaign_id, "completed",
                          f"Campaign completed: {completed} blogs, {failed} failed")

            return {
                "campaign_id": campaign_id,
                "status": "completed",
                "completed": completed,
                "failed": failed,
                "blog_ids": generated_blogs,
            }

        except Exception as e:
            logger.exception("Campaign %s: fatal error", campaign_id)
            try:
                fatal = f"Campaign crashed: {str(e)[:500]}"
                Campaign.update(campaign_id, {
                    "status": "failed",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "completed_blogs": str(completed),
                    "failed_blogs": str(failed),
                    "last_error": fatal,
                    "last_error_at": datetime.now(timezone.utc).isoformat(),
                    "last_heartbeat_at": "",
                })
                AuditLog.log("campaign", campaign_id, "failed", f"{e}\n{traceback.format_exc()[:500]}")
            except Exception:
                pass
            return None

    @staticmethod
    def get_campaign_progress(campaign_id):
        """Get campaign execution progress."""
        campaign = Campaign.get_by_id(campaign_id)
        if not campaign:
            return None

        total = int(campaign.get("total_blogs", 0))
        completed = int(campaign.get("completed_blogs", 0))
        failed = int(campaign.get("failed_blogs", 0))

        remaining = max(0, total - completed - failed)
        return {
            "campaign_id": campaign_id,
            "name": campaign.get("name", ""),
            "status": campaign.get("status", ""),
            "brand_id": campaign.get("brand_id", ""),
            "auto_publish": str(campaign.get("auto_publish", "false")).lower() in ("true", "1", "yes"),
            "total": total,
            "completed": completed,
            "failed": failed,
            "remaining": remaining,
            "total_blogs": total,
            "pending": remaining,
            "progress_pct": round((completed + failed) / max(1, total) * 100, 1),
            "started_at": campaign.get("started_at", ""),
            "completed_at": campaign.get("completed_at", ""),
            "last_error": (campaign.get("last_error") or "").strip(),
            "last_error_at": (campaign.get("last_error_at") or "").strip(),
            "last_heartbeat_at": (campaign.get("last_heartbeat_at") or "").strip(),
        }

    @staticmethod
    def publish_selected_blogs(campaign_id, blog_ids, force=False):
        """Publish draft blogs that belong to this campaign. Idempotent for already-published."""
        if not blog_ids:
            return {"error": "blog_ids is required (non-empty list)"}

        campaign = Campaign.get_by_id(campaign_id)
        if not campaign:
            return None

        published = []
        skipped = []
        errors = []

        for bid in blog_ids:
            if not bid:
                continue
            blog = Blog.get_by_id(str(bid).strip())
            if not blog:
                errors.append({"blog_id": bid, "error": "Blog not found"})
                continue
            if (blog.get("campaign_id") or "").strip() != str(campaign_id).strip():
                errors.append({"blog_id": bid, "error": "Blog does not belong to this campaign"})
                continue
            st = (blog.get("status") or "").lower()
            if st == "published":
                skipped.append({"blog_id": blog["id"], "reason": "already_published"})
                continue
            try:
                out = BlogService.publish_blog(blog["id"], force=force)
                if out and out.get("blocked"):
                    errors.append({
                        "blog_id": blog["id"],
                        "error": "dead_public_links",
                        "message": out.get("message", ""),
                        "broken_links": out.get("broken_links") or [],
                    })
                elif out and out.get("url"):
                    published.append(out)
                else:
                    errors.append({"blog_id": blog["id"], "error": "Publish failed"})
            except Exception as e:
                errors.append({"blog_id": blog["id"], "error": str(e)[:500]})

        return {
            "campaign_id": campaign_id,
            "published": published,
            "skipped": skipped,
            "errors": errors,
        }

