"""C359 data semantics use synthetic text only; no network or real corpus."""

from contextlib import ExitStack
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.request
import zipfile

from fold_lm.v05_benchmarks import c359_wikitext_data as data


def _groups(train=(), dev=(), test=()):
    return {split: [{"id": f"{split}/{i}", "text": text} for i, text in enumerate(texts)]
            for split, texts in (("TRAIN", train), ("DEV", dev), ("TEST", test))}


class ArticleAndPrefixTests(unittest.TestCase):
    def test_blank_surrounded_headings_distinguish_article_from_table(self):
        raw = (b"\n\n = First = \n\nKeep Upper CASE.\n = Goals ; A = \n"
               b"table value\n\n = = Section = = \n\nStill first.\n\n = Second = \n\nSecond body.\n")
        rows = data._parse_documents(raw, "TRAIN", 2)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["title"], "First")
        self.assertIn(" = Goals ; A = \n", rows[0]["text"])
        self.assertIn(" = = Section = = \n", rows[0]["text"])
        self.assertEqual(rows[1]["text"], "\nSecond body.\n")

    def test_body_removes_title_only(self):
        raw = "\n\n = Article = \n\n  Keep Ä TEXT\t and spaces.\n\n".encode()
        row = data._parse_documents(raw, "DEV", 1)[0]
        body = "\n  Keep Ä TEXT\t and spaces.\n\n".encode()
        self.assertEqual(row["text"].encode(), body)
        self.assertEqual(row["body_sha256"], hashlib.sha256(body).hexdigest())

    def test_unregistered_article_count_rejected(self):
        with self.assertRaisesRegex(ValueError, "boundary count"):
            data._parse_documents(b"\n\n = One = \n\nbody\n", "TRAIN", 2)

    def test_nonblank_preamble_rejected(self):
        with self.assertRaisesRegex(ValueError, "preamble"):
            data._parse_documents(b"hidden preamble\n\n = One = \n\nbody\n", "TRAIN", 1)

    def test_crlf_and_bom_are_not_silently_normalized(self):
        for raw in (b"\r\n = One = \r\n\r\nbody\r\n", b"\xef\xbb\xbf\n = One = \n\nbody\n"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                data._parse_documents(raw, "TRAIN", 1)

    def test_invalid_utf8_is_rejected(self):
        with self.assertRaises(UnicodeDecodeError):
            data._parse_documents(b"\n = One = \n\n\xff\n", "TRAIN", 1)

    def test_utf8_prefix_drops_only_incomplete_final_character(self):
        raw = "AあB".encode()
        self.assertEqual(data._utf8_prefix(raw, 3), "A")
        self.assertEqual(data._utf8_prefix(raw, 4), "Aあ")
        self.assertEqual(data._utf8_prefix(raw, 100), "AあB")

    def test_prefix_does_not_change_case_or_whitespace(self):
        self.assertEqual(data._utf8_prefix(b"\n A\tB  ", 7), "\n A\tB  ")

    def test_prefix_rejects_invalid_input_and_empty_prefix(self):
        with self.assertRaises(UnicodeDecodeError):
            data._utf8_prefix(b"a\xffb", 1)
        with self.assertRaises(ValueError):
            data._utf8_prefix("あ".encode(), 1)


class DuplicateTests(unittest.TestCase):
    def test_raw_cross_split_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError, "exact"):
            data._audit_duplicates(_groups(["some words"], ["some words"]))

    def test_ascii_case_whitespace_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError, "normalized"):
            data._audit_duplicates(_groups(["  UPPER\tWords\n"], ["upper words"]))

    def test_duplicate_within_train_does_not_claim_cross_split_leak(self):
        audit = data._audit_duplicates(_groups(["same words", "same words"]))
        self.assertEqual(audit["cross_split_pairs"], 0)

    def test_eighty_percent_jaccard_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Jaccard"):
            data._audit_duplicates(_groups(["a b c d e f g h"], ["a b c d e f g h i"]))

    def test_contained_short_document_rejected_even_with_low_jaccard(self):
        with self.assertRaisesRegex(ValueError, "containment"):
            data._audit_duplicates(_groups(["a b c d e f g h i j k l m n o p"], ["a b c d e f"]))

    def test_below_threshold_passes_with_exact_integer_counts(self):
        audit = data._audit_duplicates(_groups(["a b c d e f g h i"], ["a b c d e f g x y"]))
        self.assertTrue(audit["passed"])
        self.assertEqual(audit["maximum_jaccard"]["shared"], 3)
        self.assertEqual(audit["maximum_jaccard"]["denominator"], 7)
        self.assertEqual(audit["maximum_containment"]["denominator"], 5)


