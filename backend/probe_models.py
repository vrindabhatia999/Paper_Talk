"""Finds which Gemini models still answer on your key, and prints the raw error when one refuses.
Run (venv active, LLM_API_KEY and LLM_BASE_URL set):  python probe_models.py"""
import os, time
from openai import OpenAI, APIStatusError
c = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"], timeout=60, max_retries=0)
for m in ["gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-flash-latest", "gemini-3.5-flash"]:
    t = time.time()
    try:
        r = c.chat.completions.create(model=m, max_tokens=300, reasoning_effort="low",
                                      messages=[{"role": "user", "content": "Say hi in five words."}])
        print("OK  ", m, f"{time.time() - t:.1f}s", "|", (r.choices[0].message.content or "").strip()[:40])
    except APIStatusError as e:
        print("FAIL", m, e.status_code, "|", (e.response.text or str(e)).replace("\n", " ")[:260])
    except Exception as e:
        print("FAIL", m, type(e).__name__, str(e)[:200])
    time.sleep(8)