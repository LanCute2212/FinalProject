"""Cached SQL model synchronization; never silently substitute a lexicon."""
import streamlit as st

from src.modeling.sentiment_runtime import apply_sentiment_model, load_shared_runtime_paths


@st.cache_resource(ttl=15, show_spinner=False)
def shared_sentiment_paths(root: str, server: str, database: str):
    return load_shared_runtime_paths(root, server=server, database=database)


def classify_reviews(frame, paths):
    return apply_sentiment_model(frame, paths)
