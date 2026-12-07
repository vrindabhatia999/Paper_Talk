"""Times one Gemini call with and without reduced thinking. Run: python test_llm.py"""
import os, time
from openai import OpenAI
c = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"], timeout=180, max_retries=0)
for effort in (None, "low"):
    kw = {"reasoning_effort": effort} if effort else {}
    t = time.time()
    try:
        r = c.chat.completions.create(model=os.environ["LLM_MODEL"], max_tokens=2000, **kw,
            messages=[{"role": "user", "content": "Write a 150-word explanation of attention in transformers."}])
        ch = r.choices[0]
        print(effort, "OK", round(time.time() - t, 1), "s | finish:", ch.finish_reason, "|", len(ch.message.content or ""), "chars")
    except Exception as e:
        print(effort, "FAIL", round(time.time() - t, 1), "s |", type(e).__name__, str(e)[:200])