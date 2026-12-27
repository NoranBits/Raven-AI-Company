"""Versioned, source-bound selection of the supported C++ semantic subsets."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest

from raven_knowledge.adapters import load_tree_sitter
from raven_knowledge.cpp_semantics import (SEMANTIC_DISPATCH_VERSION, export_cpp_semantics,
                                           export_cpp_semantics_dispatch)
from raven_knowledge.semantic_ir import verify_semantic_ir


ATLAS = load_tree_sitter()
if ATLAS is None:
    raise RuntimeError("The pinned Pseudo Atlas C++ parser is required")
CPP_CONVERT, _ = ATLAS


def parsed(source: bytes, path: str = "src/fixture.cpp"):
    return CPP_CONVERT(source.decode("utf-8"), path, "dispatch-test", "fixture-r1",
                       raw=source, language="cpp")


class CppSemanticDispatchTests(unittest.TestCase):
    def test_v1_legacy_stream_is_selected_without_packet_change(self):
        source = (b'#include <iostream>\nint main() { std::cout << "second" << " then first"; '
                  b"std::cout.put('\\n'); std::cout.flush(); return 0; }\n")
        record = parsed(source)
        legacy = export_cpp_semantics(record, source)
        selected = export_cpp_semantics_dispatch(record, source)
        self.assertEqual(selected["blind_input"], legacy["blind_input"])
        self.assertEqual(selected["source_evidence"]["semantic_dispatch_version"],
                         SEMANTIC_DISPATCH_VERSION)
        self.assertEqual(selected["source_evidence"]["semantic_selection"], "V1_LITERAL_STREAM")
        self.assertEqual(selected["source_evidence"]["semantic_schema_version"], 1)

    def test_v2_frozen_add_packet_is_byte_identical(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / ".raven/evidence/g4-i32-runtime-matrix/blind.cpp").read_bytes()
        frozen = (root / ".raven/evidence/g4-i32-add-blind/packet.json").read_bytes()
        selected = export_cpp_semantics_dispatch(parsed(source), source)
        packet_bytes = (json.dumps(selected["blind_input"], ensure_ascii=True, sort_keys=True,
                                   separators=(",", ":"))).encode("utf-8")
        self.assertEqual(selected["source_evidence"]["semantic_selection"], "V2_I32_ADD")
        self.assertEqual(packet_bytes, frozen)
        self.assertEqual(hashlib.sha256(packet_bytes).hexdigest(),
                         "6a71e5af19e7f8121814af6e59b946d78208f229bde42217ac4dac3a0a8f8144")

    def test_v3_binding_is_selected_and_verified(self):
        source = (b"#include <iostream>\n#include <cstdint>\n"
                  b"int main() { const std::int32_t meter = -23; std::cout << meter << std::endl; return 0; }\n")
        selected = export_cpp_semantics_dispatch(parsed(source), source)
        self.assertEqual(selected["source_evidence"]["semantic_selection"], "V3_SINGLE_BINDING")
        self.assertEqual(selected["source_evidence"]["semantic_schema_version"], 3)
        self.assertEqual(verify_semantic_ir(selected["blind_input"])["status"], "READY")

    def test_v2_overflow_is_located_and_binding_mismatch_never_promotes(self):
        source = (b"#include <iostream>\n#include <cstdint>\n"
                  b"int main() { std::cout << (static_cast<std::int32_t>(2147483647) + "
                  b"static_cast<std::int32_t>(1)) << std::endl; return 0; }\n")
        partial = export_cpp_semantics_dispatch(parsed(source), source)
        evidence = partial["source_evidence"]
        self.assertEqual(evidence["semantic_selection"], "V2_I32_ADD")
        self.assertEqual(partial["blind_input"]["status"], "PARTIAL")
        self.assertEqual(partial["blind_input"]["unknowns"][0]["reason"],
                         "INTEGER_ADD_RESULT_OVERFLOW")
        self.assertEqual(evidence["ruleset_version"], "cpp-cstdint-i32-add-v1")
        self.assertEqual(evidence["unsupported"]["source_location"]["status"], "VERIFIED")
        mismatch = export_cpp_semantics_dispatch(parsed(source), source.replace(b"2147483647", b"2147483646"))
        self.assertNotEqual(mismatch["blind_input"]["status"], "READY")
        self.assertEqual(mismatch["source_evidence"]["semantic_selection"], "SOURCE_BINDING_FAILED")

    def test_v2_rejects_non_scalar_or_qualified_cast_types_with_bound_location(self):
        for cast_type in ("std::int32_t*", "std::int32_t&", "const std::int32_t"):
            with self.subTest(cast_type=cast_type):
                source = ("#include <iostream>\n#include <cstdint>\n"
                          f"int main() {{ std::cout << (static_cast<{cast_type}>(1) + "
                          f"static_cast<{cast_type}>(2)) << std::endl; return 0; }}\n").encode()
                selected = export_cpp_semantics_dispatch(parsed(source), source)
                self.assertEqual(selected["source_evidence"]["semantic_selection"], "V2_I32_ADD")
                self.assertEqual(selected["blind_input"]["status"], "PARTIAL")
                self.assertEqual(selected["blind_input"]["unknowns"][0]["reason"],
                                 "INTEGER_ADD_OPERANDS_NOT_I32_LITERALS")
                self.assertEqual(selected["source_evidence"]["unsupported"]["source_location"]["status"],
                                 "VERIFIED")

    def test_unrelated_or_ambiguous_add_shapes_do_not_select_v2(self):
        unrelated = (b"#include <iostream>\n#include <cstdint>\n"
                     b"int main() { const std::int32_t value = 2 + 3; std::cout << value << std::endl; return 0; }\n")
        selected = export_cpp_semantics_dispatch(parsed(unrelated), unrelated)
        self.assertEqual(selected["source_evidence"]["semantic_selection"], "V3_SINGLE_BINDING")
        self.assertNotEqual(selected["blind_input"]["status"], "READY")

        adversarial = (b"#include <iostream>\n#include <cstdint>\n"
                       b'int main() { std::cout << (static_cast<std::int32_t>(2) + '
                       b'static_cast<std::int32_t>(3), std::cout << "extra", 0) << std::endl; return 0; }\n')
        rejected = export_cpp_semantics_dispatch(parsed(adversarial), adversarial)
        self.assertEqual(rejected["source_evidence"]["semantic_selection"], "V2_I32_ADD")
        self.assertEqual(rejected["blind_input"]["status"], "PARTIAL")
        self.assertEqual(rejected["source_evidence"]["unsupported"]["source_location"]["status"],
                         "VERIFIED")


if __name__ == "__main__":
    unittest.main()
