# Troubleshooting Guide - Fix Common Errors

## 🔴 Most Common Errors & Quick Fixes

### Error 1: "No connection could be made because the target machine actively refused it"

**Cause:** Backend server is not running.

**Fix:**
1. Open Terminal 1 (PowerShell)
2. Run:
   ```powershell
   cd "C:\Users\chandan.m\Desktop\Major Project"
   backend\.venv\Scripts\Activate
   python -m uvicorn backend.app:app --reload
   ```
3. **Wait** until you see: `INFO: Application startup complete.`
4. **Then** start frontend in a new terminal

---

### Error 2: "ModuleNotFoundError: No module named 'backend'"

**Cause:** Running uvicorn from wrong directory.

**Fix:**
- Make sure you're in the **project root**: `C:\Users\chandan.m\Desktop\Major Project`
- **NOT** inside the `backend` folder
- Check with: `Get-Location`

---

### Error 3: "Port 8000 already in use"

**Cause:** Another process is using port 8000.

**Fix:**
1. Find and close the process:
   ```powershell
   netstat -ano | findstr :8000
   ```
2. Stop the process:
   ```powershell
   taskkill /PID <process_id> /F
   ```
3. Or use a different port:
   ```powershell
   python -m uvicorn backend.app:app --reload --port 8001
   ```

---

### Error 4: "KeyError: 'soil_ph'" or Feature mismatch

**Cause:** Old model doesn't have the new `soil_ph` feature.

**Fix:**
1. Delete old model files:
   ```powershell
   Remove-Item "backend\ml_model\crop_yield_model.joblib"
   Remove-Item "backend\ml_model\model_metadata.json"
   ```
2. Restart backend - it will retrain automatically with new features

---

### Error 5: "FileNotFoundError: Dataset not found"

**Cause:** Dataset file is missing.

**Fix:**
- Check if file exists: `Test-Path "dataset\sample_crop_data.csv"`
- File should be at: `C:\Users\chandan.m\Desktop\Major Project\dataset\sample_crop_data.csv`

---

### Error 6: Frontend shows errors immediately

**Cause:** Started frontend before backend was ready.

**Fix:**
1. **Always start backend FIRST**
2. Wait until backend shows: `Application startup complete`
3. Wait 5 seconds more
4. **Then** start frontend

---

## ✅ Correct Startup Order

```
1. Terminal 1: Start Backend
   ↓
2. Wait for "Application startup complete"
   ↓
3. Wait 5 more seconds
   ↓
4. Terminal 2: Start Frontend
   ↓
5. Browser opens automatically
```

---

## 🔍 Check if Everything is Ready

Run these checks before starting:

```powershell
# Check backend virtual environment
Test-Path "backend\.venv\Scripts\python.exe"

# Check frontend virtual environment  
Test-Path "frontend\.venv\Scripts\python.exe"

# Check dataset
Test-Path "dataset\sample_crop_data.csv"

# Check if ports are free
netstat -ano | findstr ":8000"
netstat -ano | findstr ":8501"
```

---

## 💡 Tips to Avoid Errors

1. ✅ **Always start backend first** - Frontend needs it
2. ✅ **Wait for backend to fully start** - Don't rush
3. ✅ **Keep terminal windows open** - Closing them stops the servers
4. ✅ **Check for error messages** - Read what the terminal says
5. ✅ **Run from project root** - Not from backend or frontend folders

---

## 🆘 Still Having Issues?

1. Share the **exact error message** from the terminal
2. Note **which step** failed (backend or frontend)
3. Check the terminal window for error details

