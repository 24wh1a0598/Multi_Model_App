# Prompt Doctor

Prompt Doctor is a Streamlit app that turns prompt engineering into a five-level training game. You write a prompt, the app runs it against a sample input, and an AI examiner grades it against escalating prompt-design principles.

## What this project does

- Teaches prompt engineering through progressive levels
- Lets you test prompts against sample inputs
- Uses an AI examiner to evaluate whether your prompt satisfies the level's criteria
- Supports different judge models through OpenRouter

## Project structure

- `app.py` – main Streamlit application
- `examiner.py` – grading logic and examiner prompt
- `levels.py` – the five prompt-engineering levels and sample inputs
- `runner.py` – executes the student prompt against the sample input

## Requirements

- Python 3.9+
- An OpenRouter API key

## Setup

1. Clone the repository
2. Create and activate a virtual environment
3. Install dependencies

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install streamlit openai python-dotenv
```

4. Create a `.env` file in the project root and add your API key:

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

## Run the app

```bash
streamlit run app.py
```

Then open the local URL shown by Streamlit in your browser.

## How it works

1. Choose a level.
2. Write a prompt for the given task.
3. Run it against the sample input.
4. Review the examiner feedback and revise your prompt.
5. Advance to the next level once you pass.

## Notes

- The app uses OpenRouter’s OpenAI-compatible API endpoint.
- You can change the judge model from the sidebar.
- The default experience is designed for prompt engineering practice and feedback.

## License

This project is provided as-is for personal or educational use.
