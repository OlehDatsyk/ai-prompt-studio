# INSTRUCTION.md - Complete Beginner's Setup Guide

This guide assumes **no prior experience**. Follow it top to bottom and you'll have AI Prompt Studio running on your own computer, then live on the internet.

---

## 1. Install Python

AI Prompt Studio needs **Python 3.11 or newer**.

**Windows**
1. Go to https://www.python.org/downloads/
2. Download the latest Python 3 installer.
3. Run it. **Check the box "Add python.exe to PATH"** before clicking Install.
4. Open Command Prompt and confirm it worked: `python --version`

**macOS**
1. Go to https://www.python.org/downloads/macos/ and download the latest installer, or run `brew install python` if you have Homebrew.
2. Confirm: open Terminal and run `python3 --version`

**Linux**
Most distributions already have Python 3. Confirm with `python3 --version`. If missing: `sudo apt install python3 python3-venv python3-pip` (Debian/Ubuntu).

## 2. Install Git

Git lets you download (clone) the project and, later, push it to GitHub.

- **Windows**: download from https://git-scm.com/download/win and run the installer with default options.
- **macOS**: run `git --version` in Terminal - macOS will prompt you to install the Xcode Command Line Tools if it's missing.
- **Linux**: `sudo apt install git`

Confirm it worked: `git --version`

## 3. Install Visual Studio Code (optional but recommended)

1. Download from https://code.visualstudio.com/
2. Install it, then open the project folder with **File -> Open Folder**.
3. Install the "Python" extension from the Extensions panel for syntax highlighting and debugging.

## 4. Get the project onto your computer

```bash
git clone https://github.com/your-username/ai-prompt-studio.git
cd ai-prompt-studio
```

(If you downloaded a ZIP instead of using Git, extract it and `cd` into the extracted folder.)

## 5. Create a virtual environment

A virtual environment keeps this project's Python packages separate from everything else on your computer.

**Windows (Command Prompt):**
```bat
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux (Terminal):**
```bash
python3 -m venv venv
source venv/bin/activate
```

You'll know it worked because your prompt will now start with `(venv)`.

## 6. Install dependencies

With the virtual environment active:

```bash
pip install -r requirements.txt
```

This installs FastAPI, Uvicorn, SQLAlchemy, and the OpenAI/Anthropic/Gemini SDKs.

## 7. Set your API keys

1. Copy the example environment file:
   - Windows: `copy .env.example .env`
   - macOS/Linux: `cp .env.example .env`
2. Open `.env` in a text editor.
3. Paste in the API keys for whichever providers you want to test with:
   - OpenAI: https://platform.openai.com/api-keys
   - Anthropic Claude: https://console.anthropic.com/settings/keys
   - Google Gemini: https://aistudio.google.com/app/apikey

You do **not** need all three. The Generator, Optimizer, Library, and Evaluator work with zero keys - only the Tester and Comparison views need at least one key.

**Never share your `.env` file or commit it to GitHub.** It's already listed in `.gitignore`.

## 8. Run the application locally

```bash
uvicorn app:app --reload
```

Open your browser to:
- **http://localhost:3005** - the landing page
- **http://localhost:3005/app** - the workbench

Alternatively, double-click:
- `Start App.bat` on Windows
- `Start App (Mac).command` on macOS (you may need to right-click -> Open the first time, since it's downloaded from the internet)

These scripts create the virtual environment, install dependencies, check your `.env` file, and launch the app automatically.

## 9. Deploying to Render

1. Create a free account at https://render.com
2. Push your project to a GitHub repository (see step 4, but pushing instead of cloning).
3. In Render: **New -> Blueprint**, and select your repository. Render will detect `render.yaml` automatically.
4. Once created, go to the service's **Environment** tab and add your real API keys as environment variables (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`).
5. Click **Deploy**. Render will run `pip install -r requirements.txt` then start the app with `uvicorn app:app --host 0.0.0.0 --port $PORT`.
6. Your app will be live at the `.onrender.com` URL Render assigns you.

## 10. Deploying to Railway

1. Create a free account at https://railway.app
2. Push your project to GitHub.
3. In Railway: **New Project -> Deploy from GitHub repo**, and select your repository. `railway.json` is detected automatically.
4. Open the **Variables** tab and add `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`.
5. Railway builds and deploys automatically. Click **Generate Domain** under **Settings** to get a public URL.

## 11. Troubleshooting

| Problem | Fix |
|---|---|
| `python: command not found` | Reinstall Python and make sure "Add to PATH" was checked (Windows), or use `python3` instead of `python` (macOS/Linux). |
| `pip install` fails on a package | Make sure your virtual environment is activated (`(venv)` should show in your prompt), then retry. Upgrade pip: `python -m pip install --upgrade pip`. |
| App starts but "not configured" shows for every provider | You haven't filled in `.env`, or you edited `.env` but didn't restart the server - stop it (Ctrl+C) and run `uvicorn app:app --reload` again. |
| `Address already in use` on port 3005 | Another program is using port 3005. Run `uvicorn app:app --reload --port 8001` and use that port instead. |
| Blank page or 404 at `/app` | Make sure you're running the server from inside the `ai-prompt-studio` folder, not a subfolder. |
| Render/Railway deploy fails at build | Check the build logs for a missing dependency - confirm `requirements.txt` wasn't modified incorrectly. |
| Render/Railway deploy succeeds but the site 502s | Confirm the start command is exactly `uvicorn app:app --host 0.0.0.0 --port $PORT` and that `$PORT` isn't hardcoded. |
| Database resets after every deploy | On Render, attach a persistent disk (already configured in `render.yaml`) mounted at the `data/` directory. Railway's filesystem is ephemeral on redeploy by default - for production use, consider Railway's Postgres plugin and updating `DATABASE_URL`. |

If you're stuck, re-read the section above the error message carefully - most issues are a missing step, not a bug.
