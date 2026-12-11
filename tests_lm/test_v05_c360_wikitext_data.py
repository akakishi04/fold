"""C360 data contracts use artificial corpus bytes only, with no network."""

from contextlib import ExitStack
import copy
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.request
import zipfile

from fold_lm.v05_benchmarks import c360_wikitext_data as data


def _groups(train=(), dev=(), test=()):
    return {split: [{"id": f"{split}/{i}", "text": text} for i, text in enumerate(texts)]
            for split, texts in (("TRAIN", train), ("DEV", dev), ("TEST", test))}


def _zip(member_bytes):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, raw in {"wikitext-2-raw/": b"", **member_bytes}.items():
            entry = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, raw)
    return stream.getvalue()


def _fixture():
    source_members, member_bytes, source = {}, {}, {}
    for split, count in (("TRAIN", 4), ("DEV", 3), ("TEST", 6)):
        articles = []
        for index in range(count):
            words = [hashlib.sha256(f"c360fixture/{split}/{index}/{i}".encode()).hexdigest()[:8]
                     for i in range(90)]
            articles.append(f" = Synthetic {split} {index} = \n\n" + " ".join(words) + "\n\n")
        raw = ("\n\n" + "".join(articles)).encode()
        name = data.SOURCE_MEMBERS[split]["name"]
        member_bytes[name] = raw
        source_members[split] = {"name": name, "bytes": len(raw), "sha256": data._sha(raw), "documents": count}
        source[split] = data._parse_documents(raw, split, count)
    archive_raw = _zip(member_bytes)
    test_ranking = sorted(source["TEST"], key=lambda row: (row["body_sha256"], row["id"]))
    constants = {
        "ARCHIVE_BYTES": len(archive_raw), "ARCHIVE_SHA256": data._sha(archive_raw),
        "SOURCE_MEMBERS": source_members,
        "SELECTION": {split: {"count": 3 if split == "TRAIN" else 2,
                              "max_utf8_bytes": 128 if split == "TRAIN" else 64}
                      for split in (*data.SOURCE_SPLITS, "TRAIN_PROBE")},
        "C359_EXCLUDED_TEST_SOURCE_IDS": tuple(row["id"] for row in test_ranking[:2]),
        "C359_MANIFEST_SHA256": data._sha(b"synthetic C359 manifest"),
    }
    return archive_raw, constants, source, member_bytes


