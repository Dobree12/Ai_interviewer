# AI Interviewer

An interactive AI-powered interview system that conducts short interviews on user-selected topics. It uses a local Llama 2 model via Ollama to generate questions and summaries.

## Features

- Topic selection for interviews
- AI-generated questions (3-5 per interview)
- Interactive Q&A in the terminal
- AI summary of your responses
- Persistent storage in JSON and text formats
- Local Llama 2 via Ollama (no API keys)
- Optional React UI + FastAPI backend

## Requirements

- Python 3.8 or higher
- Ollama installed and running
- Llama 2 model pulled (e.g., `ollama pull llama2`)

## Installation

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Ensure Ollama is running and the model is available:
```bash
ollama pull llama2
```

## Usage

Run the application:
```bash
python main.py
```

### React UI + FastAPI

Run the API backend:
```bash
python -m uvicorn backend.app:app --reload
```

Run the React frontend:
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

### Main Menu Options

1. Start new interview
   - Enter a topic for the interview
   - Choose the number of questions (3-5)
   - Answer each question as it appears
   - View the AI-generated summary
   - Interview is automatically saved

2. View saved interviews
3. Exit

### During the Interview

- Questions are displayed one at a time
- Type your answer and press Enter twice (or type 'END' on a new line) to finish
- The interview progresses through all questions
- At the end, you see a summary of your responses

## Project Structure

```
Interviewer/
  main.py           # Main entry point with terminal UI
  llm.py            # LLM provider integration (Ollama Llama 2)
  interview.py      # Core interview logic
  storage.py        # Interview storage and retrieval
  requirements.txt  # Python dependencies
  README.md         # This file
  interviews/       # Directory where interviews are saved (created automatically)
```

## Storage Format

Interviews are saved in two formats:

1. JSON (`*.json`): machine-readable format with all interview data
2. Text (`*.txt`): human-readable transcript with questions, answers, and summary

Both files are saved in the `interviews/` directory with timestamps and topic names in the filename.

## Customization

### Changing the Default Model

The default model is `llama2`. If you want to change it, edit `llm.py` and pass a different model name to `OllamaProvider`.

### Adjusting Question Count

The default is 5 questions, but you can change it in the interview setup (3-5 range).

## Example Interview Flow

```
1. User selects "AI in the workplace" as topic
2. System generates 5 questions
3. User answers each question
4. System generates summary
5. Interview saved to interviews/ directory
```

## Troubleshooting

### Ollama Issues
- Make sure Ollama is running (`ollama serve`)
- Verify the model is available (`ollama pull llama2`)

### Import Errors
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Check that you're using Python 3.8+

### Question Generation Issues
- Some models may occasionally generate fewer questions than requested
- The system will pad with follow-up prompts if needed

## License

This project is provided as-is for educational and personal use.

## Acknowledgments

Inspired by the idea of structured AI interviews.
