"""Tuesday bid fallback (Dec 22 2026: laptop offline, no bid check, nobody told). No network."""
import datetime as dt
import json
import os
import pathlib
import unittest
from unittest import mock

from shq import bid_fallback as F

ROOT = pathlib.Path(__file__).resolve().parent.parent


def ct(day, h, m=0):
    return dt.datetime(2026, 12, day, h, m, tzinfo=F.CT).astimezone(dt.timezone.utc)


def note(title, when):
    return json.dumps({"event": "message", "time": int(when.timestamp()), "title": title})


BIDS = {"week": 16, "last_week": 17, "data_as_of": "Week 15 final", "next_waiver_run": "2026-12-23T08:15:00Z",
        "waivers_open": True, "my_faab": 7, "cut": {"confirmed": True},
        "cut_risks": [{"team": "me", "me": True}, {"team": "a", "me": False}],
        "claim_list": [{"name": "Matthew Golden", "bid": 0, "drop": "Carnell Tate", "win_chance": 0.696, "kind": "claim"},
                       {"name": "Jaxon Smith-Njigba", "bid": 0, "drop": "Carnell Tate", "win_chance": 0.243, "kind": "backup"}]}


class Fallback(unittest.TestCase):
    def run_main(self, lines, now=ct(22, 9, 6), bids=BIDS, argv=()):
        with mock.patch.object(F, "read_topic", return_value=lines), mock.patch.object(F, "BIDS") as b, \
                mock.patch.object(F.notify, "push") as push:
            b.read_text.return_value = json.dumps(bids)
            F.main(list(argv), now)
        return push

    def test_no_bid_check_sends_the_list(self):
        push = self.run_main([note("Pool Picks postmortem posted", ct(22, 7)), note(F.PROOF[0], ct(21, 23))])
        push.assert_called_once()
        text = push.call_args[0][1]
        self.assertIn("1. Matthew Golden $0 (drop Carnell Tate), 70% to win", text)
        self.assertIn("2. Jaxon Smith-Njigba $0 (drop Carnell Tate), 24% to win, backup", text)
        self.assertIn("Waivers run Wed ~2:15am CT.", text)

    def test_silent_when_the_check_or_this_push_already_went_out(self):
        for t in F.PROOF:
            self.run_main([note(t, ct(22, 7, 31))]).assert_not_called()

    def test_unreadable_topic_still_sends(self):
        self.run_main(None).assert_called_once()

    def test_silent_outside_tuesday_window(self):
        for now in (ct(22, 8), ct(22, 20, 30), ct(23, 10)):
            self.run_main([], now).assert_not_called()

    def test_stale_war_room_says_so_and_gives_no_bids(self):
        text = self.run_main([], bids={**BIDS, "next_waiver_run": "2026-12-16T08:15:00Z"}).call_args[0][1]
        self.assertIn("hasn't updated", text)
        self.assertNotIn("Golden", text)

    def test_silent_when_out_or_season_over(self):
        self.run_main([], bids={**BIDS, "cut_risks": [{"team": "a"}, {"team": "b"}]}).assert_not_called()
        self.run_main([], bids={**BIDS, "week": 17, "next_waiver_run": None}).assert_not_called()

    def test_wait(self):
        self.assertEqual(F.wait_seconds(ct(22, 6, 5)), 3 * 3600 + 1)
        for now in (ct(22, 2), ct(22, 9, 5), ct(23, 6)):
            self.assertEqual(F.wait_seconds(now), 0)

    def test_titles_match_the_laptop_jobs(self):
        for f, t in (("guillotine-bid-check.md", F.PROOF[0]), ("guillotine-safety-net.md", F.PROOF[1])):
            self.assertIn(f"title='{t}'", (ROOT / "ops/tasks" / f).read_text(encoding="utf-8"))

    def test_topic_never_printed(self):
        with mock.patch.dict(os.environ, {"NTFY_TOPIC": "sekret"}), mock.patch.object(F.time, "sleep"), \
                mock.patch.object(F.session, "get", side_effect=RuntimeError("https://ntfy.sh/sekret/json")), \
                mock.patch("builtins.print") as p:
            self.assertIsNone(F.read_topic())
        self.assertNotIn("sekret", str(p.call_args_list))
