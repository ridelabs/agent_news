import unittest

from app.services.crawl_service import _extract_json_array


class TestExtractJsonArray(unittest.TestCase):
    def test_plain_array(self):
        text = '[{"url": "https://a.com", "summary": "x", "reasoning": "y"}]'
        got = _extract_json_array(text)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["url"], "https://a.com")
        self.assertEqual(got[0]["summary"], "x")
        self.assertEqual(got[0]["reasoning"], "y")

    def test_extra_data_after_array(self):
        text = '[{"url": "https://a.com", "summary": "x", "reasoning": "y"}]\nHere are the articles I found.'
        got = _extract_json_array(text)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["url"], "https://a.com")

    def test_extra_data_same_line(self):
        text = '[] extra text and more'
        got = _extract_json_array(text)
        self.assertEqual(got, [])

    def test_brackets_inside_strings(self):
        text = '[{"reasoning": "See [this] and ] that"}]'
        got = _extract_json_array(text)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["reasoning"], "See [this] and ] that")

    def test_escaped_quote_in_string(self):
        text = '[{"summary": "He said \\"hello\\""}]'
        got = _extract_json_array(text)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["summary"], 'He said "hello"')

    def test_empty_array(self):
        text = "[]"
        got = _extract_json_array(text)
        self.assertEqual(got, [])

    def test_whitespace_stripped(self):
        text = "  \n  [{}]  \n  "
        got = _extract_json_array(text)
        self.assertEqual(got, [{}])

    def test_nested_arrays(self):
        text = '[[1, 2], ["a", "b"]]'
        got = _extract_json_array(text)
        self.assertEqual(got, [[1, 2], ["a", "b"]])

    def test_multiple_articles(self):
        text = '''[
            {"url": "https://a.com", "summary": "A", "reasoning": "r1"},
            {"url": "https://b.com", "summary": "B", "reasoning": "r2"}
        ]'''
        got = _extract_json_array(text)
        self.assertEqual(len(got), 2)
        self.assertEqual(got[0]["url"], "https://a.com")
        self.assertEqual(got[1]["url"], "https://b.com")

    def test_no_array_raises(self):
        text = "Just some text, no JSON array here."
        with self.assertRaises(ValueError) as ctx:
            _extract_json_array(text)
        self.assertIn("No JSON array found", str(ctx.exception))

    def test_unclosed_array_raises(self):
        text = '[{"url": "https://a.com"'
        with self.assertRaises(ValueError) as ctx:
            _extract_json_array(text)
        self.assertIn("Unclosed JSON array", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
