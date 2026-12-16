"""Food Delivery Rating Analyzer - Streamlit dashboard."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import groq_service


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "delivery_ratings.csv"
REQUIRED_COLUMNS = [
    "order_id",
    "restaurant",
    "cuisine",
    "delivery_minutes",
    "food_rating",
    "delivery_rating",
    "comment",
]


st.set_page_config(
    page_title="Food Delivery Rating Analyzer",
    page_icon="🍽️",
    layout="wide",
)


@st.cache_data(show_spinner=False)
def load_csv(file_or_path) -> pd.DataFrame:
    """Load a CSV from an uploaded file or local path."""
    return pd.read_csv(file_or_path)

@st.cache_data(show_spinner=False)
def cached_classify(comment):
    return groq_service.classify_comment(comment)

def clean_and_validate(raw_df: pd.DataFrame):
    """Validate required columns and clean data used by the dashboard."""
    if raw_df is None or raw_df.empty:
        return None, "The uploaded CSV is empty. Please upload a file with at least one data row."

    missing = [column for column in REQUIRED_COLUMNS if column not in raw_df.columns]
    if missing:
        return None, "Missing required column(s): " + ", ".join(missing)

    df = raw_df.copy()

    # Pandas handles invalid text, blanks and missing values consistently.
    for column in ["delivery_minutes", "food_rating", "delivery_rating"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df["comment"] = df["comment"].fillna("").astype(str).str.strip()
    for column in ["order_id", "restaurant", "cuisine"]:
        df[column] = df[column].fillna("").astype(str).str.strip()

    df = df.replace("", pd.NA)
    df = df.dropna(subset=["restaurant", "food_rating", "delivery_rating"])

    if df.empty:
        return None, "No usable records remain after cleaning restaurant and rating values."

    return df, None


def average_or_zero(df: pd.DataFrame, column: str) -> float:
    if df.empty:
        return 0.0
    value = df[column].mean()
    return float(value) if pd.notna(value) else 0.0


def find_negative_reviews(df: pd.DataFrame, count: int = 5) -> pd.DataFrame:
    """Return the five comments with the lowest combined rating."""
    reviews = df.copy()
    reviews["comment"] = reviews["comment"].fillna("").astype(str).str.strip()
    reviews = reviews[reviews["comment"] != ""]
    reviews["negative_score"] = (
        reviews["food_rating"].fillna(5) + reviews["delivery_rating"].fillna(5)
    )
    reviews = reviews.sort_values(
        ["negative_score", "delivery_minutes"],
        ascending=[True, False],
        na_position="last",
    )
    return reviews.head(count)


def render_header():
    st.title("🍽️ Food Delivery Rating Analyzer")
    st.write(
        "Analyze customer ratings and comments to identify low-rating root causes, "
        "compare restaurant performance, and create practical improvement actions."
    )


render_header()

with st.sidebar:
    st.header("Dataset")
    uploaded_file = st.file_uploader(
        "Upload delivery_ratings.csv",
        type=["csv"],
        help="The file must contain all seven required columns.",
    )

    st.divider()
    api_key = groq_service.get_groq_api_key()
    if api_key:
        st.success("Groq API key detected")
    else:
        st.warning("Groq API key not configured")


try:
    if uploaded_file is not None:
        raw_df = load_csv(uploaded_file)
        source_name = uploaded_file.name
    else:
        raw_df = load_csv(DATA_FILE)
        source_name = DATA_FILE.name
except Exception as exc:
    st.error(f"Unable to read the CSV file: {exc}")
    st.stop()


df, validation_error = clean_and_validate(raw_df)
if validation_error:
    st.error(validation_error)
    st.info("Required columns: " + ", ".join(REQUIRED_COLUMNS))
    st.stop()

st.caption(f"Current dataset: **{source_name}**")

# Clear AI results when a different upload replaces the previous dataset.
current_dataset_key = getattr(uploaded_file, "name", str(DATA_FILE))
if st.session_state.get("dataset_key") != current_dataset_key:
    st.session_state["dataset_key"] = current_dataset_key
    st.session_state.pop("root_cause_rows", None)
    st.session_state.pop("improvements", None)
    st.session_state.pop("customer_replies", None)


# ---------- Overview metrics ----------
col1, col2, col3 = st.columns(3)
col1.metric("Total Orders", f"{len(df):,}")
col2.metric("Average Food Rating", f"{average_or_zero(df, 'food_rating'):.2f} / 5")
col3.metric("Average Delivery Rating", f"{average_or_zero(df, 'delivery_rating'):.2f} / 5")

st.divider()

# ---------- Restaurant performance ----------
st.header("Restaurant Performance")

restaurant_summary = (
    df.groupby("restaurant", as_index=False)
    .agg(
        average_food_rating=("food_rating", "mean"),
        average_delivery_rating=("delivery_rating", "mean"),
        average_delivery_minutes=("delivery_minutes", "mean"),
        total_orders=("order_id", "count"),
    )
)
restaurant_summary["overall_performance"] = (
    restaurant_summary["average_food_rating"]
    + restaurant_summary["average_delivery_rating"]
) / 2
restaurant_summary = restaurant_summary.sort_values(
    "overall_performance", ascending=False
).reset_index(drop=True)

scorecard_columns = st.columns(min(4, len(restaurant_summary)))
for index, (_, row) in enumerate(restaurant_summary.head(4).iterrows()):
    with scorecard_columns[index]:
        st.metric(
            str(row["restaurant"]),
            f"{row['overall_performance']:.2f} / 5",
            f"{int(row['total_orders'])} orders",
        )

restaurant_table = restaurant_summary.copy()
restaurant_table["average_food_rating"] = restaurant_table["average_food_rating"].round(2)
restaurant_table["average_delivery_rating"] = restaurant_table["average_delivery_rating"].round(2)
restaurant_table["average_delivery_minutes"] = restaurant_table["average_delivery_minutes"].round(1)
restaurant_table["overall_performance"] = restaurant_table["overall_performance"].round(2)
st.dataframe(restaurant_table, use_container_width=True, hide_index=True)

st.divider()

# ---------- Charts ----------
st.header("Customer and Delivery Insights")
left_chart, right_chart = st.columns(2)

with left_chart:
    st.subheader("Customer Rating Distribution")
    rating_counts = pd.concat(
        [
            df["food_rating"].value_counts().rename("count").to_frame().assign(rating_type="Food"),
            df["delivery_rating"].value_counts().rename("count").to_frame().assign(rating_type="Delivery"),
        ],
        names=["rating"],
    ).reset_index()

    fig_ratings = px.bar(
        rating_counts,
        x="index",
        y="count",
        color="rating_type",
        barmode="group",
        title="Food vs. Delivery Ratings",
        labels={"index": "Rating", "count": "Number of Orders", "rating_type": "Rating Type"},
    )
    fig_ratings.update_layout(xaxis=dict(dtick=1))
    st.plotly_chart(fig_ratings, use_container_width=True)

with right_chart:
    st.subheader("Delivery Time vs. Delivery Rating")
    delivery_data = df.dropna(subset=["delivery_minutes", "delivery_rating"])
    fig_delivery = px.scatter(
        delivery_data,
        x="delivery_minutes",
        y="delivery_rating",
        color="restaurant",
        hover_data=["order_id", "cuisine", "comment"],
        labels={"delivery_minutes": "Delivery Minutes", "delivery_rating": "Delivery Rating"},
        title="Relationship Between Speed and Rating",
    )
    st.plotly_chart(fig_delivery, use_container_width=True)

    if len(delivery_data) > 1:
        correlation = delivery_data["delivery_minutes"].corr(delivery_data["delivery_rating"])
        if pd.notna(correlation):
            st.caption(f"Pandas correlation coefficient: **{correlation:.3f}**")

st.divider()

# ---------- AI root cause analysis ----------
st.header("AI Root Cause Analysis")
st.write(
    "The AI receives only individual comments where food rating or delivery rating is 2 or below."
)

if st.button("Run AI Root Cause Analysis", type="primary"):
    if not groq_service.get_groq_api_key():
        st.error("Add GROQ_API_KEY to .env or Streamlit secrets before running AI analysis.")
    else:
        low_rating_rows = df[
            (df["food_rating"] <= 2) | (df["delivery_rating"] <= 2)
        ].copy()
        low_rating_rows = low_rating_rows[low_rating_rows["comment"] != ""]

        if low_rating_rows.empty:
            st.warning("No low-rating comments are available to analyze.")
            st.session_state["root_cause_rows"] = pd.DataFrame()
        else:
            classified_rows = []
            progress = st.progress(0, text="Analyzing low-rating comments...")
            for index, (_, row) in enumerate(low_rating_rows.iterrows(), start=1):
                try:
                    category = cached_classify(row["comment"])
                except Exception as exc:
                    st.error(str(exc))
                    break

                classified_row = row.to_dict()
                classified_row["root_cause"] = category
                classified_rows.append(classified_row)
                progress.progress(index / len(low_rating_rows))

            progress.empty()
            st.session_state["root_cause_rows"] = pd.DataFrame(classified_rows)
            st.success(f"Analyzed {len(classified_rows)} low-rating comments.")

root_cause_rows = st.session_state.get("root_cause_rows")

if isinstance(root_cause_rows, pd.DataFrame) and not root_cause_rows.empty:
    root_counts = (
        root_cause_rows.groupby("root_cause", as_index=False)
        .size()
        .rename(columns={"size": "count"})
        .sort_values("count", ascending=False)
    )

    root_chart_col, root_table_col = st.columns([1, 1])
    with root_chart_col:
        fig_root = px.pie(
            root_counts,
            names="root_cause",
            values="count",
            title="Low-Rating Root Causes",
            hole=0.35,
        )
        st.plotly_chart(fig_root, use_container_width=True)

    with root_table_col:
        st.subheader("Root Cause Counts")
        st.dataframe(root_counts, use_container_width=True, hide_index=True)
else:
    st.info("Run the analysis to classify low-rating customer comments.")

st.divider()

# ---------- Improvement suggestions ----------
st.header("AI-Generated Restaurant Improvements")

if st.button("Generate Improvement Report"):
    if not groq_service.get_groq_api_key():
        st.error("Add GROQ_API_KEY to .env or Streamlit secrets before generating suggestions.")
    elif not isinstance(st.session_state.get("root_cause_rows"), pd.DataFrame):
        st.warning("Run the root-cause analysis first so suggestions are based on identified problems.")
    elif st.session_state["root_cause_rows"].empty:
        st.warning("No low-rating comments were available for root-cause analysis.")
    else:
        root_cause_rows = st.session_state["root_cause_rows"]
        improvement_results = {}
        progress = st.progress(0, text="Creating restaurant improvement reports...")

        restaurant_cuisines = (
            df.groupby("restaurant", as_index=False)["cuisine"]
            .agg(lambda values: values.dropna().mode().iloc[0] if not values.dropna().mode().empty else "Unknown")
        )

        for index, (_, restaurant_row) in enumerate(restaurant_summary.iterrows(), start=1):
            restaurant = str(restaurant_row["restaurant"])
            cuisine_match = restaurant_cuisines[restaurant_cuisines["restaurant"] == restaurant]
            cuisine = str(cuisine_match.iloc[0]["cuisine"]) if not cuisine_match.empty else "Unknown"

            restaurant_root_rows = root_cause_rows[root_cause_rows["restaurant"] == restaurant]
            root_causes = "No identified problems"
            if not restaurant_root_rows.empty:
                root_causes = ", ".join(
                    restaurant_root_rows["root_cause"]
                    .value_counts()
                    .index.tolist()
                )

            try:
                suggestions = groq_service.generate_improvement_suggestions(
                    restaurant=restaurant,
                    cuisine=cuisine,
                    average_food_rating=float(restaurant_row["average_food_rating"]),
                    average_delivery_rating=float(restaurant_row["average_delivery_rating"]),
                    root_causes=root_causes,
                )
                improvement_results[restaurant] = suggestions
            except Exception as exc:
                improvement_results[restaurant] = f"Unable to generate suggestions: {exc}"

            progress.progress(index / len(restaurant_summary))

        progress.empty()
        st.session_state["improvements"] = improvement_results
        st.success("Improvement reports generated.")

improvements = st.session_state.get("improvements")
if isinstance(improvements, dict) and improvements:
    for restaurant, report in improvements.items():
        with st.expander(restaurant, expanded=False):
            st.markdown(report)
else:
    st.info("Generate the report after completing root-cause analysis.")

st.divider()

# ---------- Negative reviews and replies ----------
st.header("Negative Customer Reviews")
negative_reviews = find_negative_reviews(df, 5)

if negative_reviews.empty:
    st.info("No customer comments are available.")
else:
    st.dataframe(
        negative_reviews[[
            "order_id",
            "restaurant",
            "food_rating",
            "delivery_rating",
            "delivery_minutes",
            "comment",
        ]],
        use_container_width=True,
        hide_index=True,
    )

    if st.button("Generate Polite Customer Replies"):
        if not groq_service.get_groq_api_key():
            st.error("Add GROQ_API_KEY to .env or Streamlit secrets before generating replies.")
        else:
            replies = []
            progress = st.progress(0, text="Writing customer replies...")
            for index, (_, row) in enumerate(negative_reviews.iterrows(), start=1):
                rating_summary = (
                    f"Food {row['food_rating']}/5, Delivery {row['delivery_rating']}/5"
                )
                try:
                    reply = groq_service.generate_customer_reply(
                        restaurant=str(row["restaurant"]),
                        rating_summary=rating_summary,
                        comment=str(row["comment"]),
                    )
                except Exception as exc:
                    reply = f"Unable to generate reply: {exc}"

                replies.append(
                    {
                        "Order": row["order_id"],
                        "Restaurant": row["restaurant"],
                        "Original Comment": row["comment"],
                        "Suggested Reply": reply,
                    }
                )
                progress.progress(index / len(negative_reviews))

            progress.empty()
            st.session_state["customer_replies"] = replies
            st.success("Customer replies generated.")

customer_replies = st.session_state.get("customer_replies")
if customer_replies:
    st.subheader("Suggested Replies")
    for item in customer_replies:
        with st.container(border=True):
            st.markdown(f"**Order:** {item['Order']} — **{item['Restaurant']}**")
            st.write(item["Original Comment"])
            st.write(f"**Reply:** {item['Suggested Reply']}")
