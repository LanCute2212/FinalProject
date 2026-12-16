"""Product metadata for collection and reporting. Never infer it from a review."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
import unicodedata

import pandas as pd


UNKNOWN_CATEGORY = "Chưa phân loại"
UNKNOWN_PRODUCT = "Sản phẩm chưa có tên"


def clean_label(value) -> str:
    if value is None or pd.isna(value):
        return ""
    return " ".join(unicodedata.normalize("NFC", str(value)).split())


@lru_cache(maxsize=4096)
def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
                   if not unicodedata.combining(c))


def _same_label(left: str, right: str) -> bool:
    # Only compare accentless spellings with accented ones. Do not conflate
    # two distinct Vietnamese words merely because their ASCII forms match.
    return (left.casefold() == right.casefold() or
            ((left.isascii() or right.isascii()) and _fold(left) == _fold(right)))


def category_leaf(category, *titles) -> str:
    """Keep the most specific category. Remove only whole product crumbs."""
    parts = [clean_label(p) for p in clean_label(category).split(">") if p.strip()]
    names = [title for name in titles if (title := clean_label(name))]
    while parts:
        for title in names:
            size = title.count(">") + 1
            if len(parts) >= size and _same_label(" > ".join(parts[-size:]),
                                                  " > ".join(clean_label(p) for p in title.split(">"))):
                del parts[-size:]
                break
        else:
            break
    if not parts or _fold(parts[-1]) in {"trang chu", "tiki", "tiki.vn", "chua phan loai", "unknown"}:
        return UNKNOWN_CATEGORY
    return parts[-1]


def tiki_category(data: dict) -> str:
    """A typed product crumb can carry an old or shortened title."""
    breadcrumbs = data.get("breadcrumbs")
    names = [clean_label(item.get("name")) for item in breadcrumbs
             if isinstance(item, dict) and str(item.get("type", "")).casefold() != "product"
             and isinstance(item.get("name"), str)] if isinstance(breadcrumbs, list) else []
    direct = data.get("categories")
    direct = direct.get("name") if isinstance(direct, dict) else None
    title = data.get("name")
    leaf = category_leaf(" > ".join(names), title)
    fallback = category_leaf(direct, title) if isinstance(direct, str) else UNKNOWN_CATEGORY
    return fallback if leaf == UNKNOWN_CATEGORY else leaf


def _preferred(values, missing):
    counts = Counter(v for v in values if v and v != missing)
    if not counts:
        return missing
    return min(counts, key=lambda v: (-counts[v], v.isascii(), v.isupper(), v.casefold(), v))


def _usable_name(value, pid):
    name = clean_label(value)
    if name == UNKNOWN_PRODUCT or (pid and name.casefold() == f"sản phẩm {pid}".casefold()):
        return ""
    return name


def _category_spellings(labels):
    """Prefer a single accented spelling only when its ASCII form is unambiguous."""
    variants = defaultdict(list)
    for label in labels:
        variants[label.casefold()].append(label)
    preferred = {k: _preferred(v, UNKNOWN_CATEGORY) for k, v in variants.items()}
    accented = defaultdict(set)
    for label in preferred.values():
        if not label.isascii():
            accented[_fold(label)].add(label)
    for key, label in preferred.items():
        matches = accented[_fold(label)]
        if label.isascii() and len(matches) == 1:
            preferred[key] = next(iter(matches))
    return preferred


def report_products(frame: pd.DataFrame, catalog: pd.DataFrame | None = None) -> pd.DataFrame:
    """Resolve metadata once over the full population, before any date or text filter.

    Product master wins over historical review metadata. Without a master row
    choose a stable nonempty mode. Never group unrelated rows by an empty ID.
    """
    result = frame.copy()
    if result.empty:
        return result
    if "platform" in result:
        result["platform"] = result["platform"].astype("string").fillna("").str.strip().str.casefold()
    fields = ["platform", "product_id", "product_name", "category"]
    master = {}
    if catalog is not None:
        for platform, pid, name, category in catalog.reindex(columns=fields).itertuples(index=False, name=None):
            key = clean_label(platform).casefold(), clean_label(pid)
            if all(key):
                master[key] = _usable_name(name, key[1]), clean_label(category)
    # Work on distinct metadata tuples with frequencies. A long review list
    # generally has only a few dozen distinct combinations.
    metadata = result.reindex(columns=fields).astype(object).fillna("")
    identities = []
    groups = defaultdict(Counter)
    for row in metadata.itertuples(index=False, name=None):
        platform, pid, name, category = row
        key = (platform, str(pid).strip()) if platform and str(pid).strip() else (platform, "", name, category)
        groups[key][name, category] += 1
        identities.append(key)
    resolved = {}
    for key, variants in groups.items():
        name, category = master.get(key, ("", ""))
        if not name:
            names = {raw: _usable_name(raw, key[1]) for raw, _ in variants}
            name = _preferred((names[raw] for raw, _ in variants.elements()), UNKNOWN_PRODUCT)
        leaf = category_leaf(category, name)
        if leaf == UNKNOWN_CATEGORY:
            leaves = {(raw, cat): category_leaf(cat, raw, name) for raw, cat in variants}
            leaf = _preferred((leaves[pair] for pair in variants.elements()), UNKNOWN_CATEGORY)
        resolved[key] = name, leaf
    spellings = _category_spellings(leaf for _, leaf in resolved.values())
    result["product_name"] = [resolved[key][0] for key in identities]
    result["category"] = [spellings[resolved[key][1].casefold()] for key in identities]
    return result
