"""War Room downloads ride out a short outage (Dec 27: one 503 from GitHub failed the whole build)."""
import unittest
from unittest import mock

import requests

from warroom import nfl


def reply(status, body=b""):
    r = requests.Response()
    r.status_code = status
    r._content = body
    return r


class Download(unittest.TestCase):
    def run_with(self, *replies):
        with mock.patch.object(nfl.session, "get", side_effect=replies) as get, \
                mock.patch.object(nfl.time, "sleep") as sleep:
            try:
                out = nfl.download("https://example.test/x.csv")
            except requests.RequestException as e:
                out = e
        return out, get.call_count, sleep.call_count

    def test_tries_again_after_a_503_and_a_dropped_connection(self):
        out, gets, sleeps = self.run_with(reply(503), requests.ConnectionError(), reply(200, b"a,b"))
        self.assertEqual((out, gets, sleeps), (b"a,b", 3, 2))

    def test_missing_file_fails_at_once(self):
        out, gets, sleeps = self.run_with(reply(404))
        self.assertIsInstance(out, requests.HTTPError)
        self.assertEqual((gets, sleeps), (1, 0))

    def test_long_outage_still_fails(self):
        out, gets, _ = self.run_with(*[reply(503)] * 4)
        self.assertIsInstance(out, requests.HTTPError)
        self.assertEqual(gets, 4)


if __name__ == "__main__":
    unittest.main()
