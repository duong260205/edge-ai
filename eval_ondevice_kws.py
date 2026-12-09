#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Đo kiểm toàn diện độ chính xác (900 mẫu tập test trong dataset_9000.npz) và độ trễ
trực tiếp trên chip thật ESP32-S3 qua Wi-Fi HTTP (`POST /eval_kws`).

Cách dùng:
    python eval_ondevice_kws.py --url http://192.168.4.1
    # hoặc IP Router ESP32-S3 in ra qua serial monitor, ví dụ:
    python eval_ondevice_kws.py --url http://192.168.1.50
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import requests
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from run_comia2025_benchmark import CLASSES, paper_features

ROOT = Path(__file__).resolve().parent
DATA_NPZ = ROOT / "benchmark_comia2025_isolated" / "dataset_9000.npz"
METRICS_JSON = ROOT / "benchmark_comia2025_isolated" / "metrics.json"
OUT_JSON = ROOT / "benchmark_comia2025_isolated" / "ondevice_eval_900_results.json"
CACHE_JSON = ROOT / "benchmark_comia2025_isolated" / "ondevice_eval_900_cache.jsonl"


def evaluate_predictions(y_true: np.ndarray, probabilities: np.ndarray) -> dict:
    predicted = np.argmax(probabilities, axis=1)
    scores = np.asarray(probabilities, dtype=np.float64)
    scores = scores - np.min(scores, axis=1, keepdims=True)
    denom = np.sum(scores, axis=1, keepdims=True)
    scores = np.divide(scores, denom, out=np.full_like(scores, 1.0 / scores.shape[1]), where=denom > 0)
    auc = roc_auc_score(y_true, scores, multi_class="ovr", labels=np.arange(len(CLASSES)))
    return {
        "correct": int(np.sum(predicted == y_true)),
        "total": int(len(y_true)),
        "accuracy": float(accuracy_score(y_true, predicted) * 100.0),
        "precision": float(precision_score(y_true, predicted, average="macro", zero_division=0) * 100.0),
        "recall": float(recall_score(y_true, predicted, average="macro", zero_division=0) * 100.0),
        "f1": float(f1_score(y_true, predicted, average="macro", zero_division=0) * 100.0),
        "auc": float(auc * 100.0),
        "confusion_matrix": confusion_matrix(y_true, predicted, labels=np.arange(len(CLASSES))).tolist(),
        "predicted": predicted,
    }


