"""Offline regression checks for the external bibliography checker."""
import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_source_urls as urls


class SourceUrlTests(unittest.TestCase):
    def test_page_collection_deduplicates_fragments_and_ignores_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sources.md"
            path.write_text("# Sources\n\n[A](https://example.com/a#one) "
                            "[B](https://example.com/a#two) "
                            "[A again](https://example.com/a#one) [Local](#s01)\n\n"
                            "```text\n[Example](https://example.com/ignored)\n```\n",
                            encoding="utf-8")
            self.assertEqual(urls.source_pages(path), {
                "https://example.com/a": ["https://example.com/a#one",
                                          "https://example.com/a#two"]})

    def test_overlapping_bibliographies_share_one_request(self):
        page = "https://example.com/doc"
        sources = [{page: [page + "#a"]}, {page: [page + "#a", page + "#b"]}]
        result = {"page": page, "state": "reachable", "http_statuses": [200]}
        with patch.object(urls, "source_pages", side_effect=sources), \
                patch.object(urls, "check_page", return_value=result) as check, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(urls.main(), 0)
        check.assert_called_once_with(page)
        self.assertEqual(json.loads(output.getvalue())["results"][0]["references"],
                         [page + "#a", page + "#b"])

    def test_invalid_url_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sources.md"
            path.write_text("[Bad](ftp://example.com/file)", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Invalid bibliography URL"):
                urls.source_pages(path)

    def test_http_status_uses_bounded_get(self):
        response = subprocess.CompletedProcess([], 0, stdout=b"200")
        with patch.object(urls.subprocess, "run", return_value=response) as run:
            self.assertEqual(urls.request_status("https://example.com/a"), 200)
            command = run.call_args.args[0]
            self.assertEqual(command[:2], ["curl", "--disable"])
            self.assertNotIn("--head", command)
            self.assertIn("--max-time", command)
            self.assertIn("--proto-redir", command)
            self.assertEqual(command[command.index("--output") + 1], urls.os.devnull)
            self.assertEqual(run.call_args.kwargs["stderr"], subprocess.DEVNULL)
            self.assertEqual(command[-2:], ["--url", "https://example.com/a"])

    def test_transport_failure_is_not_http_missing(self):
        for code, stdout in [(7, b"000"), (28, b"404"), (0, b"000"), (0, b"error"), (0, b"\xd4\xff0")]:
            with self.subTest(code=code, stdout=stdout), patch.object(
                    urls.subprocess, "run",
                    return_value=subprocess.CompletedProcess([], code, stdout=stdout, stderr="")):
                self.assertIsNone(urls.request_status("https://example.com/a"))
        with patch.object(urls.subprocess, "run", side_effect=subprocess.TimeoutExpired([], 15)):
            self.assertIsNone(urls.request_status("https://example.com/a"))

    def test_classification_requires_repeated_missing_observations(self):
        for sequence, expected in [
            ([200], "reachable"), ([204], "reachable"),
            ([404, 410], "missing"), ([410, 410], "missing"),
            ([404, 200], "reachable"), ([404, None], "inconclusive"),
            ([403, 403], "inconclusive"), ([429, 429], "inconclusive"),
            ([503, 502], "inconclusive"), ([None, None], "inconclusive"),
        ]:
            with self.subTest(sequence=sequence), patch.object(
                    urls, "request_status", side_effect=sequence) as request:
                result = urls.check_page("https://example.com/a")
                self.assertEqual(result["state"], expected)
                self.assertEqual(result["http_statuses"], sequence)
                self.assertEqual(request.call_count, len(sequence))

    def test_summary_does_not_report_unknown_as_success(self):
        pages = {"https://example.com/a": ["https://example.com/a#one"]}
        for state, exit_code in [("reachable", 0), ("missing", 1), ("inconclusive", 2)]:
            result = {"page": "https://example.com/a", "state": state, "http_statuses": [None]}
            with self.subTest(state=state), patch.object(urls, "source_pages", return_value=pages), \
                    patch.object(urls, "check_page", return_value=result), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(urls.main(), exit_code)
                report = json.loads(output.getvalue())
                self.assertEqual(report["counts"], {state: 1})
                self.assertEqual(report["results"][0]["references"], pages["https://example.com/a"])


if __name__ == "__main__":
    unittest.main()
