# How to Run the FastAPI Backend (Windows)

## 1. Open a terminal and go to the backend directory:
```
cd backend
```

## 2. Activate the virtual environment:
```
..\.venv\Scripts\Activate.ps1
```

## 3. Start the FastAPI server (use --app-dir to fix module errors):
```
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --app-dir .
```

- This ensures Python and Uvicorn can find your app module.
- If you see a module error, double-check you are in the backend directory and using the correct virtual environment.

---

**Tip:** You can copy these steps into your README or keep this file for future reference.
