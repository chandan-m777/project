# Startup Guide - How to Run Without Errors

## ⚠️ Important: Always follow this order

### Step 1: Start Backend First (Terminal 1)

```powershell
cd "C:\Users\chandan.m\Desktop\Major Project"
backend\.venv\Scripts\Activate
python -m uvicorn backend.app:app --reload
```

**Wait until you see:**
```
INFO: Application startup complete.
INFO: Uvicorn running on http://127.0.0.1:8000
```

**Common errors at this step:**

- **Error: "ModuleNotFoundError: No module named 'backend'"**
  - ✅ Fix: Make sure you're in the project root directory (not inside backend folder)
  - ✅ Run: `cd "C:\Users\chandan.m\Desktop\Major Project"` first

- **Error: "FileNotFoundError: Dataset not found"**
  - ✅ Fix: Check if `dataset/sample_crop_data.csv` exists
  - ✅ The model will automatically retrain if needed

- **Error: "KeyError" or feature mismatch**
  - ✅ Fix: Delete the old model file: `backend\ml_model\crop_yield_model.joblib`
  - ✅ Restart backend - it will retrain automatically

- **Error: "Port 8000 already in use"**
  - ✅ Fix: Close other terminal windows or stop existing processes
  - ✅ Or change port: `--port 8001` (then update frontend URL)

---

### Step 2: Start Frontend (Terminal 2 - NEW WINDOW)

Open a **new PowerShell window** and run:

```powershell
cd "C:\Users\chandan.m\Desktop\Major Project"
cd frontend
.venv\Scripts\Activate
streamlit run app.py
```

**Wait until you see:**
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8501
```

**Common errors at this step:**

- **Error: "No connection could be made"**
  - ✅ Fix: Make sure backend is running first (Step 1)
  - ✅ Check backend window shows "Application startup complete"
  - ✅ Wait 5 seconds after backend starts before starting frontend

- **Error: "ModuleNotFoundError"**
  - ✅ Fix: Make sure virtual environment is activated
  - ✅ Reinstall: `pip install -r requirements.txt`

---

## ✅ Checklist Before Starting

- [ ] Backend virtual environment exists: `backend\.venv\Scripts\python.exe`
- [ ] Frontend virtual environment exists: `frontend\.venv\Scripts\python.exe`
- [ ] Dataset file exists: `dataset\sample_crop_data.csv`
- [ ] No other processes using port 8000 or 8501
- [ ] You're in the project root directory

---

## 🔧 Quick Fixes

### If you see "soil_ph" errors:

The model might be old. Delete and retrain:

```powershell
Remove-Item "backend\ml_model\crop_yield_model.joblib" -ErrorAction SilentlyContinue
Remove-Item "backend\ml_model\model_metadata.json" -ErrorAction SilentlyContinue
```

Then restart backend - it will retrain automatically.

### If backend won't start:

1. Check you're in the right directory:
   ```powershell
   Get-Location  # Should show: C:\Users\chandan.m\Desktop\Major Project
   ```

2. Verify virtual environment:
   ```powershell
   Test-Path "backend\.venv\Scripts\python.exe"  # Should be True
   ```

3. Reinstall dependencies:
   ```powershell
   backend\.venv\Scripts\Activate
   pip install -r backend\requirements.txt
   ```

---

## 🎯 Normal Startup Sequence

1. **Terminal 1** → Start Backend → Wait for "Application startup complete"
2. **Terminal 2** → Start Frontend → Browser opens automatically
3. **Use the dashboard** → Everything should work!

---

## 📝 Remember

- ✅ **Always start backend FIRST**
- ✅ **Keep both terminal windows open** while using the system
- ✅ **Backend must show "Application startup complete"** before starting frontend
- ✅ **If you get errors, check which step failed** and use the fixes above

