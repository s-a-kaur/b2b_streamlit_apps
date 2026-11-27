# B2B Growth Intelligence - Streamlit Demo

Workbook-backed demonstration of lead intake, enrichment, Customer 360 review, and BANT lead prioritization.

## Project layout

```text
app.py
data_engineer.py
lead_scoring.py
requirements.txt
Files/
  Lead_Enrichment_File.xlsx
  lead_prioritization_data.xlsx
```

## Local launch

Requires Python 3.10 or newer.

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Streamlit Community Cloud

1. Push the project files (preserving `Files` capitalization) to a GitHub repository.
2. Open https://share.streamlit.io/ and select **Create app**.
3. Choose the GitHub repository, branch, and entrypoint `app.py`.
4. Deploy and check the application logs if the initial build fails.

## Demo flow

1. Select **Data Ingestion & Enrichment**. Upload `Files/Lead_Enrichment_File.xlsx` manually in the sidebar.
2. Run enrichment (15 received, 10 accepted, 5 excluded); review the Customer 360 preview and confirm within the current app session.
3. Switch to **Prioritization & Recommendation** and run the BANT workflow. This page reads `Files/lead_prioritization_data.xlsx` independently of the uploaded batch.
4. Review the 10 accepted leads (5 high, 3 medium, 2 low) and download the CRM-ready CSV.

## Demo-only behavior and data considerations

- The pipeline demonstrations use workbook-backed records and step delays; they do not call live external enrichment vendors.
- Customer 360 confirmation is stored in Streamlit session state, not an external database.
- Platform totals are configured illustrative baseline numbers; projected totals are not CRM-confirmed.
- Some growth article URLs in the provided workbook use reserved `.test` domains and are not live sources.
- **Before uploading to a public GitHub repository, confirm the sample data is approved for public disclosure.** This workbook contains contact fields (including names, email addresses and phone numbers). Use a private repo or sanitized inputs where appropriate.
- The app requires an internet connection to load its remote sidebar logo.
