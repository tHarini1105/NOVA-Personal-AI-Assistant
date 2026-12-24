# Nova – AI Personal Assistant

An AI-powered personal assistant built with **Python, Streamlit, SQLite, and Google Gemini**. Nova brings study support, coding assistance, resume analysis, interview preparation, and productivity tools together in one application.

## Live Demo

🚀 **[Launch Nova](https://nova-personal-ai-assistant-lqvxjluxxvguaijtpgepkj.streamlit.app/)**

💻 **[GitHub Repository](https://github.com/Katyaeni17/NOVA-Personal-AI-assistant)**

## Features

### AI Assistance
- AI-powered chat using Google Gemini.
- Study Assistant for concept explanations.
- Dynamic quiz generation with answer evaluation and score tracking.
- Coding Assistant for code explanations, debugging, and optimization.

### Career Development
- Resume analysis and personalized feedback from PDF uploads.
- Interview practice.
- Job description analysis.
- Job application tracking.

### Productivity
- Task creation and management.
- Task priorities, due dates, and overdue filters.
- Dashboard with task, conversation, and quiz statistics.
- Study goals and progress tracking.

## Application Screenshots

### Dashboard
![Nova Dashboard](screenshots/dashboard.png)

### AI Chat
![Nova AI Chat](screenshots/ai-chat.png)

### Study Assistant & Quiz
![Nova Quiz](screenshots/quiz.png)

### Resume Analyzer
![Nova Resume Analyzer](screenshots/resume-analyzer.png)
### User Experience
- Dark and light themes.
- Persistent local data storage.
- Simple and interactive Streamlit interface.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | User interface |
| SQLite | Persistent data storage |
| Google Gemini API | AI-powered features |
| PyPDF | Resume PDF text extraction |

## Project Structure

```text
NOVA-Personal-AI-assistant/
│
├── app.py
├── database.py
├── services/
│   ├── ai_service.py
│   └── resume_service.py
├── tests/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Run Locally

**Requirements:** Python 3.10 or newer.

1. Clone the repository:

```bash
git clone https://github.com/Katyaeni17/NOVA-Personal-AI-assistant.git
cd NOVA-Personal-AI-assistant
```

2. Create and activate a virtual environment:

```powershell
py -3.10 -m venv .venv
.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Create your environment file:

```powershell
Copy-Item .env.example .env
```

5. Add your Gemini API key to `.env`:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
```

6. Run the application:

```powershell
streamlit run app.py
```

## Deployment

Nova is deployed using **Streamlit Community Cloud**.

To deploy your own instance:

1. Fork this GitHub repository.
2. Connect the repository to Streamlit Community Cloud.
3. Set `app.py` as the application entry point.
4. Add the required Gemini API credentials under **App Settings → Secrets**.

Example secrets:

```toml
GEMINI_API_KEY = "your_gemini_api_key"
GEMINI_MODEL = "gemini-2.5-flash"
```

## Testing

Run the automated tests:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Check Python compilation:

```powershell
.venv\Scripts\python.exe -m py_compile app.py database.py services\ai_service.py services\resume_service.py
```

Check dependencies:

```powershell
.venv\Scripts\python.exe -m pip check
```

AI requests requiring Gemini need a valid API key and internet connectivity.

## Security and Data Storage

- API credentials are stored in environment variables or Streamlit Secrets.
- Never commit `.env`, API keys, or private credentials.
- SQLite stores application data locally.
- Resume uploads are processed in memory and are not permanently stored.
- Streamlit Community Cloud local storage is not guaranteed to persist across restarts or redeployments.

## Future Enhancements

- User authentication and individual profiles.
- Cloud database integration.
- Enhanced analytics and personalized learning recommendations.
- Additional AI-powered career tools.

---

**Built with Python, Streamlit, SQLite, and Google Gemini.**
