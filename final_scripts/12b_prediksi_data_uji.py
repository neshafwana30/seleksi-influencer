"""
12b - Prediksi Data Uji per Komentar (checkpoint final tahap 12)
================================================================
Memprediksi 417 komentar data uji (test.csv) dengan checkpoint final tahap 12 yang sudah ada
(03_Indobert/models/<skema>/final/checkpoints/, dilatih 9 Nov 2026), lalu menyimpan hasilnya
per komentar. Tujuannya analisis kesalahan model di Pembahasan (contoh komentar yang salah
diprediksi diambil dari data uji yang sah, bukan dari data lengkap).

Tidak melatih ulang apa pun. Bisa jalan di CPU (417 komentar x 2 model, beberapa menit).
Setting tokenisasi sama dengan training & tahap 13: indolem/indobertweet-base-uncased, max_len 56,
kolom teks `text`.

Sebagai pengecekan, skrip ini juga mencetak accuracy & F1 makro. Angkanya harus sama dengan Tabel 4.13
(3class: accuracy 0,851, F1 makro 0,657; binary: accuracy 0,923, F1 makro 0,704).

Output: final_scripts/output/12b_prediksi_data_uji/
    prediksi_test_3class.csv, prediksi_test_binary.csv
    (kolom: text, label_asli, prediksi, prob_<kelas>, benar)

Jalankan dari folder seleksi-influencer:
    venv\\Scripts\\python.exe final_scripts\\12b_prediksi_data_uji.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
DATA_DIR = SCRIPT_DIR / "output" / "11_finalisasi_data_training"
MODELS_DIR = REPO_ROOT / "03_Indobert" / "models"
OUT_DIR = SCRIPT_DIR / "output" / "12b_prediksi_data_uji"

MODEL_NAME = "indolem/indobertweet-base-uncased"
MAX_LEN = 56
BATCH_SIZE = 32

# Harus sama dengan tahap 12 & 13
LABEL2ID = {
    "binary": {"non-negatif": 0, "negatif": 1},
    "3class": {"negatif": 0, "netral": 1, "positif": 2},
}
LABEL_COL = {"binary": "label_name", "3class": "label_final"}


def cari_checkpoint(scheme):
    ckpt_dir = MODELS_DIR / scheme / "final" / "checkpoints"
    kandidat = sorted(ckpt_dir.glob("checkpoint-*"), key=lambda p: int(p.name.split("-")[1]))
    if not kandidat:
        raise FileNotFoundError(f"Tidak ada checkpoint-* di {ckpt_dir}")
    return kandidat[-1]


def prediksi(scheme):
    import torch
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    label2id = LABEL2ID[scheme]
    nama_label = [n for n, _ in sorted(label2id.items(), key=lambda kv: kv[1])]

    test = pd.read_csv(DATA_DIR / scheme / "test.csv", dtype=str, keep_default_na=False, encoding="utf-8")
    y_true = test[LABEL_COL[scheme]].map(label2id)
    if y_true.isna().any():
        raise ValueError(f"Ada label tak dikenal di test.csv {scheme}: {set(test[LABEL_COL[scheme]]) - set(label2id)}")

    ckpt = cari_checkpoint(scheme)
    print(f"\n[{scheme}] model: {ckpt}")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(str(ckpt)).to(device).eval()

    teks = test["text"].tolist()
    semua_prob = []
    with torch.no_grad():
        for i in range(0, len(teks), BATCH_SIZE):
            enc = tok(teks[i:i + BATCH_SIZE], truncation=True, padding="max_length",
                      max_length=MAX_LEN, return_tensors="pt").to(device)
            semua_prob.append(torch.softmax(model(**enc).logits, dim=-1).cpu().numpy())
    prob = np.vstack(semua_prob)
    y_pred = prob.argmax(axis=1)

    out = pd.DataFrame({
        "text": test["text"],
        "label_asli": [nama_label[i] for i in y_true],
        "prediksi": [nama_label[i] for i in y_pred],
    })
    for j, n in enumerate(nama_label):
        out[f"prob_{n}"] = prob[:, j].round(4)
    out["benar"] = out["label_asli"] == out["prediksi"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"prediksi_test_{scheme}.csv"
    out.to_csv(path, index=False, encoding="utf-8")

    print(f"[{scheme}] accuracy = {accuracy_score(y_true, y_pred):.3f} | "
          f"F1 makro = {f1_score(y_true, y_pred, average='macro'):.3f}")
    print(classification_report(y_true, y_pred, target_names=nama_label, digits=3, zero_division=0))
    print("Confusion matrix (baris = aktual, kolom = prediksi):", nama_label)
    print(confusion_matrix(y_true, y_pred, labels=list(range(len(nama_label)))))
    print(f"[{scheme}] tersimpan: {path} ({(~out['benar']).sum()} salah dari {len(out)})")

    del model
    if device == "cuda":
        torch.cuda.empty_cache()


if __name__ == "__main__":
    for skema in ["3class", "binary"]:
        prediksi(skema)
