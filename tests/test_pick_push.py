"""Pool Picks push and checks: saved picks vs card, decision departures, push order, automatic rule checks."""
import pathlib
import sys
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "picks"))
from pp import checks, push  # noqa: E402

CT = ZoneInfo("America/Chicago")
WED = datetime(2026, 10, 28, 21, 0, tzinfo=CT)
SAT = datetime(2026, 10, 31, 8, 0, tzinfo=CT)


def row(key, pick, wager="", team=None, why="edge", model=0.7, market=0.7):
    away, home = key.split("@")
    return {"key": key, "game": f"{away} @ {home}", "pick": pick, "wager": wager, "why": why,
            "pick_team": team or pick.split(" ")[0], "model": model, "market": market}


def cards():
    bto = {"id": "bto", "rows": [row("MIN@DET", "MIN +7.5 (LP 4)", "$1,300"), row("Florida@Georgia", "Georgia -11.5", "$660"),
                                 row("Northwestern@Oregon", "Oregon -3.5", "$660")]}
    cfp = {"id": "cfp", "rows": [row("Auburn@Ole Miss", "Auburn +13.5", "11,904", why="Stale pool line")]}
    yahoo = {"id": "yahoo", "rows": [row("Baylor@UCF", "UCF", team="UCF"), row("Wisconsin@Iowa", "Iowa", team="Iowa", market=0.56),
                                     row("Illinois@Maryland", "Illinois", team="Illinois", why="QB back")],
             "tiebreakers": ["TB1 Wisconsin @ Iowa: <b>Wisconsin 13, Iowa 23</b> (alt Wisconsin 14, Iowa 23)",
                             "TB2 most points: <b>Notre Dame</b> (17%), alt Georgia (8%)",
                             "TB2 fewest points: <b>Minnesota</b> (21%), alt Wisconsin (13%)"]}
    return [bto, cfp, yahoo]


def slate(**saved):
    s = {"bto": {"mode": "three", "balance": 2620, "games": [
            {"league": "NFL", "away": "MIN", "home": "DET", "home_spread": -3.5, "big": True, "kick": "Sun 11/1 12:00 PM CT"},
            {"league": "CFB", "away": "Florida", "home": "Georgia", "home_spread": -11.5, "kick": "Sat 10/31 2:30 PM CT"},
            {"league": "CFB", "away": "Northwestern", "home": "Oregon", "home_spread": -3.5, "kick": "Sat 10/31 2:30 PM CT"}]},
         "cfp": {"balance": 11904, "games": [{"away": "Auburn", "home": "Ole Miss", "home_spread": -13.5}]},
         "yahoo": {"tb1": [["Wisconsin", "Iowa"]], "games": [
            {"away": "Baylor", "home": "UCF", "kick": "Fri 10/30 6:30 PM"},
            {"away": "Wisconsin", "home": "Iowa", "kick": "Sat 10/31 11:00 AM"},
            {"away": "Illinois", "home": "Maryland", "kick": "Sat 10/31 11:00 AM"}]}}
    for pool, v in saved.items():
        s[pool]["saved"] = v
    return s


BTO_SAME = {"read": "x", "bets": [{"key": "MIN@DET", "pick": "MIN +7.5", "wager": 1300},
                                  {"key": "Florida@Georgia", "pick": "Georgia -11.5", "wager": 660},
                                  {"key": "Northwestern@Oregon", "pick": "Oregon -3.5", "wager": "$660"}]}


