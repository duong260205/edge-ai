#!/usr/bin/env python3
"""Benchmark độc lập COMIA 2025: 6 lớp, ba pipeline DSP/CNN, cùng một split.

Script này chỉ ghi vào ``benchmark_comia2025_isolated`` và không đọc/ghi
``dataset`` của dự án. Cài đặt tối thiểu trên PC/Colab:
    pip install numpy scipy scikit-learn soundfile matplotlib tensorflow
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import tarfile
import time
import urllib.request
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
import tensorflow as tf
from scipy.fft import dct, rfft
from scipy.signal import resample_poly
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from tensorflow.keras import layers, models

SEED = 42
SAMPLE_RATE = 16_000
WINDOW = SAMPLE_RATE
CLASSES = ("backward", "forward", "left", "right", "stop", "noise")
CLASS_TO_ID = {name: i for i, name in enumerate(CLASSES)}
DATA_URL = "https://storage.googleapis.com/download.tensorflow.org/data/speech_commands_v0.02.tar.gz"
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "benchmark_comia2025_isolated"


def set_seeds() -> None:
    random.seed(SEED)
    np.random.seed(SEED)
    tf.random.set_seed(SEED)


def download_and_extract() -> Path:
    """Tải speech_commands_v0.02 vào thư mục riêng, có kiểm tra archive."""
    raw = OUT / "download"
    raw.mkdir(parents=True, exist_ok=True)
    archive = raw / "speech_commands_v0.02.tar.gz"
    if not archive.exists():
        print(f"[DATA] Downloading {DATA_URL}")
        urllib.request.urlretrieve(DATA_URL, archive)
    extracted = raw / "speech_commands_v0.02"
    extracted.mkdir(exist_ok=True)
    marker = extracted / ".complete"
    if not marker.exists():
        print("[DATA] Extracting archive...")
        with tarfile.open(archive, "r:gz") as tar:
            tar.extractall(extracted)
        marker.write_text("ok\n", encoding="utf-8")
    return extracted


def normalize_audio(audio: np.ndarray, sr: int) -> np.ndarray:
    """Resample 16 kHz, cắt/đệm đúng 1 giây và chuẩn hóa biên độ."""
    audio = np.asarray(audio, dtype=np.float32)
    if sr != SAMPLE_RATE:
        audio = resample_poly(audio, SAMPLE_RATE, sr).astype(np.float32)
    audio = audio[:WINDOW]
    if audio.size < WINDOW:
        audio = np.pad(audio, (0, WINDOW - audio.size))
    peak = float(np.max(np.abs(audio)))
    if peak > 0:
        audio = audio / peak
    return np.clip(audio, -1.0, 1.0).astype(np.float32)


def wav_files(directory: Path) -> List[Path]:
    return sorted(directory.glob("*.wav"))


def make_noise_samples(root: Path, count: int, rng: np.random.Generator) -> np.ndarray:
    """Cắt noise 1 giây từ background noise rồi cộng Gaussian noise nhẹ."""
    backgrounds = wav_files(root / "_background_noise_")
    if not backgrounds:
        raise FileNotFoundError("Không tìm thấy _background_noise_ trong archive.")
    result = np.empty((count, WINDOW), dtype=np.float32)
    for i in range(count):
        source = backgrounds[i % len(backgrounds)]
        audio, sr = sf.read(source, dtype="float32", always_2d=False)
        audio = np.asarray(audio)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        if sr != SAMPLE_RATE:
            audio = resample_poly(audio, SAMPLE_RATE, sr).astype(np.float32)
        start = int(rng.integers(0, max(1, len(audio) - WINDOW + 1)))
        segment = audio[start:start + WINDOW]
        if segment.size < WINDOW:
            segment = np.pad(segment, (0, WINDOW - segment.size))
        peak = np.max(np.abs(segment))
        if peak > 0:
            segment = segment / peak
        white = rng.normal(0.0, 0.015, WINDOW).astype(np.float32)
        mixed = segment * 0.85 + white
        peak = np.max(np.abs(mixed))
        result[i] = mixed / peak if peak > 1 else mixed
    return result


def prepare_dataset(root: Path) -> Tuple[np.ndarray, np.ndarray, Dict[str, np.ndarray]]:
    """Chọn chính xác 1.500 mẫu/lớp và tạo split dùng chung cho mọi nhánh."""
    rng = np.random.default_rng(SEED)
    samples: List[np.ndarray] = []
    labels: List[int] = []
    manifest: List[Dict[str, str]] = []
    for label_name in CLASSES[:-1]:
        files = wav_files(root / label_name)
        if len(files) < 1500:
            raise RuntimeError(f"Lớp {label_name} chỉ có {len(files)} file, cần 1.500.")
        order = rng.permutation(len(files))[:1500]
        for index in order:
            audio, sr = sf.read(files[index], dtype="float32", always_2d=False)
            if np.asarray(audio).ndim > 1:
                audio = np.asarray(audio).mean(axis=1)
            samples.append(normalize_audio(audio, sr))
            labels.append(CLASS_TO_ID[label_name])
            manifest.append({"label": label_name, "source": str(files[index].relative_to(root))})
    noise = make_noise_samples(root, 1500, rng)
    for i, audio in enumerate(noise):
        samples.append(audio)
        labels.append(CLASS_TO_ID["noise"])
        manifest.append({"label": "noise", "source": f"_background_noise_/generated_{i:04d}"})
    x = np.stack(samples).astype(np.float32)
    y = np.asarray(labels, dtype=np.int64)
    ids = np.arange(len(y))
    train, remainder = train_test_split(ids, test_size=0.2, random_state=SEED, stratify=y)
    valid, test = train_test_split(remainder, test_size=0.5, random_state=SEED,
                                   stratify=y[remainder])
    splits = {"train": np.sort(train), "validation": np.sort(valid), "test": np.sort(test)}
    np.savez_compressed(OUT / "dataset_9000.npz", audio=x, labels=y, **splits)
    with (OUT / "dataset_manifest.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=("index", "label", "source"))
        writer.writeheader()
        for i, item in enumerate(manifest):
            writer.writerow({"index": i, **item})
    print(f"[DATA] {len(y)} samples: train={len(train)}, val={len(valid)}, test={len(test)}")
    return x, y, splits


def mel_filterbank(n_fft: int, n_mels: int, low: float, high: float) -> np.ndarray:
    """Tạo tam giác Mel theo công thức HTK, trả về [n_mels, n_fft/2+1]."""
    hz_to_mel = lambda hz: 2595.0 * np.log10(1.0 + hz / 700.0)
    mel_to_hz = lambda mel: 700.0 * (10.0 ** (mel / 2595.0) - 1.0)
    points = np.linspace(hz_to_mel(low), hz_to_mel(high), n_mels + 2)
    bins = np.floor((n_fft + 1) * mel_to_hz(points) / SAMPLE_RATE).astype(int)
    bank = np.zeros((n_mels, n_fft // 2 + 1), dtype=np.float32)
    for m in range(1, n_mels + 1):
        left, center, right = bins[m - 1:m + 2]
        center = max(center, left + 1)
        right = max(right, center + 1)
        bank[m - 1, left:center] = np.linspace(0, 1, center - left, endpoint=False)
        bank[m - 1, center:right] = np.linspace(1, 0, right - center, endpoint=False)
    return bank


def frame_signal(audio: np.ndarray, length: int, hop: int, count: int) -> np.ndarray:
    frames = np.zeros((count, length), dtype=np.float32)
    for i in range(count):
        begin = i * hop
        frames[i, :max(0, min(length, len(audio) - begin))] = audio[begin:begin + length]
    return frames


def paper_features(audio: np.ndarray) -> np.ndarray:
    """20 MFCC theo thông số tái hiện bài báo (40 frame x 20 hệ số)."""
    frames = frame_signal(audio, 280, 400, 40)
    pre = np.empty_like(frames)
    pre[:, 0] = frames[:, 0]
    pre[:, 1:] = frames[:, 1:] - 0.96 * frames[:, :-1]
    spectrum = np.abs(np.fft.rfft(pre * np.hamming(280), 256)) ** 2
    mel = np.log(np.maximum(spectrum @ mel_filterbank(256, 40, 100, 6500).T, 1e-10))
    return dct(mel, type=2, axis=1, norm="ortho")[:, :20].astype(np.float32)


def ei13_features(audio: np.ndarray) -> np.ndarray:
    """13 MFCC DCT-II: 31 frame, 512 sample, Hann, 32 Mel."""
    frames = frame_signal(audio, 512, 512, 31)
    spectrum = np.abs(np.fft.rfft(frames * np.hanning(512), 512)) ** 2
    mel = np.log(np.maximum(spectrum @ mel_filterbank(512, 32, 80, 8000).T, 1e-10))
    return dct(mel, type=2, axis=1, norm="ortho")[:, :13].astype(np.float32)


def esp_dsp_features(audio: np.ndarray) -> np.ndarray:
    """Khớp compute_mfcc_like_features: 32x13 log-energy, không DCT."""
    frames = frame_signal(audio, 512, 512, 32) * np.hanning(512)
    spectrum = np.abs(np.fft.rfft(frames, 512)) ** 2
    features = np.empty((32, 13), dtype=np.float32)
    for band in range(13):
        features[:, band] = np.log(np.sum(spectrum[:, band * 19:(band + 1) * 19],
                                             axis=1) / (512.0 * 512.0) + 1e-6)
    return features[..., np.newaxis]


FEATURES = {
    "nhanh1_paper": paper_features,
    "nhanh2_ei13": ei13_features,
    "nhanh3_esp_dsp": esp_dsp_features,
}


def extract_all(audio: np.ndarray, extractor) -> Tuple[np.ndarray, float]:
    started = time.perf_counter()
    value = np.stack([extractor(item) for item in audio])
    return value, (time.perf_counter() - started) * 1000.0 / len(audio)


def build_models(input_shapes: Dict[str, Tuple[int, ...]]) -> Dict[str, tf.keras.Model]:
    paper = models.Sequential([layers.Input(input_shapes["nhanh1_paper"])])
    for filters in (16, 32, 64, 64):
        paper.add(layers.Conv1D(filters, 3, padding="same"))
        paper.add(layers.BatchNormalization())
        paper.add(layers.ReLU())
        paper.add(layers.MaxPooling1D(2))
        paper.add(layers.Dropout(0.35))
    paper.add(layers.Flatten())
    paper.add(layers.Dense(6, activation="softmax"))
    ei = models.Sequential([
        layers.Input(input_shapes["nhanh2_ei13"]), layers.Conv1D(8, 3, activation="relu", padding="same"),
        layers.MaxPooling1D(2), layers.Dropout(0.25), layers.Conv1D(16, 3, activation="relu", padding="same"),
        layers.MaxPooling1D(2), layers.Dropout(0.25), layers.Flatten(), layers.Dense(6, activation="softmax")])
    esp = models.Sequential([
        layers.Input(input_shapes["nhanh3_esp_dsp"]), layers.Conv2D(8, 3, activation="relu", padding="same"),
        layers.MaxPooling2D(2), layers.Conv2D(16, 3, activation="relu", padding="same"),
        layers.MaxPooling2D(2), layers.Flatten(), layers.Dense(32, activation="relu"),
        layers.Dropout(0.25), layers.Dense(6, activation="softmax")])
    return {"nhanh1_paper": paper, "nhanh2_ei13": ei, "nhanh3_esp_dsp": esp}


def train_models(models_by_name, features, y, splits, epochs: int) -> Dict[str, float]:
    train, valid = splits["train"], splits["validation"]
    training_accuracy = {}
    for name, model in models_by_name.items():
        model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        history = model.fit(features[name][train], y[train], validation_data=(features[name][valid], y[valid]),
                            epochs=epochs, batch_size=32, verbose=2)
        training_accuracy[name] = float(history.history["accuracy"][-1] * 100.0)
    return training_accuracy


def representative_dataset(data: np.ndarray) -> Iterable[List[np.ndarray]]:
    for item in data[:200]:
        yield [item[np.newaxis].astype(np.float32)]


def quantize(model: tf.keras.Model, data: np.ndarray, output: Path) -> bytes:
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    converter.representative_dataset = lambda: representative_dataset(data)
    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    converter.inference_input_type = tf.int8
    converter.inference_output_type = tf.int8
    blob = converter.convert()
    output.write_bytes(blob)
    return blob


def interpreter_predict(blob: bytes, x: np.ndarray) -> Tuple[np.ndarray, float]:
    interpreter = tf.lite.Interpreter(
        model_content=blob,
        experimental_op_resolver_type=tf.lite.experimental.OpResolverType.BUILTIN_REF,
    )
    interpreter.allocate_tensors()
    input_info = interpreter.get_input_details()[0]
    output_info = interpreter.get_output_details()[0]
    scale, zero = input_info["quantization"]
    output_scale, output_zero = output_info["quantization"]
    predictions = []
    started = time.perf_counter()
    for item in x:
        quantized = np.clip(np.round(item / scale + zero), -128, 127).astype(np.int8)
        interpreter.set_tensor(input_info["index"], quantized[np.newaxis])
        interpreter.invoke()
        raw = interpreter.get_tensor(output_info["index"])[0]
        predictions.append((raw.astype(np.float32) - output_zero) * output_scale)
    elapsed = (time.perf_counter() - started) * 1000.0 / len(x)
    return np.asarray(predictions), elapsed


def evaluate(y_true: np.ndarray, probabilities: np.ndarray, infer_ms: float) -> Dict[str, float]:
    predicted = np.argmax(probabilities, axis=1)
    scores = np.asarray(probabilities, dtype=np.float64)
    scores = scores - np.min(scores, axis=1, keepdims=True)
    denominator = np.sum(scores, axis=1, keepdims=True)
    scores = np.divide(scores, denominator, out=np.full_like(scores, 1.0 / scores.shape[1]),
                       where=denominator > 0)
    try:
        auc = roc_auc_score(y_true, scores, multi_class="ovr", labels=np.arange(6))
    except ValueError:
        auc = float("nan")
    return {"accuracy": accuracy_score(y_true, predicted) * 100.0,
            "precision": precision_score(y_true, predicted, average="macro", zero_division=0) * 100.0,
            "recall": recall_score(y_true, predicted, average="macro", zero_division=0) * 100.0,
            "f1": f1_score(y_true, predicted, average="macro", zero_division=0) * 100.0,
            "auc": auc * 100.0, "infer_ms": infer_ms, "predicted": predicted}


def export_cc(blob: bytes, path: Path, symbol: str) -> None:
    tokens = [f"0x{byte:02x}" for byte in blob]
    wrapped = "\n  ".join(", ".join(tokens[i:i + 12]) for i in range(0, len(tokens), 12))
    path.write_text(f"#include <cstdint>\n\nconst unsigned char {symbol}[] = {{\n  {wrapped}\n}};\n"
                    f"const unsigned int {symbol}_len = {len(blob)};\n", encoding="ascii")


def energy_proof(x: np.ndarray) -> float:
    """Đo năng lượng Parseval của C0..C12 so với C0..C19 trên toàn bộ dữ liệu."""
    values = np.concatenate([paper_features(audio) for audio in x], axis=0)
    energy = np.sum(values ** 2, axis=0)
    ratio = float(np.sum(energy[:13]) / np.sum(energy[:20]) * 100.0)
    cumulative = np.cumsum(energy[:20]) / np.sum(energy[:20]) * 100.0
    plt.figure(figsize=(8, 4.5))
    plt.plot(np.arange(20), cumulative, "o-", label="Năng lượng tích lũy")
    plt.axvline(12, color="tab:red", linestyle="--", label=f"13 hệ số: {ratio:.2f}%")
    plt.axhline(99, color="tab:green", linestyle=":", label="Mốc 99% (yêu cầu)")
    plt.xlabel("Hệ số DCT/MFCC (C0 ... C19)")
    plt.ylabel("Năng lượng giữ lại (%)")
    plt.title("Parseval energy retention: 13 so với 20 hệ số")
    plt.grid(alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUT / "mfcc_energy_proof.png", dpi=180)
    plt.close()
    return ratio


def plot_confusions(results: Dict[str, Dict[str, Dict[str, float]]], y: np.ndarray) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for axis, (name, result) in zip(axes, results.items()):
        cm = confusion_matrix(y, result["int8"]["predicted"], labels=np.arange(6))
        axis.imshow(cm, cmap="Blues")
        axis.set_title(name.replace("_", " ") + " INT8")
        axis.set_xlabel("Dự đoán")
        axis.set_ylabel("Thật")
        axis.set_xticks(range(6), CLASSES, rotation=45, ha="right")
        axis.set_yticks(range(6), CLASSES)
        for r in range(6):
            for c in range(6):
                axis.text(c, r, cm[r, c], ha="center", va="center", fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT / "confusion_matrices_comparison.png", dpi=180)
    plt.close(fig)


def write_report(models_by_name, training, results, feature_shapes, dsp_ms, energy_ratio) -> None:
    rows = []
    descriptions = {
        "nhanh1_paper": ("20", "(40, 20)", "40*256 FFT + 40*40 Mel"),
        "nhanh2_ei13": ("13", "(31, 13)", "31*512 FFT + 31*32 Mel"),
        "nhanh3_esp_dsp": ("13", "(32, 13, 1)", "32*512 rFFT + 32*13*19"),
    }
    for name, model in models_by_name.items():
        rows.append((name, *descriptions[name], model.count_params(), results[name]["size_bytes"],
                     f"{results[name]['float']['accuracy']:.2f} / {results[name]['int8']['accuracy']:.2f}",
                     f"{results[name]['float']['f1']:.2f} / {results[name]['int8']['f1']:.2f}"))
    report = [
        "# Báo cáo đối chứng COMIA 2025 (isolated)",
        "",
        "Dataset: Speech Commands v0.02, 6 lớp x 1.500 = 9.000 mẫu; split 80/10/10, seed 42.",
        "Mọi nhánh dùng cùng chỉ số mẫu trong `dataset_9000.npz`; thư mục `dataset/` của dự án không bị sửa.",
        "",
        f"**Parseval C0..C12 / C0..C19:** {energy_ratio:.4f}%. "
        + ("Đạt mốc >99%." if energy_ratio > 99 else
           "Không đạt mốc >99% trên dữ liệu thực tế; không được phép tuyên bố vượt 99% nếu phép đo không xác nhận."),
        "",
        "| Tiêu chí | Số liệu gốc bài báo COMIA 2025 | Nhánh 1 | Nhánh 2 | Nhánh 3 |",
        "|---|---|---|---|---|",
        "| Hệ số / tensor đầu vào | 20 / Không công bố đầy đủ | 20 / (40,20) | 13 / (31,13) | 13 / (32,13,1) |",
        "| DSP MACs/FLOPs (ước tính) | Không có trong bài báo | 40*256 FFT + Mel | 31*512 FFT + Mel | 32*512 rFFT + 32*13*19 |",
        "| Thời gian DSP (ms/cửa sổ) | Không công bố | %.3f | %.3f | %.3f |" %
        (dsp_ms["nhanh1_paper"], dsp_ms["nhanh2_ei13"], dsp_ms["nhanh3_esp_dsp"]),
        "| CNN parameters | Không công bố | %d | %d | %d |" %
        (models_by_name["nhanh1_paper"].count_params(), models_by_name["nhanh2_ei13"].count_params(),
         models_by_name["nhanh3_esp_dsp"].count_params()),
        "| INT8 bytes / RAM (xấp xỉ tensor arena) | Không công bố | %d / cần đo ESP32 | %d / cần đo ESP32 | %d / cần đo ESP32 |" %
        (results["nhanh1_paper"]["size_bytes"], results["nhanh2_ei13"]["size_bytes"], results["nhanh3_esp_dsp"]["size_bytes"]),
        "| Accuracy train (%%) | Không công bố | %.2f | %.2f | %.2f |" %
        tuple(training[name] for name in ("nhanh1_paper", "nhanh2_ei13", "nhanh3_esp_dsp")),
        "| Accuracy test Float / INT8 (%%) | Không công bố | %s | %s | %s |" %
        tuple(f"{results[name]['float']['accuracy']:.2f} / {results[name]['int8']['accuracy']:.2f}" for name in results),
        "| Precision Macro Float / INT8 (%%) | Không công bố | %s | %s | %s |" %
        tuple(f"{results[name]['float']['precision']:.2f} / {results[name]['int8']['precision']:.2f}" for name in results),
        "| Recall Macro Float / INT8 (%%) | Không công bố | %s | %s | %s |" %
        tuple(f"{results[name]['float']['recall']:.2f} / {results[name]['int8']['recall']:.2f}" for name in results),
        "| Macro F1 Float / INT8 (%%) | Không công bố | %s | %s | %s |" %
        tuple(f"{results[name]['float']['f1']:.2f} / {results[name]['int8']['f1']:.2f}" for name in results),
        "| ROC-AUC Macro Float / INT8 (%%) | Không công bố | %s | %s | %s |" %
        tuple(f"{results[name]['float']['auc']:.2f} / {results[name]['int8']['auc']:.2f}" for name in results),
        "",
        "Các giá trị `Không công bố` là chủ ý: không suy đoán số liệu gốc khi bài báo không nêu trong nguồn thực nghiệm.",
        "Xem `mfcc_energy_proof.png` và `confusion_matrices_comparison.png` để phân tích trực quan.",
    ]
    (OUT / "BAO_CAO_DOI_CHUNG_COMIA2025.md").write_text("\n".join(report) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epochs", type=int, default=15, help="Số epoch cho mỗi nhánh (mặc định 15).")
    parser.add_argument("--reuse-dataset", action="store_true", help="Dùng dataset_9000.npz đã tạo trong OUT.")
    args = parser.parse_args()
    print("[INIT] Khoi dong benchmark đối chứng COMIA 2025...", flush=True)
    set_seeds()
    OUT.mkdir(parents=True, exist_ok=True)
    dataset_file = OUT / "dataset_9000.npz"
    if args.reuse_dataset and dataset_file.exists():
        print(f"[DATA] Dang tai du lieu tu cache: {dataset_file.name}...", flush=True)
        saved = np.load(dataset_file)
        audio, labels = saved["audio"], saved["labels"]
        splits = {key: saved[key] for key in ("train", "validation", "test")}
        print(f"[DATA] Da load {len(labels)} mau (train={len(splits['train'])}, val={len(splits['validation'])}, test={len(splits['test'])})", flush=True)
    else:
        print("[DATA] Kiem tra du lieu goc...", flush=True)
        extracted = download_and_extract()
        audio, labels, splits = prepare_dataset(extracted)
    feature_values: Dict[str, np.ndarray] = {}
    dsp_ms: Dict[str, float] = {}
    for name, extractor in FEATURES.items():
        print(f"[DSP] Dang trich xuat dac trung: {name} (9.000 mau)...", flush=True)
        feature_values[name], dsp_ms[name] = extract_all(audio, extractor)
        print(f"[DSP] Hoan thanh {name}: shape={feature_values[name].shape}, dsp_time={dsp_ms[name]:.3f} ms/mau", flush=True)
    print("[MODEL] Dang xay dung kien truc CNN cho 3 nhanh...", flush=True)
    models_by_name = build_models({name: value.shape[1:] for name, value in feature_values.items()})
    print(f"[TRAIN] Bat dau huan luyen cac mo hinh ({args.epochs} epochs)...", flush=True)
    training = train_models(models_by_name, feature_values, labels, splits, args.epochs)
    results: Dict[str, Dict] = {}
    for name, model in models_by_name.items():
        test = splits["test"]
        print(f"[EVAL] Dang danh gia mo hinh {name}...", flush=True)
        float_started = time.perf_counter()
        float_probs = model.predict(feature_values[name][test], verbose=0)
        float_ms = (time.perf_counter() - float_started) * 1000.0 / len(test)
        float_result = evaluate(labels[test], float_probs, float_ms)
        print(f"[QUANT] Dang luong hoa INT8 mo hinh {name}...", flush=True)
        blob = quantize(model, feature_values[name][splits["train"]], OUT / f"{name}.tflite")
        int_probs, int_ms = interpreter_predict(blob, feature_values[name][test])
        int_result = evaluate(labels[test], int_probs, int_ms)
        export_cc(blob, OUT / f"model_{name}.cc", f"g_{name}_model")
        results[name] = {"float": float_result, "int8": int_result, "size_bytes": len(blob)}
        print(f"[{name}] -> Float32 Acc: {float_result['accuracy']:.2f}% | INT8 Acc: {int_result['accuracy']:.2f}% | Model Size: {len(blob)} bytes", flush=True)
    print("[PARSEVAL] Tinh toan chung minh nang luong Parseval...", flush=True)
    energy_ratio = energy_proof(audio)
    print(f"[PARSEVAL] Ty le nang luong C0..C12 / C0..C19: {energy_ratio:.4f}%", flush=True)
    print("[REPORT] Dang ve ma tran nham lan va xuat bao cao...", flush=True)
    plot_confusions(results, labels[splits["test"]])
    write_report(models_by_name, training, results, {k: v.shape[1:] for k, v in feature_values.items()},
                 dsp_ms, energy_ratio)
    (OUT / "metrics.json").write_text(json.dumps(
        {name: {"size_bytes": item["size_bytes"], "float": {k: v for k, v in item["float"].items() if k != "predicted"},
                "int8": {k: v for k, v in item["int8"].items() if k != "predicted"}}
         for name, item in results.items()}, indent=2, allow_nan=True), encoding="utf-8")
    print(f"[DONE] Hoan tat! Ket qua da luu tai: {OUT}", flush=True)


if __name__ == "__main__":
    main()
