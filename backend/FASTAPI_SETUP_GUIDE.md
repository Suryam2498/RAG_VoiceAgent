# FastAPI Backend Setup Guide (Windows)

## 1. Activate the Virtual Environment

Open PowerShell and run:

```
backend\.venv\Scripts\activate
```

## 2. Install Dependencies

After activation, install all required packages:

```
pip install -r backend/requirements.txt
```

## 3. Run the Backend Server

With the `.venv` still activated, start the server:

```
python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

## 4. VS Code Interpreter (Recommended)
- In VS Code, open the Command Palette (`Ctrl+Shift+P`)
- Search for `Python: Select Interpreter`
- Choose the one from `backend\.venv`

## 5. Troubleshooting
- If you see `ModuleNotFoundError`, make sure you activated `.venv` **before** installing or running anything.
- If you have spaces in your folder names, always use quotes around paths in scripts or tasks.
- If you ever get stuck, delete `.venv` and recreate it:
  ```
  python -m venv backend/.venv
  backend\.venv\Scripts\activate
  pip install -r backend/requirements.txt
  ```

---

**Tip:** Always use the same terminal session for activation, install, and running the server.