class SavedVsCard(unittest.TestCase):
    def test_ats_match_and_differ(self):
        c = cards()
        self.assertEqual(push.compare_ats(c[0], BTO_SAME), ("match", None))
        st, line = push.compare_ats(c[1], {"read": "x", "bets": [{"key": "Florida@Georgia", "pick": "Georgia -11.5", "wager": 11904}]})
        self.assertEqual(st, "differ")
        self.assertEqual(line, "CHANGE: CFP: yours Georgia -11.5 11,904 → card Auburn +13.5 11,904 (Stale pool line)")

    def test_ats_wager_change_is_a_change(self):
        mine = {"read": "x", "bets": [dict(b) for b in BTO_SAME["bets"]]}
        mine["bets"][0]["wager"] = 1000
        self.assertEqual(push.compare_ats(cards()[0], mine)[0], "differ")

    def test_change_line_carries_cover_comparison(self):
        card = dict(cards()[0], saved_vs="cover chance: yours SF -0.5 58% vs card MIN +8.5 (LP 4) 68%")
        mine = {"read": "x", "bets": [{"key": "SF@DAL", "pick": "SF -0.5", "wager": 3070}]}
        st, line = push.compare_ats(card, mine)
        self.assertEqual(st, "differ")
        self.assertIn("; cover chance: yours SF -0.5 58% vs card MIN +8.5 (LP 4) 68%)", line)

    def test_no_card_rows_is_not_a_change(self):
        card = {"id": "bto", "rows": [], "status": "Slate not read from the site yet (laptop run missed)."}
        self.assertEqual(push.compare_ats(card, BTO_SAME), ("nocard", None))
        alerts, body = push.compose([card], slate(bto=BTO_SAME), due=("bto",), now=WED)
        self.assertEqual(alerts, [])
        self.assertEqual(body, ["BTO (locks Fri 8pm): Slate not read from the site yet (laptop run missed)."])

    def test_ats_empty_and_unread(self):
        self.assertEqual(push.compare_ats(cards()[0], {"read": "x", "bets": []})[0], "empty")
        self.assertEqual(push.compare_ats(cards()[0], {"unread": "signed out"})[0], "unread")
        self.assertEqual(push.compare_ats(cards()[0], None)[0], "unread")

    def test_yahoo_pick_and_tb1(self):
        saved = {"read": "x", "picks": {"Baylor@UCF": "Baylor", "Wisconsin@Iowa": "Wisconsin", "Illinois@Maryland": "Illinois"},
                 "tb1": {"Wisconsin@Iowa": "Iowa 20, Wisconsin 17"}, "tb2": {"most": "Notre Dame", "fewest": "Minnesota"}}
        st, lines, unsaved = push.compare_yahoo(cards()[2], saved, slate()["yahoo"]["games"], SAT)
        # Baylor@UCF kicked off Friday, so it can't be a change any more
        self.assertEqual(lines, ["CHANGE: Yahoo: yours Wisconsin → card Iowa (edge; card 63%)",
                                 "CHANGE: Yahoo TB1 Wisconsin @ Iowa: yours Iowa 20, Wisconsin 17 → card Wisconsin 13, Iowa 23"])
        self.assertEqual(unsaved, [])

    def test_tossup_is_not_a_change(self):
        # Nov 28: Virginia -> Virginia Tech at 58% was wrong; a card under 60% never overrides his pick
        y = {"id": "yahoo", "rows": [row("Virginia Tech@Virginia", "Virginia Tech", team="Virginia Tech", model=0.60, market=0.56),
                                     row("Wisconsin@Iowa", "Iowa", team="Iowa", model=0.75, market=0.70)]}
        g = [{"away": "Virginia Tech", "home": "Virginia", "kick": "Sat 10/31 11:00 AM"}, {"away": "Wisconsin", "home": "Iowa", "kick": "Sat 10/31 11:00 AM"}]
        saved = {"read": "x", "picks": {"Virginia Tech@Virginia": "Virginia", "Wisconsin@Iowa": "Wisconsin"}}
        _, lines, _ = push.compare_yahoo(y, saved, g, SAT)
        self.assertEqual(lines, ["CHANGE: Yahoo: yours Wisconsin → card Iowa (edge; card 72%)"])
        self.assertEqual(push.yahoo_tossups(y, saved, g, SAT), ["Virginia Tech @ Virginia (Virginia; card Virginia Tech 58%)"])

    def test_cfp_season_over_has_no_card(self):
        from pp import cards as C
        self.assertEqual(C.live_pools("yahoo,bto,cfp,survivor"), ["yahoo", "bto", "survivor"])

    def test_compose_without_cfp_card(self):
        c = [x for x in cards() if x["id"] != "cfp"]
        alerts, body = push.compose(c, slate(), now=WED)
        self.assertFalse(any("CFP" in l for l in alerts + body))

    def test_bar_is_60_percent(self):
        self.assertTrue(push.is_tossup({"model": 0.59, "market": None}))
        self.assertFalse(push.is_tossup({"model": 0.60, "market": None}))
        self.assertTrue(push.is_tossup({"model": None, "market": None}))

    def test_reversal_is_labeled(self):
        y = {"id": "yahoo", "rows": [dict(row("Wisconsin@Iowa", "Iowa", team="Iowa", model=0.8, market=0.7), changed=True, was="Wisconsin")]}
        saved = {"read": "x", "picks": {"Wisconsin@Iowa": "Wisconsin"}}
        _, lines, _ = push.compare_yahoo(y, saved, [{"away": "Wisconsin", "home": "Iowa", "kick": "Sat 10/31 11:00 AM"}], SAT)
        self.assertIn("reverses the last card (Wisconsin)", lines[0])

    def test_tb_scores_order_insensitive(self):
        saved = {"read": "x", "picks": {"Wisconsin@Iowa": "Iowa", "Illinois@Maryland": "Illinois"},
                 "tb1": {"Wisconsin@Iowa": "Iowa 23, Wisconsin 13"}, "tb2": {"most": "notre dame", "fewest": "Minnesota"}}
        self.assertEqual(push.compare_yahoo(cards()[2], saved, slate()["yahoo"]["games"], SAT)[0], "match")

    def test_unsaved_tb1_is_a_change_on_the_final_call(self):
        sl = slate(yahoo={"read": "x", "picks": {"Wisconsin@Iowa": "Iowa", "Illinois@Maryland": "Illinois"}, "tb1": {}})
        alerts, body = push.compose(cards(), sl, due=("cfp", "yahoo"), now=SAT, final_call=True)
        self.assertIn("CHANGE: Yahoo: not saved yet: TB1 Wisconsin @ Iowa", alerts)
        alerts, _ = push.compose(cards(), sl, due=("cfp", "yahoo"), now=SAT, final_call=False)
        self.assertEqual(alerts, [])  # the Wednesday draft only lists it in the Yahoo line


