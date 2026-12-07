import os
from openai import OpenAI
c = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"])
for m in ["gemini-flash-latest", "gemini-2.5-flash", "gemini-3.5-flash", "gemini-3.8-flash", "gemini-3-flash-preview"]:
    try:
        r = c.chat.completions.create(model=m, messages=[{"role": "user", "content": "Say hi"}], max_tokens=200)
        print("OK  ", m, "->", (r.choices[0].message.content or "").strip()[:40])
    except Exception as e:
        print("FAIL", m, "->", str(e)[:120])