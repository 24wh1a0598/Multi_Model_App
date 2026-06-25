"""
Prompt Doctor - Runner
Runs a student prompt on the level's sample input using OpenRouter.
"""

import os
from openai import OpenAI


def run_student_prompt(api_key: str, student_prompt: str, sample_input: str, model: str = "gpt-4o") -> str:
    """
    Runs the student's prompt on the given sample input via OpenRouter.
    
    Args:
        api_key: OpenRouter API key
        student_prompt: The prompt written by the student
        sample_input: The level's sample input to run the prompt against
        model: The model to use (default gpt-4o)
    
    Returns:
        The model's output text
    """
    if not api_key:
        return "ERROR: No API key found. Set OPENROUTER_API_KEY in your .env file."
    
    if not student_prompt.strip():
        return "ERROR: No prompt written yet. Write a prompt in the editor on the left."
    
    try:
        # Use OpenRouter's OpenAI-compatible endpoint
        client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
        )
        
        # The student prompt is like a system message; the sample input is the user message
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": student_prompt},
                {"role": "user", "content": sample_input}
            ],
            temperature=0.2,
            max_tokens=512,
        )
        
        return response.choices[0].message.content or "ERROR: Empty response from model."
    
    except Exception as e:
        return f"ERROR: {str(e)}"