def post_sample(session: requests.Session, url: str, payload: bytes, retries: int = 3) -> dict:
    last_err = None
    for attempt in range(retries):
        try:
            r = session.post(
                url,
                data=payload,
                headers={"Content-Type": "application/octet-stream"},
                timeout=10.0,
            )
            r.raise_for_status()
            data = r.json()
            if not data.get("ok"):
                raise RuntimeError(data.get("error", "Unknown device error"))
            return data
        except Exception as exc:
            last_err = exc
            time.sleep(0.2 * (attempt + 1))
    raise RuntimeError(f"Failed after {retries} retries: {last_err}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url",
        required=True,
        help="Base URL cua ESP32-S3, vi du http://192.168.4.1 hoac http://192.168.1.42",
    )
    parser.add_argument("--limit", type=int, default=900, help="So mau test gui (mac dinh du 900).")
    parser.add_argument("--resume", action="store_true", help="Doc tiep cache .jsonl neu bi ngat giua chung.")
    args = parser.parse_args()

    base_url = args.url.rstrip("/")
    saved = np.load(DATA_NPZ)
    test_idx = saved["test"][: args.limit]
    x_raw = saved["audio"][test_idx]
    y_true = saved["labels"][test_idx]

    # Chuyen sang int16_t dung chuan INMP441
    x_i16 = np.clip(np.round(x_raw * 32767.0), -32768, 32767).astype("<i2")

    # Khoi phuc cache neu --resume
    cached: dict[int, dict] = {}
    if args.resume and CACHE_JSON.exists():
        for line in CACHE_JSON.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            cached[int(item["idx"])] = item
        print(f"[RESUME] Da nap {len(cached)} mau tu cache.")
    elif CACHE_JSON.exists():
        CACHE_JSON.unlink()

    session = requests.Session()

    # Kiem tra ket noi nhanh (/status)
    try:
        st = session.get(f"{base_url}/status", timeout=5.0)
        print(f"[CONN] GET {base_url}/status -> HTTP {st.status_code}")
    except Exception as exc:
        raise SystemExit(f"[ERR] Khong ket noi duoc toi {base_url}/status: {exc}")

    results_list: list[dict] = []
    feat_diffs: list[float] = []
    t_start = time.perf_counter()

    with CACHE_JSON.open("a", encoding="utf-8") as cache_f:
        for i in range(len(test_idx)):
            if i in cached:
                results_list.append(cached[i])
                continue

            debug_q = "?debug_feat=1" if i < 5 else ""
            payload = x_i16[i].tobytes()
            resp = post_sample(session, f"{base_url}/eval_kws{debug_q}", payload)

            if i < 5 and "feat_first20" in resp:
                peak_i16 = float(np.max(np.abs(x_i16[i])))
                norm_w = x_i16[i].astype(np.float32) / (peak_i16 if peak_i16 > 0 else 1.0)
                py_feat0 = paper_features(norm_w)[0]
                esp_feat0 = np.asarray(resp["feat_first20"], dtype=np.float32)
                max_diff = float(np.max(np.abs(py_feat0 - esp_feat0)))
                feat_diffs.append(max_diff)

            rec = {
                "idx": i,
                "true": int(y_true[i]),
                "pred": int(resp["pred"]),
                "probs": resp["probs"],
                "int8_raw": resp["int8_raw"],
                "dsp_us": int(resp["dsp_us"]),
                "infer_us": int(resp["infer_us"]),
                "model_bytes": int(resp["model_bytes"]),
                "arena_used_bytes": int(resp["arena_used_bytes"]),
            }
            results_list.append(rec)
            cache_f.write(json.dumps(rec) + "\n")

            done = i + 1
            if done % 50 == 0 or done == len(test_idx):
                elapsed = time.perf_counter() - t_start
                acc_so_far = np.mean([r["pred"] == r["true"] for r in results_list]) * 100.0
                avg_dsp = np.mean([r["dsp_us"] for r in results_list]) / 1000.0
                avg_inf = np.mean([r["infer_us"] for r in results_list]) / 1000.0
                rate = done / max(elapsed, 1e-6)
                eta = (len(test_idx) - done) / max(rate, 1e-6)
                print(
                    f"[{done:3d}/{len(test_idx)}] acc={acc_so_far:6.2f}% | "
                    f"dsp={avg_dsp:.3f} ms | inf={avg_inf:.3f} ms | ETA={eta:.1f}s",
                    flush=True,
                )

    # Giai phong bo nho phien eval tren ESP32-S3
    try:
        session.get(f"{base_url}/eval_kws_reset", timeout=5.0)
    except Exception:
        pass

    probs_arr = np.asarray([r["probs"] for r in results_list], dtype=np.float64)
    eval_metrics = evaluate_predictions(y_true, probs_arr)

    dsp_ms_arr = np.asarray([r["dsp_us"] for r in results_list], dtype=np.float64) / 1000.0
    inf_ms_arr = np.asarray([r["infer_us"] for r in results_list], dtype=np.float64) / 1000.0
    tot_ms_arr = dsp_ms_arr + inf_ms_arr

    # Tham chieu Float32 PC de tinh Delta Acc (diem %)
    float_acc = None
    tflite_acc = None
    if METRICS_JSON.exists():
        m = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
        if "nhanh1_paper" in m:
            float_acc = float(m["nhanh1_paper"]["float"]["accuracy"])
            tflite_acc = float(m["nhanh1_paper"]["int8"]["accuracy"])

    delta_vs_float = (eval_metrics["accuracy"] - float_acc) if float_acc is not None else None
    delta_vs_tflite = (eval_metrics["accuracy"] - tflite_acc) if tflite_acc is not None else None

    mean_dsp = float(np.mean(dsp_ms_arr))
    mean_inf = float(np.mean(inf_ms_arr))
    mean_tot = float(np.mean(tot_ms_arr))

    summary = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "device_url": base_url,
        "num_samples": len(results_list),
        "classes": list(CLASSES),
        "model_bytes": int(results_list[0]["model_bytes"]),
        "arena_used_bytes": int(results_list[0]["arena_used_bytes"]),
        "dsp_feature_max_abs_diff_first5": float(max(feat_diffs)) if feat_diffs else None,
        "classification": {
            k: v for k, v in eval_metrics.items() if k != "predicted"
        },
        "delta_accuracy_vs_float32_pct": delta_vs_float,
        "delta_accuracy_vs_pc_tflite_int8_pct": delta_vs_tflite,
        "timing_ms": {
            "dsp_mean": mean_dsp,
            "dsp_std": float(np.std(dsp_ms_arr)),
            "dsp_pct_of_total": float(mean_dsp / mean_tot * 100.0),
            "infer_mean": mean_inf,
            "infer_std": float(np.std(inf_ms_arr)),
            "infer_pct_of_total": float(mean_inf / mean_tot * 100.0),
            "total_mean": mean_tot,
            "total_p95": float(np.percentile(tot_ms_arr, 95)),
            "cpu_load_pct_per_1s": float(mean_tot / 1000.0 * 100.0),
            "efficiency_eta_pct_per_ms": float(eval_metrics["accuracy"] / mean_tot),
        },
        "per_class_correct_of_150": {
            CLASSES[c]: int(eval_metrics["confusion_matrix"][c][c])
            for c in range(len(CLASSES))
        },
    }

    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n================ KET QUA DO THUC TE TREN ESP32-S3 ================")
    print(f"So mau kiem thu : {summary['num_samples']}")
    print(f"DSP max|diff|   : {summary['dsp_feature_max_abs_diff_first5']}")
    print(f"Accuracy ESP32  : {eval_metrics['accuracy']:.2f}% ({eval_metrics['correct']}/{eval_metrics['total']})")
    print(f"Macro Precision : {eval_metrics['precision']:.2f}%")
    print(f"Macro Recall    : {eval_metrics['recall']:.2f}%")
    print(f"Macro F1-score  : {eval_metrics['f1']:.2f}%")
    print(f"Macro ROC-AUC   : {eval_metrics['auc']:.2f}%")
    if delta_vs_float is not None:
        print(f"Delta vs Float32: {delta_vs_float:+.2f} diem %")
    print(f"DSP trung binh  : {mean_dsp:.3f} ms ({summary['timing_ms']['dsp_pct_of_total']:.1f}%)")
    print(f"Infer trung binh: {mean_inf:.3f} ms ({summary['timing_ms']['infer_pct_of_total']:.1f}%)")
    print(f"Tong do tre     : {mean_tot:.3f} ms (CPU {summary['timing_ms']['cpu_load_pct_per_1s']:.2f}%, eta={summary['timing_ms']['efficiency_eta_pct_per_ms']:.2f} %/ms)")
    print(f"Model / Arena   : {summary['model_bytes']} B / {summary['arena_used_bytes']} B")
    print(f"Confusion Matrix:\n{np.array(eval_metrics['confusion_matrix'])}")
    print(f"Da luu ket qua  : {OUT_JSON}")


if __name__ == "__main__":
    main()
