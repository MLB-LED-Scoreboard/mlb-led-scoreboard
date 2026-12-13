import unittest
from datetime import date
from unittest import mock

from mlb_led_scoreboard_news.dates import Dates

CHRISTMAS = [{"text": "Christmas", "date": "12-25", "max_days": 30}]


def season(year):
    """Only the keys `Dates` reads off the statsapi season payload."""
    return {
        "seasons": [
            {
                "regularSeasonStartDate": f"{year}-03-26",
                "lastDate1stHalf": f"{year}-07-12",
                "allStarDate": f"{year}-07-14",
                "regularSeasonEndDate": f"{year}-09-27",
                "postSeasonStartDate": f"{year}-09-29",
                "postSeasonEndDate": f"{year}-11-04",
            }
        ]
    }


def season_endpoint(_endpoint, params):
    return season(params["seasonId"])


class Clock:
    """Stands in for `MLBConfig.parse_today`, which the scoreboard calls per render."""

    def __init__(self, today):
        self.today = today

    def __call__(self):
        return self.today


class TestNewsCountdown(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch("mlb_led_scoreboard_news.dates.statsapi.get", side_effect=season_endpoint)
        self.addCleanup(patcher.stop)
        patcher.start()

    def test_countdown_follows_the_clock(self):
        clock = Clock(date(2026, 12, 10))
        dates = Dates(CHRISTMAS, clock)

        self.assertEqual(dates.next_important_date_string(), "15 days until Christmas!")

        # The scoreboard is a long-running process: the same object has to answer for
        # tomorrow without being rebuilt.
        clock.today = date(2026, 12, 12)
        self.assertEqual(dates.next_important_date_string(), "13 days until Christmas!")

        clock.today = date(2026, 12, 24)
        self.assertEqual(dates.next_important_date_string(), "1 day until Christmas!")

    def test_countdown_moves_on_once_a_date_has_passed(self):
        clock = Clock(date(2026, 12, 10))
        dates = Dates(CHRISTMAS, clock)

        clock.today = date(2026, 12, 26)
        self.assertEqual(dates.next_important_date_string(), "90 days until Opening Day 2027!")

    def test_countdown_survives_a_failed_season_fetch(self):
        with mock.patch(
            "mlb_led_scoreboard_news.dates.statsapi.get",
            side_effect=Exception("statsapi unreachable"),
        ):
            with mock.patch("bullpen.logging.LOGGER.exception"):
                dates = Dates(CHRISTMAS, Clock(date(2026, 12, 10)))

        # The board can lose its network; the configured countdown should still render
        # rather than raising out of the ticker.
        self.assertEqual(dates.next_important_date_string(), "15 days until Christmas!")

    def test_no_countdown_without_season_data_or_config(self):
        with mock.patch(
            "mlb_led_scoreboard_news.dates.statsapi.get",
            side_effect=Exception("statsapi unreachable"),
        ):
            with mock.patch("bullpen.logging.LOGGER.exception"):
                dates = Dates([], Clock(date(2026, 12, 10)))

        self.assertIsNone(dates.next_important_date_string())


if __name__ == "__main__":
    unittest.main()