class _SyntheticFixture(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.folder = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.archive_raw, constants, self.source, self.member_bytes = _fixture()
        for name, value in constants.items():
            self.stack.enter_context(patch.object(data, name, value))
        self.expected = data._build_bundle(self.archive_raw)
        self.stack.enter_context(patch.object(data, "EXPECTED_MANIFEST_SHA256",
                                             data._sha(data.canonical_bytes(self.expected["manifest"]))))
        self.archive = self.folder / "synthetic.zip"
        self.archive.write_bytes(self.archive_raw)
        self.destination = self.folder / "c360-wikitext-byte-v1"

    def prepare(self):
        return data.prepare_data(self.destination, self.archive, allow_download=False)


class ArticleAndWindowTests(unittest.TestCase):
    def test_title_only_removal_preserves_body_bytes(self):
        body = "\n  Keep Ä TEXT\t and spaces.\n = = Section = = \n\n".encode()
        row = data._parse_documents(b"\n\n = Article = \n" + body, "DEV", 1)[0]
        self.assertEqual(row["text"].encode(), body)
        self.assertEqual(row["body_sha256"], hashlib.sha256(body).hexdigest())

    def test_blank_surrounding_distinguishes_article_from_table(self):
        raw = (b"\n\n = First = \n\nKeep.\n = Table entry = \nvalue\n\n"
               b" = Second = \n\nSecond body.\n")
        rows = data._parse_documents(raw, "TRAIN", 2)
        self.assertIn(" = Table entry = \n", rows[0]["text"])
        self.assertEqual(rows[1]["source_ordinal"], 1)

    def test_invalid_source_encoding_and_boundaries_rejected(self):
        cases = (b"\n = One = \n\n\xff\n", b"\r\n = One = \r\n\r\nbody\r\n",
                 b"\xef\xbb\xbf\n = One = \n\nbody\n", b"preamble\n\n = One = \n\nbody\n",
                 b"\n = One = \n\nbody\n\n = Two = \n\nother\n")
        for raw in cases:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                data._parse_documents(raw, "TRAIN", 1)

    def test_utf8_prefix_cuts_only_incomplete_final_character(self):
        raw = "AあB".encode()
        self.assertEqual(data._utf8_prefix(raw, 3), "A")
        self.assertEqual(data._utf8_prefix(raw, 4), "Aあ")
        self.assertEqual(data._utf8_prefix(raw, 100), "AあB")
        with self.assertRaises(UnicodeDecodeError):
            data._utf8_prefix(b"a\xffb", 1)

    def test_targets_cover_each_utf8_byte_and_eos_once(self):
        text = "AあB" * 40
        rows = data.make_windows([{"id": "synthetic", "text": text}])
        self.assertEqual([value for row in rows for value in row["targets"]], [*text.encode(), data.EOS])
        self.assertEqual(rows[0]["inputs"][0], data.BOS)
        for row in rows:
            self.assertEqual(len(row["inputs"]), len(row["targets"]))
            self.assertLessEqual(len(row["inputs"]), data.SEQUENCE_LENGTH)
            self.assertNotIn(data.PAD, row["inputs"])
            self.assertNotIn(data.IGNORE_INDEX, row["targets"])

    def test_window_offset_alignment_and_document_boundaries(self):
        rows = data.make_windows([{"id": "one", "text": "abcdef"}, {"id": "two", "text": "x"}], seq_len=3)
        self.assertEqual([r["inputs"] for r in rows], [[data.BOS, 97, 98], [99, 100, 101], [102], [data.BOS, 120]])
        self.assertEqual([r["targets"] for r in rows], [[97, 98, 99], [100, 101, 102], [data.EOS], [120, data.EOS]])
        self.assertEqual([r["offset"] for r in rows], [0, 3, 6, 0])

    def test_exact_multiple_has_an_extra_eos_window(self):
        rows = data.make_windows([{"id": "multiple", "text": "x" * 256}])
        self.assertEqual([len(row["targets"]) for row in rows], [128, 128, 1])
        self.assertEqual(rows[-1]["targets"], [data.EOS])

    def test_duplicate_ids_and_invalid_sequence_lengths_rejected(self):
        with self.assertRaises(ValueError):
            data.make_windows([{"id": "same", "text": "a"}, {"id": "same", "text": "b"}])
        for length in (0, -1, True):
            with self.subTest(length=length), self.assertRaises(ValueError):
                data.make_windows([], seq_len=length)


class DuplicateTests(unittest.TestCase):
    def test_raw_and_normalized_cross_split_duplicates_rejected(self):
        for right in ("UPPER Words", "  upper\twords\n"):
            with self.subTest(right=right), self.assertRaisesRegex(ValueError, "exact|normalized"):
                data._audit_duplicates(_groups(["UPPER Words"], [right]))

    def test_exact_jaccard_boundary_rejected(self):
        with self.assertRaisesRegex(ValueError, "Jaccard"):
            data._audit_duplicates(_groups(["a b c d e f g h"], ["a b c d e f g h i"]))

    def test_containment_rejected_even_when_jaccard_is_low(self):
        with self.assertRaisesRegex(ValueError, "containment"):
            data._audit_duplicates(_groups(["a b c d e f g h i j k l m n o p"], ["a b c d e f"]))

    def test_below_threshold_audit_records_integer_counts(self):
        audit = data._audit_duplicates(_groups(["a b c d e f g h i"], ["a b c d e f g x y"]))
        self.assertTrue(audit["passed"])
        self.assertEqual(audit["maximum_jaccard"]["shared"], 3)
        self.assertEqual(audit["maximum_jaccard"]["denominator"], 7)
        self.assertEqual(audit["maximum_containment"]["denominator"], 5)


class FrontierAndAuditTests(_SyntheticFixture):
    def test_test_is_exact_next_rank_block_and_preserves_original_split(self):
        result = self.prepare()
        ranked = sorted(self.source["TEST"], key=lambda row: (row["body_sha256"], row["id"]))
        excluded = len(data.C359_EXCLUDED_TEST_SOURCE_IDS)
        chosen = result["documents"]["TEST"]
        self.assertEqual([r["source_id"] for r in chosen], [r["id"] for r in ranked[excluded:excluded + 2]])
        self.assertTrue(all(row["source_split"] == "TEST" and row["id"].startswith("C360/TEST/") for row in chosen))
        self.assertTrue(set(row["source_id"] for row in chosen).isdisjoint(data.C359_EXCLUDED_TEST_SOURCE_IDS))

    def test_manifest_contains_full_source_and_complete_test_frontier(self):
        manifest = self.prepare()["manifest"]
        for split in data.SOURCE_SPLITS:
            rows = manifest["source_documents"][split]
            self.assertEqual(len(rows), len(self.source[split]))
            self.assertEqual([row["id"] for row in rows], [row["id"] for row in self.source[split]])
        frontier = manifest["holdout_frontier"]
        self.assertEqual(set(frontier["source_test_ranked_ids"]), {row["id"] for row in self.source["TEST"]})
        self.assertEqual(frontier["observed_parent_test_source_ids"], list(data.C359_EXCLUDED_TEST_SOURCE_IDS))
        self.assertEqual(frontier["selected_test_rank_stop"] - frontier["selected_test_rank_start"], len(self.expected["documents"]["TEST"]))

    def test_changed_exclusion_order_or_identity_rejected(self):
        changed = (tuple(reversed(data.C359_EXCLUDED_TEST_SOURCE_IDS)), ("WT2R1/TEST/9999",), ())
        for excluded in changed:
            with self.subTest(excluded=excluded), patch.object(data, "C359_EXCLUDED_TEST_SOURCE_IDS", excluded):
                with self.assertRaises(ValueError):
                    data._build_bundle(self.archive_raw)

    def test_insufficient_unobserved_frontier_fails_without_reusing_old_test(self):
        selection = copy.deepcopy(data.SELECTION)
        selection["TEST"]["count"] = len(self.source["TEST"])
        with patch.object(data, "SELECTION", selection), self.assertRaisesRegex(ValueError, "frontier"):
            data._build_bundle(self.archive_raw)

    def test_full_body_hash_then_source_id_controls_selection(self):
        source = copy.deepcopy(self.source)
        for row in source["TRAIN"]:
            row["body_sha256"] = "0" * 64
        source["TRAIN"].reverse()
        documents, _ = data._select_documents(source)
        self.assertEqual([row["source_id"] for row in documents["TRAIN"]],
                         sorted(row["id"] for row in source["TRAIN"])[:data.SELECTION["TRAIN"]["count"]])

    def test_probe_is_short_prefix_of_first_selected_train_sources(self):
        bundle = self.prepare()
        train, probe = bundle["documents"]["TRAIN"], bundle["documents"]["TRAIN_PROBE"]
        for parent, diagnostic in zip(train, probe):
            self.assertEqual(parent["source_id"], diagnostic["source_id"])
            self.assertNotEqual(parent["id"], diagnostic["id"])
            self.assertEqual(diagnostic["text"], data._utf8_prefix(parent["text"].encode(), diagnostic["prefix_limit"]))
        self.assertEqual(set(data.evaluation_windows(bundle)), set(data.EVALUATION_SPLITS))
        self.assertEqual(data.training_windows(bundle), data.make_windows(train))

    def test_manifest_stores_title_hashes_but_no_title_or_body(self):
        manifest = self.prepare()["manifest"]
        for split, originals in self.source.items():
            for original, recorded in zip(originals, manifest["source_documents"][split], strict=True):
                self.assertNotIn("title", recorded)
                self.assertNotIn("text", recorded)
                self.assertEqual(recorded["title_sha256"], data._sha(original["title"].encode()))

    def test_unselected_source_duplicate_is_still_rejected(self):
        source = copy.deepcopy(self.source)
        selected = {row["source_id"] for row in self.expected["documents"]["TEST"]}
        tail = next(row for row in source["TEST"] if row["id"] not in selected)
        tail["text"] = source["TRAIN"][0]["text"]
        with patch.object(data, "_load_source", return_value=source), self.assertRaisesRegex(ValueError, "exact"):
            data._build_bundle(self.archive_raw)

    def test_unselected_cross_split_title_duplicate_is_still_rejected(self):
        source = copy.deepcopy(self.source)
        source["TEST"][-1]["title"] = source["TRAIN"][0]["title"]
        with patch.object(data, "_load_source", return_value=source), self.assertRaisesRegex(ValueError, "title duplicate"):
            data._build_bundle(self.archive_raw)

    def test_selected_prefix_audit_runs_after_full_source_audit(self):
        real_audit = data._audit_duplicates
        audited = []
        def observe(groups):
            audited.append(groups)
            return real_audit(groups)
        with patch.object(data, "_audit_duplicates", side_effect=observe):
            bundle = data._build_bundle(self.archive_raw)
        self.assertEqual(len(audited), 2)
        self.assertEqual(sum(len(rows) for rows in audited[0].values()), sum(len(rows) for rows in self.source.values()))
        self.assertEqual(audited[1], bundle["documents"])

    def test_window_counts_and_hashes_are_derived_from_actual_rows(self):
        bundle = self.prepare()
        for split, documents in bundle["documents"].items():
            rows = data.make_windows(documents)
            observed = bundle["manifest"]["selected"][split]
            self.assertEqual(observed["window_count"], len(rows))
            self.assertEqual(observed["target_count"], sum(len(doc["text"].encode()) + 1 for doc in documents))
            self.assertEqual(observed["window_sha256"], data._sha(data.canonical_bytes(rows)))


class SyntheticCacheTests(_SyntheticFixture):
    def test_public_prepare_and_rebuild_preserve_exact_three_file_contract(self):
        self.assertEqual(self.prepare(), self.expected)
        self.assertEqual(data.load_prepared(self.destination), self.expected)
        self.assertEqual(set(p.name for p in self.destination.iterdir()), {"archive.zip", "documents.json", "manifest.json"})

    def test_existing_cache_never_downloads_or_rewrites(self):
        self.prepare()
        before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.destination.iterdir()}
        with patch.object(data, "_download_archive", side_effect=AssertionError("network forbidden")):
            self.assertEqual(data.prepare_data(self.destination), self.expected)
        self.assertEqual(before, {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.destination.iterdir()})

    def test_sibling_c359_archive_is_validated_reused_and_preserved(self):
        parent = self.folder / "c359-wikitext-byte-v1"
        parent.mkdir()
        (parent / "archive.zip").write_bytes(self.archive_raw)
        (parent / "retain.txt").write_bytes(b"parent cache untouched")
        before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in parent.iterdir()}
        with patch.object(data, "_download_archive", side_effect=AssertionError("network forbidden")):
            self.assertEqual(data.prepare_data(self.destination, allow_download=False), self.expected)
        self.assertEqual(before, {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in parent.iterdir()})

    def test_bad_sibling_archive_fails_without_download_or_parent_mutation(self):
        parent = self.folder / "c359-wikitext-byte-v1"
        parent.mkdir()
        archive = parent / "archive.zip"
        archive.write_bytes(b"bad archive")
        with patch.object(data, "_download_archive", side_effect=AssertionError("network forbidden")):
            with self.assertRaises(ValueError):
                data.prepare_data(self.destination)
        self.assertEqual(archive.read_bytes(), b"bad archive")
        self.assertFalse(self.destination.exists())

    def test_partial_parent_cache_cannot_trigger_fallback_download(self):
        parent = self.folder / "c359-wikitext-byte-v1"
        parent.mkdir()
        with patch.object(data, "_download_archive", side_effect=AssertionError("network forbidden")):
            with self.assertRaises(ValueError):
                data.prepare_data(self.destination)
        self.assertTrue(parent.is_dir())
        self.assertFalse(self.destination.exists())

    def test_partial_destination_is_preserved_and_rejected(self):
        self.destination.mkdir()
        partial = self.destination / "archive.zip"
        partial.write_bytes(b"incomplete")
        with patch.object(data, "_download_archive", side_effect=AssertionError("network forbidden")):
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                data.prepare_data(self.destination)
        self.assertEqual(partial.read_bytes(), b"incomplete")

    def test_each_tampered_cache_file_fails_even_without_reconstruction(self):
        self.prepare()
        for name in ("archive.zip", "documents.json", "manifest.json"):
            path = self.destination / name
            original = path.read_bytes()
            changed = bytes([original[0] ^ 1]) + original[1:]
            path.write_bytes(changed)
            with self.subTest(name=name), self.assertRaises(ValueError):
                data.load_prepared(self.destination, verify=False)
            self.assertEqual(path.read_bytes(), changed)
            path.write_bytes(original)

    def test_extra_file_is_not_ignored_or_removed(self):
        self.prepare()
        extra = self.destination / "unexpected.txt"
        extra.write_text("retain")
        with self.assertRaises(ValueError):
            data.prepare_data(self.destination)
        self.assertEqual(extra.read_text(), "retain")

    def test_symlink_cache_or_member_is_rejected(self):
        self.prepare()
        # Exercise both guards without requiring Windows symlink privileges.
        real_is_symlink = Path.is_symlink
        for forbidden in (self.destination, self.destination / "archive.zip"):
            with self.subTest(forbidden=forbidden.name), patch.object(
                    Path, "is_symlink", autospec=True,
                    side_effect=lambda path: path == forbidden or real_is_symlink(path)):
                with self.assertRaises(ValueError):
                    data.load_prepared(self.destination, verify=False)

    def test_bad_explicit_archive_is_rejected_even_with_valid_destination(self):
        self.prepare()
        self.archive.write_bytes(b"bad")
        with self.assertRaises(ValueError):
            data.prepare_data(self.destination, self.archive)
        self.assertEqual(data.load_prepared(self.destination), self.expected)

    def test_no_download_rejects_missing_source_and_wrong_boolean_types(self):
        with self.assertRaisesRegex(ValueError, "download disabled"):
            data.prepare_data(self.destination, allow_download=False)
        with self.assertRaises(ValueError):
            data.prepare_data(self.destination, allow_download=1)
        self.prepare()
        with self.assertRaises(ValueError):
            data.load_prepared(self.destination, verify=1)

    def test_failed_staging_is_retained_and_never_published(self):
        real_write = data._write_new
        calls = []
        def fail_second(path, raw):
            calls.append(path)
            if len(calls) == 2:
                raise OSError("synthetic write failure")
            real_write(path, raw)
        with patch.object(data, "_write_new", side_effect=fail_second), self.assertRaises(OSError):
            self.prepare()
        self.assertFalse(self.destination.exists())
        self.assertEqual(len(calls), 2)
        self.assertTrue(calls[0].is_file())

    def test_frozen_mismatch_stops_before_cache_publication(self):
        with patch.object(data, "EXPECTED_MANIFEST_SHA256", "0" * 64), self.assertRaisesRegex(ValueError, "frozen"):
            self.prepare()
        self.assertFalse(self.destination.exists())

    def test_returned_manifest_does_not_alias_local_or_accepted_constants(self):
        parent_sources = copy.deepcopy(data.c359.SOURCE_MEMBERS)
        bundle = self.prepare()
        bundle["manifest"]["source_archive"]["members"]["TRAIN"]["bytes"] = -1
        bundle["manifest"]["processing"]["selection"]["TRAIN"]["count"] = -1
        bundle["manifest"]["holdout_frontier"]["observed_parent_test_source_ids"].clear()
        self.assertGreater(data.SOURCE_MEMBERS["TRAIN"]["bytes"], 0)
        self.assertEqual(data.SELECTION["TRAIN"]["count"], 3)
        self.assertTrue(data.C359_EXCLUDED_TEST_SOURCE_IDS)
        self.assertEqual(data.c359.SOURCE_MEMBERS, parent_sources)

    def test_unregistered_zip_member_is_rejected_before_parsing(self):
        raw = _zip({**self.member_bytes, "unexpected.txt": b"extra"})
        with patch.object(data, "ARCHIVE_BYTES", len(raw)), patch.object(data, "ARCHIVE_SHA256", data._sha(raw)):
            with self.assertRaisesRegex(ValueError, "ZIP member"):
                data._build_bundle(raw)

    def test_reconstruction_detects_changed_frontier_even_with_valid_cached_hashes(self):
        self.prepare()
        with patch.object(data, "C359_EXCLUDED_TEST_SOURCE_IDS", ("WT2R1/TEST/9999",)):
            self.assertEqual(data.load_prepared(self.destination, verify=False), self.expected)
            with self.assertRaisesRegex(ValueError, "frontier"):
                data.load_prepared(self.destination, verify=True)


