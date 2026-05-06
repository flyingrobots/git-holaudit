import unittest

from holaudit.model import FindingStatus, LineWitness, classify, line_hash, parse_trailers


class ModelTests(unittest.TestCase):
    def test_normalized_line_hash_collapses_spacing(self) -> None:
        self.assertEqual(line_hash("if  user.is_admin() {"), line_hash(" if user.is_admin() { "))

    def test_parse_trailers_normalizes_keys(self) -> None:
        trailers = parse_trailers(
            "subject\n\n"
            "Reviewed-By: Bob\n"
            "HolAudit-Declared-Loss: signature\n"
        )
        self.assertEqual(trailers["reviewed-by"], ["Bob"])
        self.assertEqual(trailers["holaudit-declared-loss"], ["signature"])

    def test_classifies_undeclared_support_loss(self) -> None:
        old = LineWitness(
            ref="main",
            file_path="src/auth.py",
            line_number=10,
            text="allow_admin(user)",
            origin_commit="a" * 40,
            author="Alice",
            signed=True,
            trailers={"reviewed-by": ["Bob"]},
        )
        new = LineWitness(
            ref="feature",
            file_path="src/auth.py",
            line_number=10,
            text="allow_admin(user)",
            origin_commit="b" * 40,
            author="Maintainer",
            signed=False,
            trailers={},
        )
        finding = classify(old, new)
        self.assertEqual(finding.status, FindingStatus.POSSIBLE_LAUNDERING)
        self.assertEqual(finding.defect.labels(), ["origin", "author", "signature", "review"])

    def test_classifies_declared_redaction(self) -> None:
        old = LineWitness(
            ref="main",
            file_path="src/auth.py",
            line_number=10,
            text="allow_admin(user)",
            origin_commit="a" * 40,
            signed=True,
        )
        new = LineWitness(
            ref="feature",
            file_path="src/auth.py",
            line_number=10,
            text="allow_admin(user)",
            origin_commit="b" * 40,
            signed=False,
            trailers={"holaudit-declared-loss": ["signature"]},
        )
        self.assertEqual(classify(old, new).status, FindingStatus.DECLARED_REDACTION)


if __name__ == "__main__":
    unittest.main()
