import json
import unittest
from pathlib import Path


class ReleaseTest(unittest.TestCase):
    def test_first_track(self):
        tracks = json.loads(Path("playlist.json").read_text(encoding="utf-8"))
        self.assertEqual(tracks[0], {"id": "01", "title": "Jetty, East", "seconds": 65})


if __name__ == "__main__":
    unittest.main()