class TransportAndDependencyTests(unittest.TestCase):
    def test_json_rejects_noncanonical_duplicate_and_nonfinite_objects(self):
        for raw in (b'{"a":1,"a":2}\n', b'{"a":NaN}\n', b'{ "a": 1 }\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                data._json_from_bytes(raw)

    def test_redirect_allowlist_requires_https_and_rejects_credentials(self):
        handler = data._BoundedRedirects()
        request = urllib.request.Request(data.ARCHIVE_URL)
        for url in ("http://huggingface.co/file", "https://example.com/file", "https://user:password@huggingface.co/file"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                handler.redirect_request(request, None, 302, "redirect", {}, url)

    def test_download_validates_actual_size_and_hash_without_retry(self):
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
                opener.return_value.open.assert_called_once()

    def test_download_success_uses_fixed_url_bounded_timeout_and_identity_encoding(self):
        class Response(io.BytesIO):
            status = 200
            headers = {"Content-Length": "17"}
        raw = b"synthetic archive"
        with patch.object(data, "ARCHIVE_BYTES", len(raw)), patch.object(data, "ARCHIVE_SHA256", data._sha(raw)), \
             patch("urllib.request.build_opener") as opener:
            opener.return_value.open.return_value = Response(raw)
            self.assertEqual(data._download_archive(), raw)
            args, kwargs = opener.return_value.open.call_args
            self.assertEqual(args[0].full_url, data.ARCHIVE_URL)
            self.assertEqual(args[0].get_header("Accept-encoding"), "identity")
            self.assertEqual(kwargs, {"timeout": 30})

    def test_repository_helper_dependency_is_explicit_and_immutable(self):
        self.assertEqual(data.DIRECT_DEPENDENCY_PATHS,
                         ("fold_lm/v05_benchmarks/c359_wikitext_data.py",))
        self.assertIs(data._parse_documents, data.c359._parse_documents)
        self.assertIs(data._audit_duplicates, data.c359._audit_duplicates)
        self.assertIsNot(data.SOURCE_MEMBERS, data.c359.SOURCE_MEMBERS)
        for split in data.SOURCE_SPLITS:
            self.assertIsNot(data.SOURCE_MEMBERS[split], data.c359.SOURCE_MEMBERS[split])


if __name__ == "__main__":
    unittest.main()
