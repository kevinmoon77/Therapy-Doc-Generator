## Therapy-Doc-Generator

Therapy clinical documentation generator with a modern PyQt5 UI and Cohere-powered text generation.

### Prerequisites
- Python 3.9+
- Cohere API key

### Setup
1. Install dependencies:
```
pip install -r requirements.txt
```
2. Provide your Cohere API key via environment variable or config file:
- Option A (recommended):
```
export COHERE_API_KEY=YOUR_KEY
```
- Option B: Edit `config.json` and set `COHERE_API_KEY`.

### Run
```
python main.py
```

### Features
- Login screen (default user: `user` / `123123`)
- Discipline and subspecialty selection with toggle buttons
- Asynchronous note generation with progress indicator
- Caching of generated notes for repeat prompts
- Compliance suggestions
- Copy to Clipboard and Tumble alternatives
- Feedback thumbs up/down persisted to `user_data.json`

### Notes
- Keyboard: hold Ctrl to multi-select subspecialties.
- If the API key is invalid/missing, you will be prompted in-app.
