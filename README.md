# AI Interviewer

An interactive AI-powered interview system that conducts short interviews on user-selected topics. This application mimics a simplified version of the Anthropic Interviewer tool, allowing users to engage in AI-generated interviews and receive summaries of their responses.

## Features

- 🎯 **Topic Selection**: Choose any topic for your interview (e.g., "AI in the workplace", "productivity tools", "scientific research")
- 🤖 **AI-Generated Questions**: Automatically generates 3-5 sequential, thoughtful interview questions
- 💬 **Interactive Q&A**: Collects your answers in a user-friendly terminal interface
- 📊 **AI Summary**: Generates a brief summary analyzing themes, sentiment, and key points from your responses
- 💾 **Persistent Storage**: Saves interview transcripts and summaries in both JSON and human-readable text formats
- 🔄 **Multiple LLM Providers**: Supports both OpenAI (GPT) and Anthropic (Claude) models

## Requirements

- Python 3.8 or higher
- API key for either:
  - OpenAI (for GPT models) - [Get your API key](https://platform.openai.com/api-keys)
  - Anthropic (for Claude models) - [Get your API key](https://console.anthropic.com/)

## Installation

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set your API key as an environment variable:

**For OpenAI:**
```bash
# Windows (PowerShell)
$env:OPENAI_API_KEY="your-api-key-here"

# Windows (CMD)
set OPENAI_API_KEY=your-api-key-here

# Linux/Mac
export OPENAI_API_KEY="your-api-key-here"
```

**For Anthropic:**
```bash
# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="your-api-key-here"

# Windows (CMD)
set ANTHROPIC_API_KEY=your-api-key-here

# Linux/Mac
export ANTHROPIC_API_KEY="your-api-key-here"
```

Alternatively, you can enter your API key when prompted during the interview.

## Usage

Run the application:
```bash
python main.py
```

### Main Menu Options

1. **Start new interview**: Begin a new interview session
   - Select your LLM provider (OpenAI or Anthropic)
   - Enter a topic for the interview
   - Choose the number of questions (3-5)
   - Answer each question as it appears
   - View the AI-generated summary
   - Interview is automatically saved

2. **View saved interviews**: Browse and view previously saved interviews

3. **Exit**: Close the application

### During the Interview

- Questions will be displayed one at a time
- Type your answer and press Enter twice (or type 'END' on a new line) to finish answering
- The interview will automatically progress through all questions
- At the end, you'll see a summary of your responses

## Project Structure

```
Interviewer/
├── main.py          # Main entry point with terminal UI
├── llm.py           # LLM provider integration (OpenAI, Anthropic)
├── interview.py     # Core interview logic
├── storage.py       # Interview storage and retrieval
├── requirements.txt # Python dependencies
├── README.md        # This file
└── interviews/      # Directory where interviews are saved (created automatically)
```

## Storage Format

Interviews are saved in two formats:

1. **JSON** (`*.json`): Machine-readable format with all interview data
2. **Text** (`*.txt`): Human-readable transcript with questions, answers, and summary

Both files are saved in the `interviews/` directory with timestamps and topic names in the filename.

## Customization

### Changing the Default Model

Edit `main.py` and modify the `get_llm_provider` call:

```python
# For OpenAI
llm_provider = get_llm_provider("openai", model="gpt-4")  # or "gpt-3.5-turbo"

# For Anthropic
llm_provider = get_llm_provider("anthropic", model="claude-3-opus-20240229")
```

### Adjusting Question Count

The default is 5 questions, but you can change it in the interview setup (3-5 range).

## Example Interview Flow

```
1. User selects "AI in the workplace" as topic
2. System generates 5 questions:
   - "How do you see AI transforming the modern workplace?"
   - "What are the biggest challenges in implementing AI at work?"
   - ...
3. User answers each question
4. System generates summary:
   "The interview revealed several key themes around AI in the workplace...
    The responses showed a generally optimistic but cautious sentiment..."
5. Interview saved to interviews/ directory
```

## Troubleshooting

### API Key Issues
- Make sure your API key is set correctly
- Check that you have sufficient API credits/quota
- Verify the key has the correct permissions

### Import Errors
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Check that you're using Python 3.8+

### Question Generation Issues
- Some models may occasionally generate fewer questions than requested
- The system will attempt to generate additional questions if needed

## License

This project is provided as-is for educational and personal use.

## Acknowledgments

Inspired by the [Anthropic Interviewer](https://www.anthropic.com/news/anthropic-interviewer) tool.
