# BSU RAK Institutional Assistant

This project is a CustomTkinter chatbot for Bath Spa University RAK students and applicants. It uses OpenAI-assisted intent classification, a hardcoded structured knowledge base, and a three-column Luxury Dark interface.

## File Structure

```text
Artifact 2/
├── main.py
├── gui.py
├── intents.py
├── requirements.txt
├── .env.example
└── README.md
```

## Five Intents

- `Greeting`: welcomes students and applicants to the Ras Al Khaimah campus.
- `Academics_Query`: explains programmes such as BSc Creative Computing, BA Business and Management, BSc Psychology, and MSc options.
- `Admissions_Action`: covers tuition guidance, merit or need-based scholarships, and UK campus transfer options.
- `IT_Support_FAQ`: answers MFA setup, student status letter, and BSU account unlocking questions.
- `Campus_Info`: provides office timings, RAKEZ Academic Zone 3 location, and admissions contact details.

## Assessment Alignment

- Modular code: `main.py` stores the shared theme and starts the app, `gui.py` owns the interface, and `intents.py` owns chatbot logic.
- Secure environment: `OPENAI_API_KEY` is loaded from `.env`.
- Structured responses: every interaction returns a dictionary from `bsu_knowledge_base` and displays it in the Details Panel.
- Natural chat: the center chat window shows only clean user-facing sentences.
- Validation: unsupported input is routed to `Unknown` instead of hallucinating.

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Create a `.env` file in the project folder:

```text
OPENAI_API_KEY=your_real_openai_api_key_here
```

3. Run the chatbot:

```bash
python main.py
```

## Example Prompts

- `hello`
- `tell me about BSc Creative Computing`
- `what scholarships are available?`
- `can I transfer to the UK campus?`
- `help with MFA setup`
- `where is the campus?`
