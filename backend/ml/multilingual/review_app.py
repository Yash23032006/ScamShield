
from pathlib import Path

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "datasets"

REVIEW_FILE = DATASET_DIR / "multilingual_human_review.csv"

VALID_LABELS = ["scam", "legitimate", "rejected"]

st.set_page_config(
    page_title="Multilingual Scam Dataset Review",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ Multilingual Scam Dataset Review")
st.caption("Human verification dashboard for the FT-02 Financial Scam Prevention Assistant")

if not REVIEW_FILE.exists():
    st.error(f"Review file not found: {REVIEW_FILE}")
    st.stop()


@st.cache_data
def load_data():
    return pd.read_csv(
        REVIEW_FILE,
        dtype=str,
        keep_default_na=False,
    )


def save_data(data):
    data.to_csv(REVIEW_FILE, index=False)
    st.cache_data.clear()


df = load_data()

required_columns = {
    "source_id",
    "message",
    "language",
    "source_label",
    "audit_action",
    "reviewer_label",
    "reviewer_status",
    "reviewer_notes",
}

missing = required_columns - set(df.columns)

if missing:
    st.error(f"Missing columns: {sorted(missing)}")
    st.stop()

if df["source_id"].duplicated().any():
    st.error("Duplicate source IDs detected. Resolve them before reviewing.")
    st.stop()

# Progress metrics
total = len(df)
pending = (df["reviewer_status"] == "pending").sum()
approved = (df["reviewer_status"] == "approved").sum()
rejected = (df["reviewer_status"] == "rejected").sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Messages", total)
col2.metric("Pending", pending)
col3.metric("Approved", approved)
col4.metric("Rejected", rejected)

st.divider()

# Filters
st.subheader("Find Messages")

filter_col1, filter_col2 = st.columns(2)

languages = ["All"] + sorted(df["language"].unique().tolist())

with filter_col1:
    selected_language = st.selectbox(
        "Filter by language",
        languages,
    )

with filter_col2:
    selected_status = st.selectbox(
        "Review status",
        ["pending", "approved", "rejected", "all"],
    )

filtered = df.copy()

if selected_language != "All":
    filtered = filtered[
        filtered["language"] == selected_language
    ]

if selected_status != "all":
    filtered = filtered[
        filtered["reviewer_status"] == selected_status
    ]

st.write(f"Messages matching filters: **{len(filtered)}**")

if filtered.empty:
    st.info("No messages match these filters.")
    st.stop()

# Select message
message_ids = filtered["source_id"].tolist()

selected_id = st.selectbox(
    "Select message",
    message_ids,
    format_func=lambda x: (
        f"{x} — "
        f"{filtered.loc[filtered['source_id'] == x, 'language'].iloc[0]}"
    ),
)

row_index = df.index[df["source_id"] == selected_id][0]
record = df.loc[row_index]

st.divider()
st.subheader("Message Details")

st.write(f"**Source ID:** {record['source_id']}")
st.write(f"**Language:** {record['language']}")
st.write(f"**Original source label:** {record['source_label']}")
st.write(f"**Audit action:** {record['audit_action']}")
st.write(f"**Current review status:** {record['reviewer_status']}")

st.markdown("### Original Message")

st.info(record["message"])

st.caption(
    "The source label is only a reference. "
    "Make your own independent decision."
)

# Review form
st.subheader("Human Review Decision")

current_label = record["reviewer_label"]

label_options = ["scam", "legitimate", "rejected"]

default_label = (
    current_label
    if current_label in label_options
    else "scam"
)

decision = st.radio(
    "Choose your decision",
    label_options,
    index=label_options.index(default_label),
    horizontal=True,
    format_func=lambda x: {
        "scam": "🚨 Scam",
        "legitimate": "✅ Legitimate",
        "rejected": "❌ Reject record",
    }[x],
)

notes = st.text_area(
    "Reviewer notes (required)",
    value=record["reviewer_notes"],
    placeholder="Explain why this message is scam, legitimate, or unsuitable for the dataset.",
)

reviewer_name = st.text_input(
    "Reviewer identifier",
    placeholder="Enter reviewer initials or ID",
)

st.warning(
    "Only approve a message after examining its complete meaning "
    "and language context. Do not rely only on keywords."
)

if st.button("Save Human Review", type="primary"):

    if not notes.strip():
        st.error("Reviewer notes are required.")
        st.stop()

    if not reviewer_name.strip():
        st.error("Reviewer identifier is required.")
        st.stop()

    updated = df.copy()

    if decision == "rejected":
        updated.at[row_index, "reviewer_label"] = ""
        updated.at[row_index, "reviewer_status"] = "rejected"
    else:
        updated.at[row_index, "reviewer_label"] = decision
        updated.at[row_index, "reviewer_status"] = "approved"

    updated.at[row_index, "reviewer_notes"] = (
        f"{reviewer_name.strip()}: {notes.strip()}"
    )

    try:
        save_data(updated)
        st.success("Human review saved successfully.")
        st.rerun()
    except OSError as exc:
        st.error(f"Could not save review: {exc}")

st.divider()

st.subheader("Language-wise Review Progress")

progress = (
    df.groupby(["language", "reviewer_status"])
    .size()
    .unstack(fill_value=0)
)

st.dataframe(progress, use_container_width=True)

st.caption(
    "Approved records are not automatically assigned to training splits "
    "or used to train the existing model."
)
