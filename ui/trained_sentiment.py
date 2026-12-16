"""Cached SQL model synchronization; never silently substitute a lexicon."""
import streamlit as st

from src.modeling.review_runtime import apply_bamibert_overall, classify_reviews
from src.modeling.sentiment_runtime import load_shared_runtime_paths

__all__ = ['apply_bamibert_overall', 'classify_reviews', 'shared_sentiment_paths']


@st.cache_resource(ttl=15, show_spinner=False)
def shared_sentiment_paths(root: str, server: str, database: str):
    return load_shared_runtime_paths(root, server=server, database=database)
