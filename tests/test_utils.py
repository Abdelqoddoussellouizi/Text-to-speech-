import tempfile
import unittest
from pathlib import Path

from app.utils import estimate_reading_time, load_text_from_file


class UtilsTests(unittest.TestCase):
    def test_estimate_reading_time(self) -> None:
        text = "word " * 300
        minutes = estimate_reading_time(text)
        self.assertEqual(minutes, 2)

    def test_load_text_from_file(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as handle:
            handle.write("hello world\nfrom a test file")
            temp_path = Path(handle.name)

        try:
            loaded = load_text_from_file(temp_path)
            self.assertIn("hello world", loaded)
        finally:
            temp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
