import asyncio
import unittest

from app import JOBS, run


class AppErrorHandlingTests(unittest.TestCase):
    def test_run_sets_structured_error_for_rate_limit(self):
        job = "rate-limit-test"
        JOBS.pop(job, None)

        async def boom():
            raise RuntimeError("Quota exceeded. Please wait a few minutes or switch model.")

        asyncio.run(run(job, boom()))

        self.assertEqual(JOBS[job]["status"], "error")
        self.assertIn("quota", JOBS[job]["error"].lower())
        self.assertTrue(JOBS[job]["retryable"])
        self.assertEqual(JOBS[job]["error_type"], "RuntimeError")

    def test_run_sets_structured_error_for_timeout(self):
        job = "timeout-test"
        JOBS.pop(job, None)

        async def slow():
            await asyncio.sleep(1)
            return "done"

        async def invoke():
            await run(job, asyncio.wait_for(slow(), timeout=0.01))

        asyncio.run(invoke())

        self.assertEqual(JOBS[job]["status"], "error")
        self.assertEqual(JOBS[job]["error_type"], "TimeoutError")
        self.assertTrue(JOBS[job]["retryable"])


if __name__ == "__main__":
    unittest.main()
