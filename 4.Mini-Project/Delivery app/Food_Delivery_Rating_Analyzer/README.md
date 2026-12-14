# Food Delivery Rating Analyzer

A beginner-friendly Streamlit application that analyzes food and delivery ratings, identifies the root causes of low-rating comments with Groq AI, recommends restaurant improvements, and drafts polite customer replies.

## Project structure

```text
Food_Delivery_Rating_Analyzer/
├── app.py
├── groq_service.py
├── requirements.txt
├── .env.example
├── README.md
├── test-log.md
├── data/
│   └── delivery_ratings.csv
└── prompts/
    ├── root_cause_prompt.txt
    ├── improvement_prompt.txt
    └── reply_prompt.txt
```

## 1. Install Python libraries

Open a VS Code terminal in the project folder and run:

```powershell
cd "d:\Delivery app\Food_Delivery_Rating_Analyzer"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 2. Configure the Groq API key

1. Create a Groq API key in your Groq account.
2. Copy `.env.example` to `.env`.
3. Replace the placeholder:

```text
GROQ_API_KEY=gsk_your_real_api_key
```

You can instead use Streamlit secrets. Create `.streamlit/secrets.toml` in the project folder:

```toml
GROQ_API_KEY = "gsk_your_real_api_key"
```

Never commit `.env` or secrets to source control.

## 3. Run in VS Code

Select the project virtual environment with `Python: Select Interpreter`, then run:

```powershell
streamlit run app.py
```

Open the local URL printed in the terminal, usually `http://localhost:8501`.

## 4. Upload the dataset

Use **Browse files** in the sidebar to upload `delivery_ratings.csv`, or use the existing file in `data/` when no file is uploaded.

The CSV must contain:

- `order_id`
- `restaurant`
- `cuisine`
- `delivery_minutes`
- `food_rating`
- `delivery_rating`
- `comment`

Invalid, missing, or empty CSV files display a clear validation message.

## 5. Test the features

1. Confirm the metrics show the total orders and average ratings.
2. Review restaurant scorecards and the restaurant performance table.
3. Check rating distribution and delivery-time scatter chart.
4. Click **Run AI Root Cause Analysis** to classify low-rating comments.
5. Click **Generate Improvement Report** for three suggestions per restaurant.
6. Review the five lowest-rated comments.
7. Click **Generate Polite Customer Replies**.

Only comments belonging to orders with a food or delivery rating of 2 or below are sent to Groq for root-cause analysis.

## Troubleshooting

- **Missing API key:** confirm `.env` is in the project root or Streamlit secrets is configured.
- **Model/API error:** verify the key, internet connection, and Groq service availability.
- **Invalid category:** the application rejects categories outside `Food`, `Delivery`, `Packaging`, `Price`, and `Other`.
- **CSV upload error:** confirm every required column exists and at least one usable row remains after cleaning.
