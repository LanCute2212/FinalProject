"""Build a post-audit, blinded acceptance set without changing shared splits."""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
import os
import re
import tempfile
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.reserve_sentiment_holdout import reserve_reviews
from src.modeling.sentiment_holdout import blocked_holdout_rows

PRIORITY_DIR = ROOT / "docs/full-check/2026-12-13-customer-audit/priority-1-adjudication"
QUEUE_MANIFEST = PRIORITY_DIR / "manifest.json"
DEFAULT_REVIEWS = ROOT / "data/processed/reviews_processed.csv"
DEFAULT_TRAINING = ROOT / "data/processed/training_data.csv"
DEFAULT_REFERENCE = ROOT / "data/processed/manual_labels_test.csv"
DEFAULT_OUTPUT = PRIORITY_DIR / "acceptance_test_20261214.csv"
AUDIT_MASTER = PRIORITY_DIR / "batch_001_adjudicated.csv"
AUDIT_CROSSWALK = PRIORITY_DIR / "case_crosswalk.csv"
MIN_CREATED_AT = date(2026, 12, 14)
LOCAL = timezone(timedelta(hours=7))
AUDIT_SNAPSHOT = PRIORITY_DIR.parent / 'runtime_snapshot.csv'
DIAGNOSTIC = PRIORITY_DIR.parent / 'priority-1-regression/evaluation'


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_csv(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(f"Thiếu tệp nguồn: {path}")
    return pd.read_csv(
        path, encoding="utf-8-sig", low_memory=False, keep_default_na=False,
        dtype={"platform": "string", "product_id": "string", "review_id": "string"},
    )


def local_times(series):
    def convert(value):
        raw = str(value).strip()
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?', raw):
            return pd.NaT
        try:
            ts = datetime.fromisoformat(raw.replace('Z', '+00:00'))
            return ts.astimezone(LOCAL) if ts.tzinfo else ts.replace(tzinfo=LOCAL)
        except (ValueError, OverflowError):
            return pd.NaT
    return pd.to_datetime(series.map(convert), errors='coerce', utc=True).dt.tz_convert(LOCAL)


def reviews_on_or_after(reviews: pd.DataFrame, cutoff: date = MIN_CREATED_AT) -> pd.DataFrame:
    if cutoff < MIN_CREATED_AT:
        raise ValueError('Không hạ cutoff xuống trước ngày 14/12/2026.')
    if "created_at" not in reviews.columns:
        raise ValueError("Nguồn review thiếu cột created_at nên không thể xác minh ngày sau audit.")
    created = local_times(reviews['created_at'])
    eligible = created.ge(pd.Timestamp(cutoff, tz=LOCAL))
    return reviews.loc[eligible].copy()


def verify_collection(reviews, cutoff, now=None):
    """Require distinct publication and collection evidence before file export."""
    now = now or datetime.now(LOCAL)
    candidates = reviews_on_or_after(reviews, cutoff)
    if candidates.empty:
        latest = local_times(reviews['created_at']).max()
        raise ValueError(f'Không có review created_at từ {cutoff.isoformat()}. Mới nhất {latest}.')
    names = [k for k in ('collected_at', 'crawled_at', 'collected_at_utc', 'crawled_at_utc') if k in candidates]
    if not names:
        raise ValueError('Thiếu collected_at hoặc crawled_at để xác minh ngày thu thập.')
    posted = local_times(candidates['created_at'])
    ok = pd.Series(True, index=candidates.index)
    for name in names:
        raw = candidates[name].astype('string').str.strip()
        if name.endswith('_utc'):
            raw = raw.where(raw.str.contains(r'(?:Z|[+-]\d{2}:?\d{2})$', na=False), raw + 'Z')
        times = local_times(raw.where(raw.str.len() > 10))
        ok &= times.ge(posted) & times.le(now)
        if name == names[0]:
            collected = times
    # Tiki crawler historically substituted datetime.now() for missing publication dates.
    def original_time(raw):
        try:
            value = json.loads(raw).get('created_at')
            if isinstance(value, (int, float)):
                return datetime.fromtimestamp(value, LOCAL).replace(microsecond=0).isoformat()
            return str(value)
        except (ValueError, TypeError, AttributeError, OSError, OverflowError):
            return ''
    tiki = candidates['platform'].astype(str).str.strip().str.casefold().eq('tiki')
    if tiki.any():
        payload = candidates.get('raw_payload', pd.Series('', index=candidates.index))
        original = local_times(payload.map(original_time))
        ok &= ~tiki | (original.notna() & original.dt.floor('s').eq(posted.dt.floor('s')))
    candidates['collected_at'] = collected.map(lambda ts: ts.isoformat())
    if not ok.any():
        raise ValueError('Không xác minh được thời gian đăng và thu thập. Với Tiki, cần raw_payload.created_at gốc.')
    return candidates.loc[ok].copy()


def _active_split_files() -> tuple[Path, Path]:
    manifest = json.loads(QUEUE_MANIFEST.read_text(encoding="utf-8"))
    bundle_dir = ROOT / manifest["active_bundle_dir"]
    return bundle_dir / "training_data.csv", bundle_dir / "test_data.csv"


def _combined_exposure(*frames: pd.DataFrame) -> pd.DataFrame:
    available = [frame for frame in frames if frame is not None and not frame.empty]
    return pd.concat(available, ignore_index=True, sort=False) if available else pd.DataFrame()


def audit_pilot_reference(master: pd.DataFrame, crosswalk: pd.DataFrame) -> pd.DataFrame:
    """Build ID/text blockers for pilot examples without blocking whole products."""
    joined = crosswalk.merge(master[["case_uid", "text"]], on="case_uid", how="inner", validate="one_to_one")
    if len(joined) != len(master):
        raise ValueError('Thiếu liên kết pilot trong crosswalk.')
    rows = []
    for row in joined.itertuples(index=False):
        review_ids = [value.strip() for value in str(row.source_review_ids).split(" | ") if value.strip()]
        for review_id in review_ids:
            rows.append({
                "platform": str(row.source_platform).strip().casefold(),
                "review_id": review_id,
                "text": row.text,
            })
    return pd.DataFrame(rows, columns=["platform", "review_id", "text"])


def _selected_dates(selected: pd.DataFrame, eligible: pd.DataFrame) -> list[dict[str, str]]:
    source = eligible.copy()
    source["platform"] = source["platform"].fillna("").astype(str).str.strip().str.casefold()
    source["review_id"] = source["review_id"].fillna("").astype(str).str.strip()
    if source.duplicated(['platform', 'review_id']).any():
        raise ValueError('Trùng định danh review trong nguồn sau cutoff.')
    source['created_at'] = local_times(source['created_at']).map(lambda ts: ts.isoformat())
    collection = dict(zip(zip(source.platform, source.review_id), source.get('collected_at', [])))
    by_key = {(row.platform, row.review_id): row.created_at for row in source.itertuples(index=False)}
    rows = []
    for row in selected.itertuples(index=False):
        key = (str(row.platform).strip().casefold(), str(row.review_id).strip())
        if key not in by_key or not by_key[key]:
            raise ValueError(f"Không truy nguyên được created_at cho review {key}.")
        rows.append({"platform": key[0], "review_id": key[1], "created_at": by_key[key]})
        if key in collection:
            rows[-1]['collected_at'] = collection[key]
    return rows


def build_acceptance_test(
    reviews: pd.DataFrame, training: pd.DataFrame, references: pd.DataFrame, *,
    count: int = 300, seed: int = 20261214, cutoff: date = MIN_CREATED_AT,
    audit_reference: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, list[dict[str, str]]]:
    eligible = reviews_on_or_after(reviews, cutoff)
    if eligible.empty:
        latest = local_times(reviews['created_at']).max()
        latest_text = latest.isoformat() if pd.notna(latest) else "không xác định"
        raise ValueError(
            f"Không có review created_at từ {cutoff.isoformat()} trở đi. Ngày mới nhất trong nguồn: {latest_text}."
        )

    all_references = _combined_exposure(references, audit_reference if audit_reference is not None else pd.DataFrame())
    exposed = _combined_exposure(training, all_references)
    selected = reserve_reviews(eligible, exposed, all_references, count=count, seed=seed)
    selected_dates = _selected_dates(selected, eligible)
    if any(pd.Timestamp(item["created_at"]).date() < cutoff for item in selected_dates):
        raise ValueError("Có mẫu được chọn trước ngày cutoff. Từ chối tạo acceptance test.")
    if selected["annotation_status"].fillna("").astype(str).ne("pending").any():
        raise ValueError("Acceptance test phải được tạo ở trạng thái pending.")
    if selected[["sentiment_manual", "sentiment_source", "labelled_at"]].fillna("").astype(str).apply(
        lambda column: column.str.strip().ne("").any()
    ).any():
        raise ValueError("Đầu ra acceptance test có nhãn hoặc metadata gán nhãn.")
    blocked = blocked_holdout_rows(selected, exposed, match_products=True)
    if blocked.any():
        raise ValueError(f"Acceptance test còn {int(blocked.sum())} mẫu trùng tập tham chiếu.")
    return selected, selected_dates


def export_files(payloads):
    """Stage on the same volume. Publish CSV last, roll back only our own links."""
    parent = next(iter(payloads)).parent
    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        staged = {}
        for dest, content in payloads.items():
            src = Path(temp) / dest.name
            src.write_bytes(content)
            if src.read_bytes() != content:
                raise OSError(f'Lỗi ghi tệp {dest}')
            staged[dest] = src
        published = []
        try:
            for dest, src in staged.items():
                os.link(src, dest)
                published.append(dest)
        except BaseException:
            for dest in reversed(published):
                if dest.exists() and dest.samefile(staged[dest]):
                    dest.unlink()
            raise


def prior_examples():
    snapshot = json.loads((AUDIT_SNAPSHOT.parent / 'snapshot_manifest.json').read_text('utf8'))
    if sha256(AUDIT_SNAPSHOT) != snapshot['snapshot_sha256']:
        raise ValueError('Snapshot audit đã đổi.')
    audit = pd.read_csv(AUDIT_SNAPSHOT, dtype=str, keep_default_na=False, usecols=[
        'platform', 'review_id', 'comment_text_raw', 'comment_text_clean', 'comment_text_segmented'])
    approved = json.loads((DIAGNOSTIC / 'review_decision.json').read_text('utf8'))['sha256']
    for name in ('proposals.csv', 'baseline.csv'):
        if sha256(DIAGNOSTIC / name) != approved[name]:
            raise ValueError(f'Tệp đã duyệt thay đổi: {name}')
    proposals = read_csv(DIAGNOSTIC / 'proposals.csv')[['sample_id', 'text']]
    prepared = read_csv(DIAGNOSTIC / 'baseline.csv')[['sample_id', 'comment_text_clean', 'comment_text_segmented']]
    if set(proposals.sample_id) != set(prepared.sample_id):
        raise ValueError('Thiếu mẫu đối chiếu trong bộ kiểm tra P1.')
    return _combined_exposure(audit, proposals.merge(prepared, on='sample_id', validate='one_to_one'))


def main() -> int:
    parser = argparse.ArgumentParser(description="Tạo acceptance test mù từ review sau audit, không ghi SQL/train/test.")
    parser.add_argument("--reviews", type=Path, default=DEFAULT_REVIEWS)
    parser.add_argument("--training", type=Path, default=DEFAULT_TRAINING)
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--count", type=int, default=300)
    parser.add_argument("--seed", type=int, default=20261214)
    parser.add_argument("--cutoff", type=date.fromisoformat, default=MIN_CREATED_AT)
    args = parser.parse_args()

    try:
        if args.output.suffix.casefold() != '.csv':
            raise ValueError('Đường dẫn đầu ra phải kết thúc bằng .csv')
        manifest_path = args.output.with_name(args.output.stem + "_manifest.json")
        check_path = args.output.with_name(args.output.stem + "_check.json")
        if any(path.exists() for path in (args.output, manifest_path, check_path)):
            raise FileExistsError("Đã có artifact acceptance test. Không ghi đè; hãy dùng tên output mới.")

        original = read_csv(args.reviews)
        reviews = verify_collection(original, args.cutoff)
        training = read_csv(args.training)
        reference = read_csv(args.reference)
        active_train_path, active_test_path = _active_split_files()
        active_train = read_csv(active_train_path)
        active_test = read_csv(active_test_path)
        exposures = _combined_exposure(training, reference, active_train, active_test)
        audit_master = read_csv(AUDIT_MASTER)
        audit_crosswalk = read_csv(AUDIT_CROSSWALK)
        audit_reference = _combined_exposure(audit_pilot_reference(audit_master, audit_crosswalk), prior_examples())
        selected, selected_dates = build_acceptance_test(
            reviews, exposures, exposures, count=args.count, seed=args.seed, cutoff=args.cutoff,
            audit_reference=audit_reference,
        )

        csv_data = selected.to_csv(index=False, lineterminator='\r\n').encode('utf-8-sig')
        csv_hash = hashlib.sha256(csv_data).hexdigest()
        check = {
            "status": "passed",
            "cutoff_inclusive": args.cutoff.isoformat(),
            "rows": len(selected),
            "products": int(selected[["platform", "product_id"]].drop_duplicates().shape[0]),
            "all_pending": bool(selected["annotation_status"].eq("pending").all()),
            "labels_blank": bool(selected[["sentiment_manual", "sentiment_source", "labelled_at"]].fillna("").eq("").all().all()),
            "overlap_with_exposure_by_id_product_text": int(blocked_holdout_rows(
                selected, _combined_exposure(exposures, audit_reference), match_products=True,
            ).sum()),
            "post_cutoff_dates": bool(all(pd.Timestamp(item["created_at"]).date() >= args.cutoff for item in selected_dates)),
            "verified_collection": all('collected_at' in row for row in selected_dates),
            "output_sha256": csv_hash,
        }
        manifest = {
            "created_at_local_date": datetime.now(LOCAL).date().isoformat(),
            "timezone": "UTC+07:00",
            "status": "blinded_pending",
            "purpose": "Independent post-audit acceptance test. Do not train on it or inspect predictions before labels are locked.",
            "cutoff_inclusive": args.cutoff.isoformat(),
            "count": args.count,
            "seed": args.seed,
            "source_reviews": str(args.reviews.relative_to(ROOT)) if args.reviews.is_relative_to(ROOT) else str(args.reviews),
            "source_reviews_sha256": sha256(args.reviews),
            "source_rows_at_or_after_cutoff": len(reviews_on_or_after(original, args.cutoff)),
            "verified_collection_rows": len(reviews),
            "audit_sha256": sha256(AUDIT_SNAPSHOT),
            "diagnostic_sha256": sha256(DIAGNOSTIC / 'proposals.csv'),
            "prepared_sha256": sha256(DIAGNOSTIC / 'baseline.csv'),
            "selected_created_at_by_review": selected_dates,
            "training_sha256": sha256(args.training),
            "reference_sha256": sha256(args.reference),
            "active_training_sha256": sha256(active_train_path),
            "active_test_sha256": sha256(active_test_path),
            "adjudication_pilot_master_sha256": sha256(AUDIT_MASTER),
            "adjudication_crosswalk_sha256": sha256(AUDIT_CROSSWALK),
            "output": args.output.name,
            "output_sha256": csv_hash,
            "check": check,
        }
        export_files({manifest_path: (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode(),
                      check_path: (json.dumps(check, ensure_ascii=False, indent=2) + '\n').encode(),
                      args.output: csv_data})
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))

    print(f"Đã tạo {len(selected)} mẫu acceptance test mù tại {args.output}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
