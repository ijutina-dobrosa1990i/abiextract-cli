"""Tests for ABI parsing, keccak hashing and the CLI."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from abiextract.abi import AbiError, canonical_type, extract, load_abi
from abiextract.cli import main
from abiextract.keccak import keccak256

SAMPLE = [
    {
        "type": "function",
        "name": "transfer",
        "inputs": [{"type": "address"}, {"type": "uint256"}],
        "outputs": [{"type": "bool"}],
    },
    {"type": "function", "name": "balanceOf", "inputs": [{"type": "address"}], "outputs": []},
    {
        "type": "event",
        "name": "Transfer",
        "inputs": [
            {"type": "address", "indexed": True},
            {"type": "address", "indexed": True},
            {"type": "uint256", "indexed": False},
        ],
    },
    {"type": "error", "name": "Nope", "inputs": []},
]


class TempAbiMixin(unittest.TestCase):
    def write_abi(self, payload: object) -> str:
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        with handle:
            json.dump(payload, handle)
        self.addCleanup(Path(handle.name).unlink)
        return handle.name


class KeccakTest(unittest.TestCase):
    def test_empty_vector(self):
        expected = "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
        self.assertEqual(keccak256(b"").hex(), expected)

    def test_transfer_selector_prefix(self):
        self.assertEqual(keccak256(b"transfer(address,uint256)").hex()[:8], "a9059cbb")


class SignatureTest(unittest.TestCase):
    def test_nested_tuple_array(self):
        param = {"type": "tuple[]", "components": [{"type": "uint256"}, {"type": "address"}]}
        self.assertEqual(canonical_type(param), "(uint256,address)[]")

    def test_missing_type_raises(self):
        with self.assertRaises(AbiError):
            canonical_type({})


class ExtractTest(TempAbiMixin):
    def test_filters_errors_and_keeps_order(self):
        rows = extract(SAMPLE)
        self.assertEqual([row["name"] for row in rows], ["transfer", "balanceOf", "Transfer"])
        self.assertEqual(rows[0]["selector"], "0xa9059cbb")

    def test_event_topic_is_full_width(self):
        rows = extract(SAMPLE, kinds=("event",))
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(rows[0]["topic"]), 66)

    def test_duplicate_signatures_collapse(self):
        rows = extract(SAMPLE + [SAMPLE[1]])
        self.assertEqual([row["name"] for row in rows].count("balanceOf"), 1)

    def test_loads_artifact_wrapper(self):
        path = self.write_abi({"abi": SAMPLE, "bytecode": "0x"})
        self.assertEqual(len(load_abi(path)), 4)


class CliTest(TempAbiMixin):
    def test_selectors_only(self):
        path = self.write_abi(SAMPLE)
        out = io.StringIO()
        with redirect_stdout(out):
            code = main([path, "--selectors"])
        self.assertEqual(code, 0)
        self.assertIn("0xa9059cbb  transfer(address,uint256)", out.getvalue())

    def test_json_output_is_parseable(self):
        path = self.write_abi(SAMPLE)
        out = io.StringIO()
        with redirect_stdout(out):
            main([path, "--events", "--json"])
        self.assertEqual(json.loads(out.getvalue())[0]["name"], "Transfer")

    def test_missing_file_exits_one(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = main(["does-not-exist.json"])
        self.assertEqual(code, 1)
        self.assertIn("cannot read", err.getvalue())


if __name__ == "__main__":
    unittest.main()
