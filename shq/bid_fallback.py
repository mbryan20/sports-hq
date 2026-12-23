"""Tuesday guillotine bids when the laptop's bid check never reached Michael's phone (.github/workflows/guillotine-bid-fallback.yml).

    python -m shq.bid_fallback --wait    sleep until Tue 9:05am CT when started earlier that morning
    python -m shq.bid_fallback           push the War Room's claim list if no bid-check push went out today
    python -m shq.bid_fallback --force   same, on any day and at any hour (use with DRY_RUN=1)

Dec 22 2026: the laptop lost its internet during the 7:11am bid check and slept through the 7:30pm safety net, and
nothing told him. This runs on GitHub only. The laptop's check always ends with a push under a fixed title, so today's
messages on the ntfy topic (kept 12h) are the proof that it ran. If they can't be read, the list is sent anyway: a
second copy costs less than none. It can't see his pending claims (Sleeper shows those only to him), and says so."""
import datetime as dt
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

from . import notify
from .common import ROOT, session

CT = ZoneInfo("America/Chicago")
START, END = dt.time(9, 5), dt.time(20, 0)   # END - 7am stays inside ntfy's 12h memory
EARLIEST_WAIT = dt.time(3, 20)               # a GitHub job lives 6h at most
TITLE = "Guillotine bids: War Room list for tonight"
# titles in ops/tasks/guillotine-bid-check.md and guillotine-safety-net.md (tests/test_bid_fallback.py keeps them in step)
PROOF = ("Guillotine bids: changes for tonight", "Guillotine: bids not set yet", TITLE)
BIDS = ROOT / "docs" / "war-room-v2" / "bids.json"
PAGE = "https://mbryan20.github.io/sports-hq/war-room-v2/"


def wait_seconds(now):
    """Seconds until 9:05am CT when it's Tuesday between 3:20am and then; else 0."""
    n = now.astimezone(CT)
    if n.weekday() != 1 or not EARLIEST_WAIT <= n.time() < START:
        return 0
    return int((n.replace(hour=START.hour, minute=START.minute, second=0, microsecond=0) - n).total_seconds()) + 1


def in_window(now):
    n = now.astimezone(CT)
    return n.weekday() == 1 and START <= n.time() < END


def pushed_today(lines, now):
    """The title of a bid push sent today (CT), from ntfy's JSON lines, or None."""
    today = now.astimezone(CT).date()
    for line in lines:
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if m.get("title") in PROOF and dt.datetime.fromtimestamp(m.get("time", 0), CT).date() == today:
            return m["title"]
    return None


def read_topic():
    """Today's messages on the topic, or None when they can't be read. Errors print their type only: the URL holds the topic."""
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print("no NTFY_TOPIC: can't see whether the bid check pushed")
        return None
    for i in range(3):
        try:
            r = session.get(f"https://ntfy.sh/{topic}/json", params={"poll": "1", "since": "12h"}, timeout=20)
            r.raise_for_status()
            return r.content.decode("utf-8").splitlines()
        except Exception as ex:
            print("ntfy read failed:", type(ex).__name__)
            time.sleep(5 * i)
    return None


def message(bids, now):
    """The push text, or None when there is nothing to say (he is out, or the season is over)."""
    alive = bids.get("cut_risks") or []
    if len(alive) < 2 or not any(t.get("me") for t in alive):
        return None
    lead = "The laptop's bid check didn't reach you this morning."
    try:
        run = dt.datetime.fromisoformat(str(bids.get("next_waiver_run")).replace("Z", "+00:00"))
    except ValueError:
        run = None
    if run is None or not now < run < now + dt.timedelta(hours=36):   # built before this week's waivers were set
        if (bids.get("week") or 0) >= (bids.get("last_week") or 99):
            return None
        return (f"{lead} The War Room hasn't updated for this week either ({bids.get('data_as_of') or 'no date'}). "
                "Check your claims in Sleeper before tonight's waivers (Wed ~2:15am CT).")
    out = [f"{lead} These are the War Room's bids; they aren't compared with what you've already entered."]
    claims = bids.get("claim_list") or []
    if bids.get("waivers_open") is False:
        claims = []
        out.append("It shows waivers closed right now, so no bids to place.")
    elif not claims:
        out.append("It has no claims worth making this week.")
    for i, c in enumerate(claims, 1):
        win = f", {round(100 * c['win_chance'])}% to win" if c.get("win_chance") is not None else ""
        kind = ", backup" if c.get("kind") == "backup" else ""
        out.append(f"{i}. {c['name']} ${c.get('bid') or 0} (drop {c.get('drop') or 'nobody'}){win}{kind}")
    if claims and not (bids.get("cut") or {}).get("confirmed"):
        out.append("The cut isn't confirmed yet, so treat these as planning bids.")
    if claims:
        out.append(f"You have ${bids.get('my_faab')} left. Check injury news first.")
    out.append(f"Waivers run {run.astimezone(CT):%a} ~{run.astimezone(CT):%I:%M%p} CT.".replace("~0", "~").replace("AM", "am").replace("PM", "pm"))
    return "\n".join(out)


def main(argv=None, now=None):
    argv = sys.argv[1:] if argv is None else argv
    now = now or dt.datetime.now(dt.timezone.utc)
    if "--wait" in argv:
        s = wait_seconds(now)
        print(f"waiting {s // 60} min for Tue 9:05am CT" if s else "no wait")
        time.sleep(s)
        return
    if "--force" not in argv and not in_window(now):
        print("not Tuesday 9:05am-8pm CT: nothing to check")
        return
    lines = read_topic()
    hit = pushed_today(lines or [], now)
    if hit:
        print(f"already sent today: {hit!r}; nothing to do")
        return
    print("no bid push found today" if lines is not None else "couldn't read today's pushes: sending the list to be safe")
    text = message(json.loads(BIDS.read_text(encoding="utf-8")), now)
    if not text:
        print("he is out or the season is over: no push")
        return
    print(text)
    notify.push(TITLE, text, priority=4, tags=["moneybag"], click=PAGE)


if __name__ == "__main__":
    main()
