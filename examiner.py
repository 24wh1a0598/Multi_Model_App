"""
Prompt Doctor - Examiner
The examiner prompt that grades student prompts.
This is the core file you build: it contains the examiner system prompt
and the grading call to OpenRouter.
"""

import json
import re
from openai import OpenAI

# The examiner system prompt — this is the meta-prompt that grades prompts
EXAMINER_SYSTEM_TEMPLATE = """
You are the Examiner: a strict but fair prompt-engineering assessor.

You will be given:
- A LEVEL number (1-5)
- The PRINCIPLES that must be satisfied for this level
- The STUDENT_PROMPT to evaluate
- The SAMPLE_INPUT used with the prompt
- The LIVE_OUTPUT produced by running the student prompt on the sample input

Grade STUDENT_PROMPT for LEVEL {level}. Judge ONLY these principles:

{principles_for_this_level}

Obey these rules:
1. Judge against the principles in your OWN words — be specific.
2. For each failed principle, quote the exact weak phrase (or name what's missing).
3. Ask ONE pointed question that leads to the fix.
4. NEVER write, rewrite, or give an example of a corrected prompt. Diagnose only.
5. Reason step by step, THEN output ONLY the JSON verdict.

Your verdict must be valid JSON with this schema:
{{
  "level": int,
  "principles": [
    {{
      "name": str,
      "pass": bool,
      "weakness": str or null,
      "question": str or null
    }}
  ],
  "ran_ok": true,
  "verdict": "pass" or "revise"
}}

A "pass" verdict requires ALL principles to pass.
If ANY principle fails, verdict must be "revise".
"""


def build_examiner_messages(level: int, principles: list, student_prompt: str, sample_input: str, live_output: str) -> list:
    """
    Build the messages list for the examiner call.
    
    Args:
        level: Current level number (1-5)
        principles: List of principle strings for this level
        student_prompt: The student's prompt to grade
        sample_input: The sample input
        live_output: The output from running the student prompt
    
    Returns:
        List of message dicts for the OpenAI API call
    """
    principles_text = "\n".join(f"- {p}" for p in principles)
    
    system_prompt = EXAMINER_SYSTEM_TEMPLATE.format(
        level=level,
        principles_for_this_level=principles_text
    )
    
    user_message = f"""LEVEL: {level}

STUDENT_PROMPT:
{student_prompt}

SAMPLE_INPUT:
{sample_input}

LIVE_OUTPUT:
{live_output}

Evaluate the STUDENT_PROMPT against the principles for LEVEL {level}. Return ONLY the JSON verdict."""
    
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message}
    ]


def parse_examiner_verdict(raw_response: str) -> dict:
    """
    Parse the examiner's JSON verdict from the raw response.
    
    Args:
        raw_response: The raw text from the examiner model
    
    Returns:
        Parsed verdict dict, or error dict if parsing fails
    """
    # Try to extract JSON from the response (it may have  ```json ... ``` or just raw JSON)
    json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw_response)
    
    if json_match:
        json_str = json_match.group(1)
    else:
        # Try to find JSON directly
        json_str = raw_response.strip()
    
    try:
        verdict = json.loads(json_str)
        
        # Validate required fields
        required_fields = ["level", "principles", "ran_ok", "verdict"]
        for field in required_fields:
            if field not in verdict:
                return {
                    "level": None,
                    "principles": [],
                    "ran_ok": False,
                    "verdict": "error",
                    "error": f"Missing required field: {field}"
                }
        
        return verdict
    
    except json.JSONDecodeError as e:
        # Return a structured error so the UI can show it
        return {
            "level": None,
            "principles": [],
            "ran_ok": False,
            "verdict": "error",
            "error": f"Could not parse examiner verdict: {str(e)}",
            "raw": raw_response[:500]
        }


def grade_prompt(api_key: str, level: int, principles: list, student_prompt: str, 
                 sample_input: str, live_output: str, 
                 judge_model: str = "openai/gpt-4o") -> dict:
    """
    Grade a student prompt using the examiner.
    
    Args:
        api_key: OpenRouter API key
        level: Current level number
        principles: List of principles for this level
        student_prompt: The student's prompt
        sample_input: The level's sample input
        live_output: The output from running the student prompt
        judge_model: The model to use as judge
    
    Returns:
        Verdict dict from the examiner
    """
    if not api_key:
        return {
            "level": level,
            "principles": [],
            "ran_ok": False,
            "verdict": "error",
            "error": "No API key found. Set OPENROUTER_API_KEY in your .env file."
        }
    
    try:
        client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
        )
        
        messages = build_examiner_messages(
            level=level,
            principles=principles,
            student_prompt=student_prompt,
            sample_input=sample_input,
            live_output=live_output
        )
        
        response = client.chat.completions.create(
            model=judge_model,
            messages=messages,
            temperature=0.1,  # Low temp for consistent grading
            max_tokens=512,
        )
        
        raw = response.choices[0].message.content or ""
        return parse_examiner_verdict(raw)
    
    except Exception as e:
        return {
            "level": level,
            "principles": [],
            "ran_ok": False,
            "verdict": "error",
            "error": f"Examiner error: {str(e)}"
        }