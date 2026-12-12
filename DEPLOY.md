# Put the website online (free public link) — Render

You will get a link like `https://scam-job-analysis.onrender.com` that anyone can open from any phone or laptop.

## Step 1 - Put the project on GitHub
1. Create a free account at https://github.com
2. Click **New repository** → name it `scam-job-analysis` → **Public** → **Create repository**.
3. On the next page click **uploading an existing file**.
4. Open the project folder on your laptop (the one that contains `app.py`).
   Select **everything inside it EXCEPT the `venv` folder** and drag it into the GitHub page.
   (`venv` is only for your laptop; it is huge and must not be uploaded.)
5. Click **Commit changes**.
   Check that `app.py`, `render.yaml`, `requirements.txt` and the folders `ml`, `data`, `templates`, `static` are visible at the top level of the repository (not inside another folder).

## Step 2 - Create the website on Render
1. Go to https://render.com → **Get Started** → sign up with your GitHub account.
2. Click **New +** → **Blueprint** → connect your `scam-job-analysis` repository.
3. Render reads `render.yaml` automatically. Click **Apply** (free plan).
4. Wait 4-8 minutes while it installs the libraries and trains the model. Watch the **Logs** tab.
5. When it says **Live**, click the link at the top (`https://....onrender.com`). Share this link with anyone.

## Things to know about the free plan
* **Sleeping:** after ~15 minutes with no visitors the site goes to sleep. The next visitor waits ~30-60 seconds while it wakes up. Open the link once before a demo or viva.
* **Reports reset:** the free plan has no permanent disk, so reports added with "Add Report to Dashboard" are erased whenever the site restarts or redeploys; it goes back to the 85 demo cases. To keep reports permanently, use a managed database (set `DB_BACKEND=mysql` with a hosted MySQL) or Render's paid disk.
* **Spam protection:** each visitor is limited to 30 analyses per minute and 10 added reports per hour (change with the `RATE_ANALYZE_PER_MIN` / `RATE_CASES_PER_HOUR` environment variables).
* **Screenshot OCR on the server** is not installed on Render. The browser still reads screenshots itself with Tesseract.js, so uploading a screenshot works normally.
* **Updating the site:** change files on GitHub (or upload new ones) and Render redeploys by itself.

## Alternative: PythonAnywhere (does not sleep, keeps files)
1. Sign up at https://www.pythonanywhere.com (free "Beginner" account).
2. **Files** tab → upload the project zip → open a **Bash console** → `unzip` it.
3. In the console: `python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt && python train_model.py`
4. **Web** tab → **Add a new web app** → **Manual configuration** → pick the same Python version → set the virtualenv path to your `venv`.
5. Edit the WSGI file so it contains:
   ```python
   import sys
   sys.path.insert(0, "/home/YOURUSERNAME/scam-job-analysis")
   from app import app as application
   ```
6. Click **Reload**. Your link is `https://YOURUSERNAME.pythonanywhere.com`.
   (Free accounts can only reach whitelisted sites from the server; this app does not need any.)
