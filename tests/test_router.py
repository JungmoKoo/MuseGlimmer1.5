"""Routing rules, without starting any engine.  Run: python3 -m unittest discover tests"""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server"))
import router  # noqa: E402


class Routing(unittest.TestCase):
    def target(self, loaded, image, long, fallback=False):
        pool = router.Pool(180)
        pool.kind = loaded
        pool.fallback_until = time.time() + 60 if fallback else 0
        return pool._target(image, long)

    def test_text(self):
        self.assertEqual(self.target("text", False, False), "text")
        self.assertEqual(self.target("image", False, False), "image")  # answered there without a switch
        self.assertEqual(self.target("image", False, True), "text")  # long text never beside drafter + vision
        self.assertEqual(self.target("image_long", False, False), "text")

    def test_images(self):
        self.assertEqual(self.target("text", True, False), "image")
        self.assertEqual(self.target("image", True, True), "image_long")
        self.assertEqual(self.target("image_long", True, False), "image")

    def test_fallback_when_splash_did_not_fit(self):
        self.assertEqual(self.target("image", False, False, True), "image")
        self.assertEqual(self.target("image", False, True, True), "image_long")
        self.assertEqual(self.target("image_long", False, False, True), "image_long")

    def test_awake_only_around_requests(self):
        pool = router.Pool(180)
        pool._keep_awake()
        self.assertIsNone(pool.awake)
        pool.active = 1
        pool._keep_awake()
        proc = pool.awake
        self.assertIsNone(proc.poll())
        pool.active, pool.last_request = 0, time.time()
        pool._keep_awake()
        self.assertIs(pool.awake, proc)
        pool.last_request -= router.AWAKE_S + 1
        pool._keep_awake()
        self.assertIsNone(pool.awake)
        self.assertIsNotNone(proc.poll())

    def test_request_inspection(self):
        image = {"messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:x"}}]}]}
        self.assertTrue(router.has_image(image))
        self.assertFalse(router.has_image({"messages": [{"role": "user", "content": "image_url"}]}))
        self.assertLess(router.estimate_tokens(image), router.LONG)
        self.assertGreater(router.estimate_tokens({"content": "x" * 100000}), router.LONG)

    def test_doubled_tool_names(self):
        fix = lambda b: router.DOUBLED.sub(rb'\1\2"', b)  # noqa: E731
        self.assertEqual(fix(b'{"name":"read.read"}'), b'{"name":"read"}')
        self.assertEqual(fix(b'{"name":"a.b"}'), b'{"name":"a.b"}')


if __name__ == "__main__":
    unittest.main()