class Message(unittest.TestCase):
    def test_order_and_match_lines(self):
        sl = slate(bto=BTO_SAME, cfp={"read": "x", "bets": [{"key": "Florida@Georgia", "pick": "Georgia -11.5", "wager": 11904}]})
        sl["decisions"] = {"differs": [{"date": "Oct 23", "old": "CFP all on one game", "new": "split", "because": "two stale lines"}]}
        title, msg, urgent = push.message(cards(), sl, "DRAFT", due=("bto", "cfp", "yahoo"), now=WED)
        lines = msg.split("\n")
        self.assertEqual(title, "Pool Picks DRAFT: 1 change to your saved picks")
        self.assertTrue(lines[0].startswith("CHANGE: CFP: yours Georgia -11.5"))
        self.assertTrue(lines[1].startswith("Differs from your decision on Oct 23: CFP all on one game → split, because"))
        self.assertEqual(lines[2], "BTO (locks Fri 8pm): your saved picks match")
        self.assertTrue(lines[3].startswith("CFP (locks Sat 11am): Auburn +13.5 11,904"))
        self.assertTrue(lines[4].startswith("Yahoo: 3 set; close calls: Wisconsin@Iowa: Iowa; TB1 Wisconsin 13, Iowa 23; TB2 most Notre Dame, fewest Minnesota"))
        self.assertEqual(lines[-1], push.PAGE)
        self.assertTrue(urgent)

    def test_only_due_pools_and_unread_note(self):
        _, msg, urgent = push.message(cards(), slate(cfp={"unread": "signed out"}), "SAT REFRESH", now=SAT)
        self.assertNotIn("BTO (", msg)  # Saturday's push covers CFP and Yahoo
        self.assertIn("CFP (locks Sat 11am): Auburn +13.5 11,904 (saved picks not read: signed out)", msg)
        self.assertFalse(urgent)


class AutoChecks(unittest.TestCase):
    def res(self, c, s, now=WED):
        return {r["check"]: r for r in checks.run(c, s, now)}

    def test_clean_card_passes(self):
        bad = [r for r in checks.run(cards(), slate(), WED) if not r["ok"]]
        self.assertEqual(bad, [])

    def test_bto_rule_breaks(self):
        c = cards()
        c[0]["rows"][1]["wager"] = "$655"   # not a $10 multiple
        c[0]["rows"][2]["wager"] = "$600"   # 1300 > 2 x 600
        c[0]["rows"].pop(0)                 # 2 bets in Three Bet mode, Big Game gone
        r = self.res(c, slate())
        self.assertFalse(r["BTO three mode: exactly 3 bets"]["ok"])
        self.assertFalse(r["BTO Big Game included"]["ok"])
        self.assertFalse(r["BTO wagers in $10 multiples"]["ok"])

    def test_bto_line_must_include_lp_and_not_be_locked(self):
        c = cards()
        c[0]["rows"][0]["pick"] = "MIN +7 (LP 4)"
        r = self.res(c, slate(), now=datetime(2026, 11, 1, 13, 0, tzinfo=CT))
        self.assertFalse(r["BTO lines = pool line + line points"]["ok"])
        self.assertFalse(r["BTO no pick on a locked game"]["ok"])

    def test_cfp_total_and_formats(self):
        c = cards()
        c[1]["rows"][0]["wager"] = "5,000"
        c[2]["rows"][0]["pick"] = "UCF -3.5"
        c[2]["rows"][1]["why"] = "Take Iowa if the QB plays"
        r = self.res(c, slate())
        self.assertFalse(r["CFP total 5,000 is 50-100% of 11,904"]["ok"])
        self.assertFalse(r["Yahoo format: straight-up (no spreads)"]["ok"])
        self.assertFalse(r["No 'if X then Y' hedging in picks or reasons"]["ok"])


