"""Kiểm tra BamiBERT trên CPU bằng một câu tiếng Việt, không truy cập SQL."""

import argparse
import hashlib
import os
from pathlib import Path


MODEL_DIR = Path(__file__).resolve().parents[1] / "models" / "bamibert"
MODEL_ID = "Qualcomm-AI-Research/BamiBERT"
REVISION = "57bc1340debbe4e348ec549047a763caebe4a977"
WEIGHTS_SHA256 = "c8c8abe5914f2543bd6a65019b685dacf25ad39da5f01b680b082876e1947627"
FILES = ("config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json")
SAMPLE = "Pin tốt, nhưng camera không đẹp."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Tải bản đã chọn từ Hugging Face trước khi kiểm tra.")
    args = parser.parse_args()

    if args.download:
        os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "90")
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
        from huggingface_hub import snapshot_download

        snapshot_download(
            MODEL_ID, revision=REVISION, local_dir=MODEL_DIR, token=False,
            allow_patterns=[*FILES, "README.md"], max_workers=3,
        )
    else:
        os.environ["HF_HUB_OFFLINE"] = "1"

    missing = [name for name in FILES if not (MODEL_DIR / name).is_file()]
    if missing:
        raise SystemExit(f"Thiếu {', '.join(missing)}. Chạy lại với --download.")
    with (MODEL_DIR / "model.safetensors").open("rb") as weights:
        if hashlib.file_digest(weights, "sha256").hexdigest() != WEIGHTS_SHA256:
            raise SystemExit("Sai SHA-256 của model.safetensors. Kiểm tra lại tệp trước khi sử dụng.")

    import torch
    from transformers import AutoModel, AutoTokenizer, logging

    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True)
    # Chỉ lấy encoder. Các trọng số lm_head của tác vụ dự đoán từ bị che không dùng ở đây.
    logging.set_verbosity_error()
    encoder, info = AutoModel.from_pretrained(
        MODEL_DIR, local_files_only=True, use_safetensors=True,
        add_pooling_layer=False, output_loading_info=True,
    )
    extra = [key for key in info["unexpected_keys"] if not key.startswith("lm_head.")]
    if extra or info["missing_keys"] or info["mismatched_keys"] or info["error_msgs"]:
        raise SystemExit(f"Không nạp được đầy đủ encoder BamiBERT. {info}")

    encoder.eval()
    batch = tokenizer([SAMPLE], return_tensors="pt", truncation=True, max_length=256)
    with torch.inference_mode():
        hidden = encoder(**batch).last_hidden_state
    if tuple(hidden.shape) != (1, 11, 768) or not torch.isfinite(hidden).all():
        raise SystemExit(f"Đầu ra BamiBERT không hợp lệ. Kích thước {list(hidden.shape)}.")
    print(f"OK | {MODEL_ID} | {hidden.device} | SHA-256 OK | last_hidden_state {list(hidden.shape)}")


if __name__ == "__main__":
    main()
