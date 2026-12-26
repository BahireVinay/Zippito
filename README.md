# Zippto Night Owl
- Report and CFO memo: `report/zippto_report.pdf`
- 12 answers with queries: `analysis/answers.md`
- SQL: `sql/` (01 clean, 03 model, 02 questions)
- Cleaned data: `data/orders_clean.csv.gz`
- Dashboard: `dashboard/app.py`

## Run
    pip install -r requirements.txt -r dashboard/requirements.txt
    python analysis/build.py
    streamlit run dashboard/app.py

## Deploy (Streamlit Community Cloud)
1. Create a public GitHub repo (after the brief unlocks) and push this folder.
2. At share.streamlit.io sign in with GitHub and create an app from the repo.
3. Set the main file path to `dashboard/app.py` and deploy.
4. Open the link in a private window to confirm it is public, then add it here.

Check the dataset sharing rules before publishing data files.

## Ask the data (optional)
Add `ANTHROPIC_API_KEY` in the Streamlit app secrets. Never commit the key. Each question is a paid API call.