class BtoBetUnderWay(unittest.TestCase):
    """Dec 3: a BTO difference on a game that already started can't be fixed, so it isn't a CHANGE."""
    THU = datetime(2026, 11, 5, 20, 0, tzinfo=CT)
    GAMES = [{"away": "JAX", "home": "BAL", "kick": "Thu 11/5 7:15 PM CT"}, {"away": "GB", "home": "NE", "kick": "Sun 11/8 12:00 PM CT"}]

    def alerts(self, jax, ne):
        card = {"id": "bto", "rows": [row("JAX@BAL", "BAL +5.5", "$600"), row("GB@NE", "NE -2.5", "$600")]}
        saved = {"bets": [{"key": "JAX@BAL", "pick": jax, "wager": 600}, {"key": "GB@NE", "pick": ne, "wager": 600}]}
        return push.compose([card], {"bto": {"games": self.GAMES, "saved": saved}}, due=("bto",), now=self.THU)[0]

    def test_only_fixable_differences_are_a_change(self):
        self.assertEqual(self.alerts("JAX -5.5", "NE -2.5"), [])
        self.assertEqual(len(self.alerts("BAL +5.5", "GB +2.5")), 1)


if __name__ == "__main__":
    unittest.main()


class ChangedSince(unittest.TestCase):
    """Nov 12: every redraft's push opens with what moved since the last card, per pool, with the reason."""
    def prev(self):
        return {"meta": {"generated": "Wed Nov 11, 09:33 PM CT", "generated_iso": "a", "week": 11}, "cards": cards()}

    def test_lists_each_change_with_reason(self):
        new = cards()
        new[2]["rows"][1].update(pick="Wisconsin", pick_team="Wisconsin", why="Your pick kept")
        new[0]["rows"][1]["wager"] = "$700"
        lines = push.since_lines(new, self.prev())
        self.assertEqual(lines[0], "Changed since Wed Nov 11, 09:33 PM:")
        self.assertIn("BTO: Florida @ Georgia: wager $660 → $700", lines)
        self.assertIn("Yahoo: Wisconsin @ Iowa: Iowa → Wisconsin (Your pick kept)", lines)

    def test_says_when_nothing_changed(self):
        self.assertEqual(push.since_lines(cards(), self.prev()),
                         ["Changed since Wed Nov 11, 09:33 PM:", "no pick, line or wager changed."])
        self.assertEqual(push.since_lines(cards(), None), [])

    def test_push_leads_with_it(self):
        new = cards()
        new[2]["rows"][1].update(pick="Wisconsin", pick_team="Wisconsin")
        _, msg, _ = push.message(new, slate(), "DRAFT", due=("bto",), now=WED, prev=self.prev())
        self.assertTrue(msg.startswith("Changed since Wed Nov 11, 09:33 PM:\nYahoo: Wisconsin @ Iowa: Iowa → Wisconsin"))

    def test_changes_only_push(self):
        """Nov 26 midweek recheck: the push lists only what changed (or says nothing did), drops the per-pool
        summary, and skips CHANGE lines the last card's push already sent."""
        _, base, _ = push.message(cards(), slate(), "DRAFT", due=("bto", "cfp", "yahoo"), now=WED)
        prev = self.prev()
        prev["meta"]["alerts"] = [ln for ln in base.split("\n") if ln.startswith("CHANGE")]
        title, msg, _ = push.message(cards(), slate(), "THU RECHECK", now=WED, prev=prev, changes_only=True)
        self.assertEqual(title, "Pool Picks THU RECHECK: no changes since Wed Nov 11, 09:33 PM")
        self.assertEqual(msg.split("\n"), ["No changes since Wed Nov 11, 09:33 PM.", push.PAGE])
        new = cards()
        new[2]["rows"][1].update(pick="Wisconsin", pick_team="Wisconsin")
        title, msg, _ = push.message(new, slate(), "THU RECHECK", now=WED, prev=prev, changes_only=True)
        self.assertTrue(title.endswith("what changed since Wed Nov 11, 09:33 PM"))
        self.assertTrue(msg.startswith("Changed since Wed Nov 11, 09:33 PM:\nYahoo: Wisconsin @ Iowa: Iowa → Wisconsin"))
        self.assertNotIn("BTO (", msg)

    def test_prev_card_skips_the_current_version(self):
        import json as _j
        docs = {"s1": {"meta": {"generated_iso": "now", "week": 11}}, "s2": {"meta": {"generated_iso": "then", "week": 11}}}

        def git(*a):
            if a[0] == "log":
                return "s1\ns2\n"
            return _j.dumps(docs[a[1].split(":")[0]])
        self.assertEqual(push.prev_card({"generated_iso": "now", "week": 11}, git)["meta"]["generated_iso"], "then")
        self.assertIsNone(push.prev_card({"generated_iso": "now", "week": 12}, git))

    def test_ats_package_swap_is_one_line(self):
        new = cards()
        new[1]["rows"] = [row("Ole Miss@Oklahoma", "Oklahoma +1.5", "11,904", why="Pool +1.5 vs market -1.5")]
        lines = push.since_lines(new, self.prev())
        self.assertIn("CFP: Auburn @ Ole Miss Auburn +13.5 11,904 → Ole Miss @ Oklahoma Oklahoma +1.5 11,904 "
                      "(Pool +1.5 vs market -1.5)", lines)


