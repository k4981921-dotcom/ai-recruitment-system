import requests
import json
import re

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "phi3"

def analyze_candidate(job, resume_text, score):
    job_short = job[:800]
    resume_short = resume_text[:800]
    prompt = f"""You are an HR recruiter. Return ONLY a JSON object, no explanation, no markdown.

Job: {job_short}
Resume: {resume_short}
Score: {score}/100

Return ONLY:
{{"recommendation":"Hire or Consider or Reject","reason":"one sentence","strengths":["s1","s2","s3"],"weaknesses":["w1","w2"]}}"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "num_predict": 300,
                    "temperature": 0.1,
                    "top_p": 0.9,
                }
            },
            timeout=180
        )
        raw = response.json()["response"]
    except requests.exceptions.Timeout:
        return _fallback("Request timed out")
    except Exception as e:
        return _fallback(str(e))

    try:
        return json.loads(raw)
    except:
        pass
    try:
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if match:
            return json.loads(match.group())
    except:
        pass
    return _fallback(raw[:200])

def _fallback(reason: str) -> dict:
    return {
        "recommendation": "Consider",
        "reason": reason,
        "strengths": ["See raw output"],
        "weaknesses": ["LLM returned unstructured response"]
    }

def stream_chat_response(prompt: str):
    """Stream tokens from Ollama for real-time chat."""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "num_predict": -1,
                    "temperature": 0.2,
                    "top_p": 0.9,
                }
            },
            stream=True,
            timeout=300
        )
        for line in response.iter_lines():
            if line:
                try:
                    chunk = json.loads(line.decode("utf-8"))
                    token = chunk.get("response", "")
                    if token:
                        yield token
                    if chunk.get("done", False):
                        break
                except json.JSONDecodeError:
                    continue
    except Exception as e:
        yield f"\n[Error: {e}]"
