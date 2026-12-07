import asyncio
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import illustrate


class CommonsIllustrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.cache_patch = patch.object(illustrate, "COMMONS_CACHE", Path(self.temp.name))
        self.cache_patch.start()
        self.images = Path(self.temp.name) / "images"
        self.images.mkdir()
        self.images_patch = patch.object(illustrate, "COMMONS_IMAGES", self.images)
        self.images_patch.start()

    def tearDown(self):
        self.cache_patch.stop()
        self.images_patch.stop()
        self.temp.cleanup()

    def response(self, license_name):
        return {
            "query": {
                "pages": {
                    "1": {
                        "index": 1,
                        "title": "File:Historical community.jpg",
                        "imageinfo": [{
                            "mime": "image/jpeg",
                            "thumburl": "https://upload.wikimedia.org/wikipedia/commons/example.jpg",
                            "descriptionurl": "https://commons.wikimedia.org/wiki/File:Historical_community.jpg",
                            "extmetadata": {
                                "LicenseShortName": {"value": license_name},
                                "LicenseUrl": {"value": "https://creativecommons.org/publicdomain/zero/1.0/"},
                                "Artist": {"value": "<b>Archive Photographer</b>"},
                                "ImageDescription": {"value": "A historical community gathering"},
                            },
                        }],
                    }
                }
            }
        }

    def test_selects_openly_licensed_image_with_attribution(self):
        response = Mock()
        response.json.return_value = self.response("Public domain")
        response.raise_for_status.return_value = None

        with patch.object(illustrate.requests, "get", return_value=response) as get:
            image = illustrate.find_commons_image("European Jewish ancestry history")

        self.assertEqual(image[0]["kind"], "commons")
        self.assertEqual(image[0]["artist"], "Archive Photographer")
        self.assertEqual(image[0]["license"], "Public domain")
        self.assertTrue(any(
            "Jewish people reading Hebrew religious work" in call.kwargs["params"]["gsrsearch"]
            for call in get.call_args_list
        ))

    def test_rejects_non_open_license(self):
        response = Mock()
        response.json.return_value = self.response("All rights reserved")
        response.raise_for_status.return_value = None

        with patch.object(illustrate.requests, "get", return_value=response):
            image = illustrate.find_commons_image("European Jewish ancestry history")

        self.assertIsNone(image)

    def test_uses_cached_commons_metadata(self):
        cached = {
            "kind": "commons",
            "url": "https://upload.wikimedia.org/wikipedia/commons/example.jpg",
            "source_url": "https://commons.wikimedia.org/wiki/File:Example.jpg",
            "license": "Public domain",
            "artist": "Archive",
        }
        cache_key = hashlib.sha256(b"v3:jewish-history").hexdigest()[:24]
        (Path(self.temp.name) / f"{cache_key}.json").write_text(json.dumps([cached]))

        with patch.object(illustrate.requests, "get") as get:
            image = illustrate.find_commons_image("European Jewish ancestry history")

        get.assert_not_called()
        self.assertEqual(image, [cached])

    def test_falls_back_to_broader_search_when_first_query_has_no_results(self):
        empty = Mock()
        empty.json.return_value = {"query": {"pages": {}}}
        empty.raise_for_status.return_value = None
        found = Mock()
        found.json.return_value = self.response("Public domain")
        found.raise_for_status.return_value = None

        with patch.object(illustrate.requests, "get", side_effect=[empty, found, found]) as get:
            images = illustrate.find_commons_image("European Jewish ancestry history")

        self.assertTrue(images)
        self.assertEqual(get.call_args_list[0].kwargs["params"]["gsrsearch"], "Jewish people reading Hebrew religious work Pinsk")
        self.assertEqual(get.call_args_list[1].kwargs["params"]["gsrsearch"], "Jewish history people historical photograph")

    def test_add_art_assigns_distinct_images_to_all_eligible_slides(self):
        candidates = [
            {"kind": "commons", "url": f"https://upload.wikimedia.org/image-{index}.jpg"}
            for index in range(3)
        ]
        chapters = [{"title": "The Evidence", "segments": [
            {"headline": f"Claim {index}", "narration": f"The same relevant topic {index}.", "kind": "claim"}
            for index in range(3)
        ]}]

        with patch.object(illustrate, "find_commons_image", return_value=candidates), patch.object(
            illustrate, "cache_commons_image", side_effect=lambda image: image
        ):
            asyncio.run(illustrate.add_art(chapters))

        assigned = [segment.get("art", {}).get("url") for segment in chapters[0]["segments"]]
        self.assertEqual(len(set(assigned)), 3)
        self.assertEqual(len(assigned), 3)

    def test_commons_image_is_cached_locally_for_backend_serving(self):
        art = {
            "kind": "commons",
            "url": "https://upload.wikimedia.org/wikipedia/commons/example.jpg",
            "artist": "Archive",
            "license": "Public domain",
            "source_url": "https://commons.wikimedia.org/wiki/File:Example.jpg",
        }
        response = Mock()
        response.headers = {"content-type": "image/jpeg"}
        response.iter_content.return_value = [b"\xff\xd8\xffimage-data"]
        response.raise_for_status.return_value = None

        with patch.object(illustrate.requests, "get", return_value=response):
            cached = illustrate.cache_commons_image(art)

        self.assertTrue((self.images / cached["file"]).exists())
        self.assertNotIn("url", cached)
        self.assertEqual(cached["license"], "Public domain")


if __name__ == "__main__":
    unittest.main()