class LockLabel(unittest.TestCase):
    """Nov 25: the push said 'BTO (locks Fri 8pm)' and 'CFP (locks Sat 11am)' while the card's BUF bet kicked off
    Thu 7:20pm and its CFP pick on a Friday game locked all CFP picks Fri 11am."""
    WED25 = datetime(2026, 11, 25, 21, 30, tzinfo=CT)

    def test_bto_thursday_pick_moves_the_deadline(self):
        card = {"id": "bto", "rows": [row("KC@BUF", "BUF -0.5 (LP 2)", "$1,840"), row("USC@UCLA", "UCLA +6.5", "$1,840")]}
        games = [{"away": "KC", "home": "BUF", "kick": "Thu 11/26 7:20 PM CT"},
                 {"away": "USC", "home": "UCLA", "kick": "Sat 11/28 2:30 PM CT"}]
        self.assertEqual(push.lock_head(card, games, self.WED25), "save by Thu 7:20pm: KC@BUF kicks off")

    def test_cfp_early_pick_locks_all(self):
        card = {"id": "cfp", "rows": [row("Mississippi State@Ole Miss", "Mississippi State +19.5", "11,904")]}
        games = [{"away": "Mississippi State", "home": "Ole Miss", "kick": "Fri 11/27 11:00 AM CT (early)"}]
        self.assertIn("locks Fri 11:00am", push.lock_head(card, games, self.WED25))

    def test_saturday_only_keeps_usual_label(self):
        card = {"id": "cfp", "rows": [row("USC@UCLA", "UCLA +7.5", "11,904")]}
        games = [{"away": "USC", "home": "UCLA", "kick": "Sat 11/28 (pool locks 11:00 AM CT)"}]
        self.assertEqual(push.lock_head(card, games, self.WED25), "locks Sat 11am")


class BooksSplitTest(unittest.TestCase):
    def test_coin_flip_with_books_apart_is_flagged(self):
        from pp.cards import books_note
        n = books_note("UTSA", -1.5, {"DraftKings": -1.5, "Bovada": 1.0})
        self.assertIn("Books split on UTSA", n)
        self.assertIn("Bovada +1", n)

    def test_agreeing_books_or_big_spread_say_nothing(self):
        from pp.cards import books_note
        self.assertEqual(books_note("UTSA", -1.5, {"DraftKings": -1.5, "Bovada": -1.5}), "")
        self.assertEqual(books_note("UTSA", -7.5, {"DraftKings": -7.5, "Bovada": -6.5}), "")
        self.assertEqual(books_note("UTSA", None, {"DraftKings": -1, "Bovada": 1}), "")
