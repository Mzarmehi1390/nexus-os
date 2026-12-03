import ast
import unittest
from pathlib import Path


class TestSuiteIntegrityTests(unittest.TestCase):
    def test_test_methods_are_unique_within_each_test_class(self):
        duplicates = []
        for path in sorted(Path(__file__).parent.glob("test_*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if not isinstance(node, ast.ClassDef):
                    continue
                names = [
                    member.name
                    for member in node.body
                    if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and member.name.startswith("test_")
                ]
                repeated = sorted({name for name in names if names.count(name) > 1})
                duplicates.extend(
                    f"{path.name}:{node.name}.{name}" for name in repeated
                )
        self.assertEqual(duplicates, [], "Duplicate unittest methods shadow earlier tests")


if __name__ == "__main__":
    unittest.main()