class WindowTests(unittest.TestCase):
    def test_targets_cover_utf8_bytes_and_eos_exactly_once(self):
        text = "AあB" * 40
        rows = data.make_windows([{"id": "synthetic", "text": text}], seq_len=128)
        self.assertEqual([v for row in rows for v in row["targets"]], [*text.encode(), data.EOS])
        self.assertEqual(rows[0]["inputs"][0], data.BOS)
        for row in rows:
            self.assertEqual(len(row["inputs"]), len(row["targets"]))
            self.assertLessEqual(len(row["inputs"]), 128)
            self.assertNotIn(data.PAD, row["inputs"])
            self.assertNotIn(data.IGNORE_INDEX, row["targets"])

    def test_exact_multiple_gets_a_final_eos_window(self):
        rows = data.make_windows([{"id": "exact", "text": "x" * 256}])
        self.assertEqual([r["offset"] for r in rows], [0, 128, 256])
        self.assertEqual(rows[-1]["inputs"], [ord("x")])
        self.assertEqual(rows[-1]["targets"], [data.EOS])

    def test_windows_never_cross_document_boundary(self):
        rows = data.make_windows([{"id": "one", "text": "a"}, {"id": "two", "text": "b"}])
        self.assertEqual([r["inputs"] for r in rows], [[data.BOS, 97], [data.BOS, 98]])
        self.assertEqual([r["targets"] for r in rows], [[97, data.EOS], [98, data.EOS]])

    def test_next_window_input_starts_at_its_own_registered_offset(self):
        rows = data.make_windows([{"id": "offset", "text": "abcdef"}], seq_len=3)
        self.assertEqual([r["inputs"] for r in rows], [[data.BOS, 97, 98], [99, 100, 101], [102]])
        self.assertEqual([r["targets"] for r in rows], [[97, 98, 99], [100, 101, 102], [data.EOS]])

    def test_duplicate_ids_and_bad_sequence_length_rejected(self):
        with self.assertRaises(ValueError):
            data.make_windows([{"id": "same", "text": "a"}, {"id": "same", "text": "b"}])
        for length in (0, -1, True):
            with self.subTest(length=length), self.assertRaises(ValueError):
                data.make_windows([], seq_len=length)


class SyntheticCacheTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.folder = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        source_members = {}
        member_bytes = {}
        for split, count in (("TRAIN", 2), ("DEV", 1), ("TEST", 1)):
            articles = []
            for index in range(count):
                words = [hashlib.sha256(f"fixture/{split}/{index}/{i}".encode()).hexdigest()[:8] for i in range(70)]
                articles.append(f" = Synthetic {split} {index} = \n\n" + " ".join(words) + "\n\n")
            raw = ("\n\n" + "".join(articles)).encode()
            name = data.SOURCE_MEMBERS[split]["name"]
            member_bytes[name] = raw
            source_members[split] = {"name": name, "bytes": len(raw), "sha256": data._sha(raw), "documents": count}
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("wikitext-2-raw/", b"")
            for name, raw in member_bytes.items():
                archive.writestr(name, raw)
        self.archive_raw = stream.getvalue()
        selection = {split: {"count": 2 if split == "TRAIN" else 1, "max_utf8_bytes": 128 if split == "TRAIN" else 64}
                     for split in ("TRAIN", "DEV", "TEST", "TRAIN_PROBE")}
        for name, value in (("ARCHIVE_BYTES", len(self.archive_raw)), ("ARCHIVE_SHA256", data._sha(self.archive_raw)),
                            ("SOURCE_MEMBERS", source_members), ("SELECTION", selection)):
            self.stack.enter_context(patch.object(data, name, value))
        self.expected = data._build_bundle(self.archive_raw)
        self.stack.enter_context(patch.object(data, "EXPECTED_MANIFEST_SHA256", data._sha(data.canonical_bytes(self.expected["manifest"]))))
        self.archive = self.folder / "synthetic.zip"
        self.archive.write_bytes(self.archive_raw)
        self.destination = self.folder / "cache"

    def prepare(self):
        return data.prepare_data(self.destination, self.archive, allow_download=False)

    def test_public_prepare_and_reconstruct_match_synthetic_bundle(self):
        actual = self.prepare()
        self.assertEqual(actual, self.expected)
        self.assertEqual(data.load_prepared(self.destination), self.expected)
        self.assertEqual(set(p.name for p in self.destination.iterdir()), {"archive.zip", "documents.json", "manifest.json"})

    def test_hash_order_and_probe_alias_contract(self):
        bundle = self.prepare()
        train = bundle["documents"]["TRAIN"]
        self.assertEqual([r["body_sha256"] for r in train], sorted(r["body_sha256"] for r in train))
        probe = bundle["documents"]["TRAIN_PROBE"][0]
        self.assertEqual(probe["source_id"], train[0]["source_id"])
        self.assertNotEqual(probe["id"], train[0]["id"])
        self.assertEqual(probe["text"], train[0]["text"][:64])
        self.assertEqual(set(data.evaluation_windows(bundle)), {"TRAIN_PROBE", "DEV", "TEST"})
        self.assertTrue(data.training_windows(bundle))

    def test_reuse_does_not_download_or_rewrite(self):
        self.prepare()
        before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.destination.iterdir()}
        with patch.object(data, "_download_archive", side_effect=AssertionError("network forbidden")):
            data.prepare_data(self.destination)
        self.assertEqual(before, {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.destination.iterdir()})

    def test_partial_cache_is_preserved_and_rejected(self):
        self.destination.mkdir()
        partial = self.destination / "archive.zip"
        partial.write_bytes(b"incomplete")
        with patch.object(data, "_download_archive", side_effect=AssertionError("network forbidden")):
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                data.prepare_data(self.destination)
        self.assertEqual(partial.read_bytes(), b"incomplete")

    def test_tampered_documents_rejected_even_without_reconstruction(self):
        self.prepare()
        target = self.destination / "documents.json"
        changed = target.read_bytes() + b" "
        target.write_bytes(changed)
        with self.assertRaises(ValueError):
            data.load_prepared(self.destination, verify=False)
        self.assertEqual(target.read_bytes(), changed)

    def test_tampered_archive_and_manifest_are_rejected(self):
        self.prepare()
        for name in ("archive.zip", "manifest.json"):
            path = self.destination / name
            original = path.read_bytes()
            path.write_bytes(bytes([original[0] ^ 1]) + original[1:])
            with self.subTest(name=name), self.assertRaises(ValueError):
                data.load_prepared(self.destination, verify=False)
            path.write_bytes(original)

    def test_extra_cache_file_is_not_ignored_or_deleted(self):
        self.prepare()
        extra = self.destination / "unexpected.txt"
        extra.write_text("retain")
        with self.assertRaises(ValueError):
            data.prepare_data(self.destination)
        self.assertEqual(extra.read_text(), "retain")

    def test_absent_cache_cannot_trigger_network_when_disabled(self):
        with self.assertRaisesRegex(ValueError, "download disabled"):
            data.prepare_data(self.destination, allow_download=False)
        self.assertFalse(self.destination.exists())

    def test_bad_explicit_archive_does_not_get_ignored_when_cache_exists(self):
        self.prepare()
        self.archive.write_bytes(b"bad")
        with self.assertRaises(ValueError):
            data.prepare_data(self.destination, self.archive)
        self.assertEqual(data.load_prepared(self.destination), self.expected)

    def test_failed_staging_never_publishes_partial_cache(self):
        real_write = data._write_new
        calls = []
        def fail_second(path, raw):
            calls.append(path)
            if len(calls) == 2:
                raise OSError("synthetic write failure")
            real_write(path, raw)
        with patch.object(data, "_write_new", side_effect=fail_second):
            with self.assertRaises(OSError):
                self.prepare()
        self.assertFalse(self.destination.exists())
        self.assertEqual(len(calls), 2)
        self.assertTrue(calls[0].is_file())

    def test_caller_cannot_mutate_source_constants_through_returned_manifest(self):
        prepared = self.prepare()
        prepared["manifest"]["source_archive"]["members"]["TRAIN"]["bytes"] = -1
        prepared["manifest"]["processing"]["selection"]["TRAIN"]["count"] = -1
        self.assertGreater(data.SOURCE_MEMBERS["TRAIN"]["bytes"], 0)
        self.assertEqual(data.SELECTION["TRAIN"]["count"], 2)


class TransportAndJsonTests(unittest.TestCase):
    def test_noncanonical_duplicate_and_nonfinite_json_rejected(self):
        for raw in (b'{"a":1,"a":2}\n', b'{"a":NaN}\n', b'{ "a": 1 }\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                data._json_from_bytes(raw)

    def test_insecure_and_unregistered_redirects_rejected(self):
        handler = data._BoundedRedirects()
        request = urllib.request.Request(data.ARCHIVE_URL)
        for url in ("http://huggingface.co/file", "https://example.com/file", "https://user:password@huggingface.co/file"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                handler.redirect_request(request, None, 302, "redirect", {}, url)

    def test_download_checks_final_bytes_not_just_content_length(self):
        class Response(io.BytesIO):
            status = 200
            headers = {}
        expected = b"synthetic archive"
        for body in (expected + b"!", expected[:-1], b"x" * len(expected)):
            response = Response(body)
            with self.subTest(size=len(body)), patch.object(data, "ARCHIVE_BYTES", len(expected)), \
                 patch.object(data, "ARCHIVE_SHA256", data._sha(expected)), \
                 patch("urllib.request.build_opener") as opener:
                opener.return_value.open.return_value = response
                with self.assertRaises(ValueError):
                    data._download_archive()


if __name__ == "__main__":
    unittest.main()
