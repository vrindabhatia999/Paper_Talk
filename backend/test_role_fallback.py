import unittest

import roles


class RoleFallbackTests(unittest.TestCase):
    def test_tag_roles_falls_back_when_classifier_crashes(self):
        class BrokenClassifier:
            def __call__(self, sents):
                raise RuntimeError("The size of tensor a (573) must match the size of tensor b (512) at non-singleton dimension 1")

        original = roles._clf
        roles._clf = BrokenClassifier()
        try:
            payload = {
                "paras": [
                    {"id": "p1", "kind": "text", "text": "We propose a new model. The problem remains open and limited by prior work."},
                ]
            }
            out = roles.tag_roles(payload)
            self.assertIn("contribution", out["paras"][0]["roles"])
            self.assertIn("problem", out["paras"][0]["roles"])
        finally:
            roles._clf = original


if __name__ == "__main__":
    unittest.main()
