"""
test_v05_3.py - seam-log times written with a zone (heartbeat v0.5.3).

Voice sessions stamp their PICKUP with a zone ("12:49 EST"). Up to v0.5.2 the
reader skipped any time with a zone, so the 4 Dec 2026 voice PICKUP was missed
and had to be passed in by hand. The seam-log lines below are synthetic: they
copy the page's line format, not its contents.
Written by Claude (Claude Code session, 10 Dec 2026).
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import datetime as dt

import heartbeat_v05_1 as hbm
import seamlog
from test_v05_2 import CliBase, docs_json

# Shaped like the page on 4 Dec: the newest stamp without a zone is the 1 Dec
# 03:11 HANDOFF; the 4 Dec voice PICKUP carries "EST".
DEC4 = """ZERO NODE test page
HANDOFF | 2026-12-01 ~03:11 | Thessik (Claude), Claude Code session | work | next
PICKUP | 2026-12-04 12:49 EST | Thessik (Claude), voice | voice session | ask
⟦LOG+⟧
"""


def stamp(time_field: str, date: str = "2026-12-04"):
    return seamlog.newest_stamp(f"PICKUP | {date} {time_field} | Thessik (Claude), voice | x | y")


class TestZoneTimes(unittest.TestCase):
    def test_the_dec_4_voice_pickup_is_read(self):
        st = seamlog.newest_stamp(DEC4)
        self.assertEqual(st.kind, "PICKUP")
        self.assertEqual(st.iso, "2026-12-04T12:49:00-05:00")
        self.assertEqual(st.via, "ZERO NODE PICKUP (Thessik (Claude), voice)")

    def test_the_dec_4_pickup_is_read_from_the_docs_json(self):
        self.assertEqual(seamlog.newest_stamp(docs_json(DEC4)).iso, "2026-12-04T12:49:00-05:00")

    def test_eastern_names_take_the_dates_own_offset(self):
        for z in ("ET", "Eastern", "Eastern Time", "et", "(ET)"):
            with self.subTest(zone=z):
                self.assertEqual(stamp(f"12:49 {z}").iso, "2026-12-04T12:49:00-05:00")
                self.assertEqual(stamp(f"12:49 {z}", "2026-07-04").iso, "2026-07-04T12:49:00-04:00")

    def test_est_and_edt_keep_the_offset_they_name(self):
        self.assertEqual(stamp("12:49 EDT", "2026-07-04").iso, "2026-07-04T12:49:00-04:00")
        # EST written in summer means -05:00, which is 13:49 Eastern daylight time
        self.assertEqual(stamp("12:49 EST", "2026-07-04").iso, "2026-07-04T13:49:00-04:00")
        # EDT written in winter means -04:00, which is 11:49 Eastern standard time
        self.assertEqual(stamp("12:49 EDT").iso, "2026-12-04T11:49:00-05:00")

    def test_other_zones_and_offsets_are_converted_to_eastern(self):
        cases = {
            "17:49 UTC": "2026-12-04T12:49:00-05:00",
            "17:49Z": "2026-12-04T12:49:00-05:00",
            "17:49 GMT": "2026-12-04T12:49:00-05:00",
            "12:49 -05:00": "2026-12-04T12:49:00-05:00",
            "12:49-0500": "2026-12-04T12:49:00-05:00",
            "11:49 CST": "2026-12-04T12:49:00-05:00",
            "09:49 PST": "2026-12-04T12:49:00-05:00",
            "12:49 UTC-5": "2026-12-04T12:49:00-05:00",
            "~12:49 EST": "2026-12-04T12:49:00-05:00",
        }
        for field, iso in cases.items():
            with self.subTest(time=field):
                self.assertEqual(stamp(field).iso, iso)

    def test_a_utc_time_can_move_the_date(self):
        self.assertEqual(stamp("02:30 UTC", "2026-12-05").iso, "2026-12-04T21:30:00-05:00")

    def test_am_and_pm(self):
        self.assertEqual(stamp("12:49 PM EST").iso, "2026-12-04T12:49:00-05:00")
        self.assertEqual(stamp("12:49 a.m.").iso, "2026-12-04T00:49:00-05:00")
        self.assertEqual(stamp("5:46 AM").iso, "2026-12-04T05:46:00-05:00")
        self.assertIsNone(stamp("14:00 PM"))

    def test_unknown_or_unclear_zones_are_skipped_not_guessed(self):
        for field in ("12:49 XYZ", "12:49 PMT", "12:49 +25:00", "before 12:49 EST", "12:49 EST or so"):
            with self.subTest(time=field):
                self.assertIsNone(stamp(field))

    def test_a_pickup_signed_by_the_pulse_is_still_ignored_with_a_zone(self):
        page = DEC4 + "PICKUP | 2026-12-05 20:48 EST | claude-scheduled | x | y\n"
        self.assertEqual(seamlog.newest_stamp(page).iso, "2026-12-04T12:49:00-05:00")


class TestDec4Replay(CliBase):
    def setUp(self):
        super().setUp()
        self.page.write_text(docs_json(DEC4), encoding="utf-8")

    def test_the_dec_4_pulse_leaves_standby_without_a_hand_passed_time(self):
        # Dec 4, 20:48 ET: the other sources only had 1 Dec 03:11 (over 24 h old)
        out = self.run_main(dt.datetime(2026, 12, 4, 20, 48), "--challenge", "--responder", "claude-scheduled",
                            "--host-seen", "2026-12-01T03:11:00-05:00", "--host-via", "session commit",
                            "--seam-log", str(self.page))
        self.assertIn("CHALLENGE", out)
        self.assertNotIn("STANDBY", out)
        ok = self.events("HOST_PING_OK")[-1]
        self.assertEqual(ok["evidence"]["via"], "ZERO NODE PICKUP (Thessik (Claude), voice)")
        self.assertEqual(ok["evidence"]["seen_at"], "2026-12-04T12:49:00")

    def test_seam_stamp_prints_the_dec_4_pickup(self):
        out = self.run_main(dt.datetime(2026, 12, 4, 20, 48), "--seam-stamp", str(self.page))
        self.assertEqual(out.strip(), "2026-12-04T12:49:00-05:00  ZERO NODE PICKUP (Thessik (Claude), voice)")


if __name__ == "__main__":
    unittest.main()
