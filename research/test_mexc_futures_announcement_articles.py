import unittest

from mexc_futures_announcement_articles import (
    ArticleHTMLParser,
    normalize_pair,
    parse_article_html,
    parse_event_timestamp,
)


class MEXCFuturesAnnouncementArticleTests(unittest.TestCase):
    def candidate(self, title, kind="POSSIBLE_FUTURES_LISTING", url="https://www.mexc.com/announcements/article/example"):
        return {
            "title": title,
            "url": url,
            "post_time_ms": 1796212500000,
            "post_time_utc": "2026-12-02T11:55:00Z",
            "candidate_type": kind,
        }

    def test_listing_article_with_usdt_m_and_explicit_utc_event_time(self):
        article = b"""
        <html><body>
        <h1>MEXC to List RITUALUSDT USDT-M Futures on Dec 2, 2026, 12:00 (UTC)</h1>
        <a href="/announcements/all?category=futures">#Futures</a>
        <p>We are pleased to announce the listing of RITUALUSDT Futures.</p>
        <p>Thank you for trading with MEXC Futures!</p>
        </body></html>
        """
        parsed = parse_article_html(article, self.candidate(
            "MEXC to List RITUALUSDT USDT-M Futures on Dec 2, 2026, 12:00 (UTC)"
        ))
        self.assertEqual(parsed["review_status"], "PRIMARY_SOURCE_EVENT_PARSED")
        self.assertEqual(parsed["event_type"], "LISTING")
        self.assertEqual(parsed["event_time_utc"], "2026-12-02T12:00:00Z")
        self.assertEqual(parsed["pairs"][0]["pair_as_published"], "RITUALUSDT")
        self.assertEqual(parsed["pairs"][0]["candidate_mexc_symbol"], "RITUAL_USDT")
        self.assertEqual(parsed["article_published_at_utc"], "2026-12-02T11:55:00Z")

    def test_duplicate_responsive_tables_emit_one_pair_event(self):
        article = b"""
        <html><body>
        <h1>MEXC to List KIMCHIUSDT USDT-M Futures on Oct 21, 2026, 15:45 (UTC)</h1>
        <a>#Futures</a>
        <p>USDT-M Perpetual Futures listing.</p>
        <table>
          <tr><th>Futures Pair</th><th>Listing Time</th></tr>
          <tr><td>KIMCHIUSDT</td><td>Oct 21, 2026, 15:45 (UTC)</td></tr>
        </table>
        <table>
          <tr><th>Futures Pair</th><th>Listing Time</th></tr>
          <tr><td>KIMCHIUSDT</td><td>Oct 21, 2026, 15:45 (UTC)</td></tr>
        </table>
        </body></html>
        """
        parsed = parse_article_html(article, self.candidate(
            "MEXC to List KIMCHIUSDT USDT-M Futures on Oct 21, 2026, 15:45 (UTC)"
        ))
        self.assertEqual(parsed["review_status"], "PRIMARY_SOURCE_EVENT_PARSED")
        self.assertEqual(len(parsed["pairs"]), 1)
        self.assertEqual(parsed["pairs"][0]["candidate_mexc_symbol"], "KIMCHI_USDT")

    def test_listing_table_extracts_pair_and_labelled_launch_time(self):
        article = b"""
        <html><body>
        <h1>KIMCHIUSDT Perpetual Futures Listing</h1>
        <a>#Futures</a>
        <p>Perpetual Futures will be listed.</p>
        <table>
          <tr><th>Futures Pair</th><th>Listing Time</th><th>Leverage</th></tr>
          <tr><td>KIMCHIUSDT</td><td>Oct 21, 2026, 15:45 (UTC)</td><td>20x</td></tr>
        </table>
        </body></html>
        """
        parsed = parse_article_html(article, self.candidate(
            "MEXC to List KIMCHIUSDT Perpetual Futures", url="https://www.mexc.com/announcements/article/kimchi"
        ))
        self.assertEqual(parsed["review_status"], "PRIMARY_SOURCE_EVENT_PARSED")
        self.assertEqual(parsed["event_time_utc"], "2026-10-21T15:45:00Z")
        self.assertEqual(parsed["event_time_source"], "EXPLICIT_TABLE_COLUMN")
        self.assertEqual(parsed["pairs"][0]["pair_as_published"], "KIMCHIUSDT")

    def test_multi_pair_usdt_m_delisting_extracts_each_base_and_exact_time(self):
        title = (
            "Delisting of SYN, SANTOS, 牛逼, GPN, TSN, RRC, FTAI, CART and MTZ "
            "USDT-M Perpetual Futures Pairs [Dec 5, 2026, 07:00 (UTC)]"
        )
        article = b"""
        <html><body>
        <h1>Delisting notice</h1><a>#Futures</a>
        <p>MEXC will be delisting the listed USDT-M Perpetual Futures pairs on Dec 5, 2026, 07:00 (UTC).</p>
        </body></html>
        """
        parsed = parse_article_html(article, self.candidate(title, "POSSIBLE_FUTURES_DELISTING"))
        self.assertEqual(parsed["review_status"], "PRIMARY_SOURCE_EVENT_PARSED")
        self.assertEqual(parsed["event_type"], "DELISTING")
        self.assertEqual(parsed["event_time_utc"], "2026-12-05T07:00:00Z")
        self.assertEqual(len(parsed["pairs"]), 9)
        self.assertEqual(parsed["pairs"][0]["pair_as_published"], "SYNUSDT")
        self.assertEqual(parsed["pairs"][-1]["pair_as_published"], "MTZUSDT")

    def test_single_pair_delisting_extracts_explicit_ticker(self):
        title = "Delisting of KORUSDT Perpetual Futures Pair [Dec 7, 2026, 13:00 (UTC)]"
        article = b"""
        <html><body><h1>Delisting of KORUSDT Perpetual Futures Pair</h1>
        <a>#Futures</a>
        <p>MEXC will be delisting the KORUSDT Perpetual Futures pair on Dec 7, 2026, 13:00 (UTC).</p>
        </body></html>
        """
        parsed = parse_article_html(article, self.candidate(title, "POSSIBLE_FUTURES_DELISTING"))
        self.assertEqual(parsed["review_status"], "PRIMARY_SOURCE_EVENT_PARSED")
        self.assertEqual(parsed["pairs"][0]["candidate_mexc_symbol"], "KOR_USDT")

    def test_related_article_stock_futures_footer_does_not_exclude_crypto_perpetual(self):
        article = b"""
        <html><body>
        <h1>MEXC to List FLOAT USDT-M Futures on Nov 9, 2026, 12:30 (UTC)</h1>
        <a>#Futures</a>
        <p>MEXC will list FLOAT USDT-M Futures on Nov 9, 2026, 12:30 (UTC).</p>
        <h3>Related Articles</h3>
        <h4>First in Market: MEXC to List WULF and DECK Stock Futures</h4>
        <a>#Stocks</a><a>#Futures</a>
        </body></html>
        """
        parsed = parse_article_html(article, self.candidate(
            "MEXC to List FLOAT USDT-M Futures on Nov 9, 2026, 12:30 (UTC)"
        ))
        self.assertEqual(parsed["review_status"], "PRIMARY_SOURCE_EVENT_PARSED")
        self.assertTrue(parsed["article_category_futures_tag"])
        self.assertFalse(parsed["article_category_stocks_tag"])
        self.assertFalse(parsed["stock_product_mentioned"])
        self.assertEqual(parsed["pairs"][0]["candidate_mexc_symbol"], "FLOAT_USDT")

    def test_stock_futures_article_is_excluded_even_with_futures_tag(self):
        article = b"""
        <html><body><h1>First in Market: MEXC to List NTSK and DXCM Stock Futures</h1>
        <a>#Stocks</a><a>#Futures</a>
        <p>MEXC will launch NTSK and DXCM Stock Futures.</p>
        </body></html>
        """
        parsed = parse_article_html(article, self.candidate(
            "First in Market: MEXC to List NTSK and DXCM Stock Futures"
        ))
        self.assertEqual(parsed["review_status"], "EXCLUDED_STOCK_FUTURES")
        self.assertIn("STOCK_FUTURES_EXCLUDED", parsed["review_reasons"])

    def test_missing_futures_category_tag_is_not_accepted(self):
        article = b"""
        <html><body><h1>MEXC to List RITUALUSDT USDT-M Futures on Dec 2, 2026, 12:00 (UTC)</h1>
        <p>USDT-M Futures listing</p></body></html>
        """
        parsed = parse_article_html(article, self.candidate(
            "MEXC to List RITUALUSDT USDT-M Futures on Dec 2, 2026, 12:00 (UTC)"
        ))
        self.assertEqual(parsed["review_status"], "REVIEW_REQUIRED")
        self.assertIn("FUTURES_CATEGORY_TAG_MISSING", parsed["review_reasons"])

    def test_publication_date_is_never_used_as_event_time(self):
        article = b"""
        <html><body><h1>MEXC to List RITUALUSDT USDT-M Futures</h1>
        <p>Posted Dec 1, 2026. Futures listing details coming soon.</p>
        <a>#Futures</a></body></html>
        """
        parsed = parse_article_html(article, self.candidate("MEXC to List RITUALUSDT USDT-M Futures"))
        self.assertIsNone(parsed["event_time_utc"])
        self.assertEqual(parsed["review_status"], "REVIEW_REQUIRED")

    def test_date_only_event_is_not_promoted_to_minute_precision(self):
        timestamp, precision = parse_event_timestamp("Listing Time: Dec 2, 2026 (UTC)")
        self.assertEqual(timestamp, "2026-12-02T00:00:00Z")
        self.assertEqual(precision, "DATE")

    def test_unzoned_event_time_is_not_assumed_to_be_utc(self):
        self.assertEqual(parse_event_timestamp("Listing Time: Dec 2, 2026, 12:00"), (None, None))
        self.assertEqual(parse_event_timestamp("Delisting Time: 2026-12-05 07:00"), (None, None))

    def test_iso_utc_event_time_parsing(self):
        timestamp, precision = parse_event_timestamp("Delisting Time: 2026-12-05 07:00 UTC")
        self.assertEqual(timestamp, "2026-12-05T07:00:00Z")
        self.assertEqual(precision, "MINUTE")

    def test_pair_normalization_preserves_source_pair(self):
        self.assertEqual(normalize_pair("RITUALUSDT"), {
            "pair_as_published": "RITUALUSDT",
            "base_asset": "RITUAL",
            "quote_asset": "USDT",
            "candidate_mexc_symbol": "RITUAL_USDT",
        })
        self.assertEqual(normalize_pair("RITUAL_USDT")["candidate_mexc_symbol"], "RITUAL_USDT")

    def test_parser_ignores_script_and_style_text(self):
        parser = ArticleHTMLParser()
        parser.feed("<html><script>fake fake #Futures</script><style>noise</style><p>real text</p></html>")
        self.assertEqual(parser.text, "real text")


if __name__ == "__main__":
    unittest.main()
