"""Regression: campaign execute accepts empty JSON body (ISS-04)."""

import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app import create_app
from services.campaign_service import CampaignService


class TestCampaignExecute(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    @patch("routes.campaigns.CampaignService.execute_campaign")
    def test_execute_empty_json_body_no_400(self, mock_exec):
        mock_exec.return_value = {
            "campaign_id": "camp-1",
            "status": "running",
            "message": "Campaign started in background",
        }
        rv = self.client.post(
            "/api/campaigns/camp-1/execute",
            content_type="application/json",
            data="",
        )
        self.assertNotEqual(rv.status_code, 400, rv.get_data(as_text=True))
        self.assertEqual(rv.status_code, 200)
        mock_exec.assert_called_once()

    @patch("routes.campaigns.CampaignService.execute_campaign")
    def test_execute_with_empty_object_body(self, mock_exec):
        mock_exec.return_value = {"campaign_id": "x", "status": "running", "message": "ok"}
        rv = self.client.post(
            "/api/campaigns/x/execute",
            content_type="application/json",
            json={},
        )
        self.assertEqual(rv.status_code, 200)

    @patch("routes.campaigns.CampaignService.execute_campaign")
    def test_execute_conflict_returns_409(self, mock_exec):
        mock_exec.return_value = {"error": "Campaign is already running"}
        rv = self.client.post(
            "/api/campaigns/x/execute",
            content_type="application/json",
            json={},
        )
        self.assertEqual(rv.status_code, 409)


class TestStaleRunning(unittest.TestCase):
    def test_not_stale_when_recent_heartbeat(self):
        recent = datetime.now(timezone.utc).isoformat()
        c = {
            "completed_blogs": "1",
            "failed_blogs": "0",
            "started_at": "2000-01-01T00:00:00+00:00",
            "last_heartbeat_at": recent,
        }
        self.assertFalse(CampaignService._stale_running(c))

    def test_stale_when_heartbeat_old_even_with_partial_progress(self):
        old = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
        c = {
            "completed_blogs": "1",
            "failed_blogs": "0",
            "started_at": old,
            "last_heartbeat_at": old,
        }
        self.assertTrue(CampaignService._stale_running(c))

    def test_stale_zero_progress_no_heartbeat_long_enough(self):
        old = (datetime.now(timezone.utc) - timedelta(seconds=500)).isoformat()
        c = {
            "completed_blogs": "0",
            "failed_blogs": "0",
            "started_at": old,
            "last_heartbeat_at": "",
        }
        self.assertTrue(CampaignService._stale_running(c))

    def test_not_stale_zero_progress_started_recently(self):
        recent = (datetime.now(timezone.utc) - timedelta(seconds=30)).isoformat()
        c = {
            "completed_blogs": "0",
            "failed_blogs": "0",
            "started_at": recent,
            "last_heartbeat_at": "",
        }
        self.assertFalse(CampaignService._stale_running(c))

    def test_stale_when_no_started_at(self):
        c = {"completed_blogs": "0", "failed_blogs": "0", "started_at": "", "last_heartbeat_at": ""}
        self.assertTrue(CampaignService._stale_running(c))


class TestPublishCampaignBlogs(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    @patch("routes.campaigns.CampaignService.publish_selected_blogs")
    def test_publish_blogs_requires_list(self, mock_pub):
        rv = self.client.post(
            "/api/campaigns/c1/publish-blogs",
            json={"blog_ids": "not-a-list"},
        )
        self.assertEqual(rv.status_code, 400)
        mock_pub.assert_not_called()

    @patch("routes.campaigns.CampaignService.publish_selected_blogs")
    def test_publish_blogs_ok(self, mock_pub):
        mock_pub.return_value = {
            "campaign_id": "c1",
            "published": [{"blog_id": "b1", "status": "published"}],
            "skipped": [],
            "errors": [],
        }
        rv = self.client.post(
            "/api/campaigns/c1/publish-blogs",
            json={"blog_ids": ["b1"]},
        )
        self.assertEqual(rv.status_code, 200)
        mock_pub.assert_called_once_with("c1", ["b1"], force=False)


if __name__ == "__main__":
    unittest.main()
