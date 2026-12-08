"""robots.txt handling (RFC 9309): longest match wins, own UA used to fetch, 4xx = allowed, 5xx = blocked."""
from __future__ import annotations

import io
import unittest
import urllib.error
from unittest import mock

import helpers  # noqa: F401  (sets sys.path)
from seo_engine import http

ORAVE_LIKE = "User-Agent: *\nAllow: /\nDisallow: /panel/\nDisallow: /api/\n\nUser-Agent: OAI-SearchBot\nDisallow: /\n"


class RobotsRules(unittest.TestCase):
    def test_longest_match_beats_earlier_allow(self):
        r = http.Robots(ORAVE_LIKE)
        self.assertTrue(r.can_fetch("https://x.example/sitemap.xml"))
        self.assertFalse(r.can_fetch("https://x.example/panel/orders"))
        self.assertFalse(r.can_fetch("https://x.example/api/v1"))

    def test_other_bot_group_does_not_apply(self):
        self.assertTrue(http.Robots(ORAVE_LIKE).can_fetch("https://x.example/blog/"))

    def test_own_group_preferred(self):
        r = http.Robots("User-agent: *\nAllow: /\n\nUser-agent: SEOContentEngine\nDisallow: /private\n")
        self.assertFalse(r.can_fetch("https://x.example/private/a"))

    def test_wildcards_and_tie(self):
        r = http.Robots("User-agent: *\nDisallow: /*.pdf$\nAllow: /docs/*.pdf$\nDisallow: /t\nAllow: /t\n")
        self.assertFalse(r.can_fetch("https://x.example/a.pdf"))
        self.assertTrue(r.can_fetch("https://x.example/docs/a.pdf"))
        self.assertTrue(r.can_fetch("https://x.example/a.pdf?x=1"))   # $ anchors before query
        self.assertTrue(r.can_fetch("https://x.example/t"))           # tie -> allow


class RobotsFetch(unittest.TestCase):
    def _load(self, side_effect):
        with mock.patch("urllib.request.urlopen", side_effect=side_effect) as m:
            r = http._load_robots("https://x.example")
        return r, m

    def test_fetch_uses_own_user_agent(self):
        r, m = self._load(lambda req, timeout=20: io.BytesIO(ORAVE_LIKE.encode()))
        self.assertEqual(m.call_args[0][0].get_header("User-agent"), http.USER_AGENT)
        self.assertFalse(r.can_fetch("https://x.example/panel/"))

    def test_4xx_means_no_restrictions_5xx_blocks(self):
        err = lambda code: urllib.error.HTTPError("u", code, "x", {}, None)  # noqa: E731
        r403, _ = self._load(lambda *a, **k: (_ for _ in ()).throw(err(403)))
        r503, _ = self._load(lambda *a, **k: (_ for _ in ()).throw(err(503)))
        self.assertTrue(r403.can_fetch("https://x.example/a"))
        self.assertFalse(r503.can_fetch("https://x.example/a"))


if __name__ == "__main__":
    unittest.main()
