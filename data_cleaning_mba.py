import pandas as pd
import re

# ============================================================
# TAHAP 1: LOAD DATA
# ============================================================
df = pd.read_csv(
    "Dataset.csv",
    header=0
)
df.columns = ["ID_Produk", "Brand", "Komposisi"]
df = df.dropna(subset=["Komposisi"]).reset_index(drop=True)
print(f"[INFO] Total baris setelah drop NaN: {len(df)}")

# ============================================================
# TAHAP 2: FUNGSI PEMBERSIHAN ITEM
# ============================================================
def standarisasi_item(item: str) -> str:
    """
    Standarisasi satu item bahan baku:
      1. Strip spasi liar
      2. Standarisasi MSG (semua varian ejaan)
      3. Standarisasi Kalsium Propionat (termasuk "Pengawet Kalsium Propionat")
      4. Standarisasi Natrium Benzoat  (termasuk "Pengawet Natrium Benzoat")
      5. Standarisasi Pengemulsi       (ke bentuk tunggal "Pengemulsi")
    """
    item = item.strip()

    # ---- MSG: ganti seluruh item ATAU sub-string yang mengandung varian MSG ----
    # Pattern varian murni (item hanya berisi varian MSG)
    pure_msg = re.fullmatch(
        r'\s*(msg|monosodium\s*glutamat|mononatrium\s*glutamat|'
        r'penguat\s+rasa)\s*',
        item, re.IGNORECASE
    )
    if pure_msg:
        return "MSG"

    # Pattern MSG di dalam konteks lebih panjang, misal "Penguat Rasa (MSG)"
    item = re.sub(
        r'\b(monosodium\s*glutamat|mononatrium\s*glutamat|msg)\b',
        'MSG', item, flags=re.IGNORECASE
    )
    # "Penguat Rasa" (tanpa MSG di sisinya) sebagai item mandiri sudah ditangani
    # di atas; jika muncul sebagai bagian string panjang, biarkan (bukan BTP utama)

    # ---- Kalsium Propionat ----
    # Normalisasi "Pengawet Kalsium Propionat" → "Kalsium Propionat"
    item = re.sub(
        r'\bpengawet\s+kalsium\s+propionat\b',
        'Kalsium Propionat', item, flags=re.IGNORECASE
    )
    item = re.sub(
        r'\bkalsium\s+propionat\b',
        'Kalsium Propionat', item, flags=re.IGNORECASE
    )
    # Sisa "Propionat" tunggal
    item = re.sub(
        r'\bpropionat\b', 'Propionat', item, flags=re.IGNORECASE
    )

    # ---- Natrium Benzoat ----
    # Normalisasi "Pengawet Natrium Benzoat" → "Natrium Benzoat"
    item = re.sub(
        r'\bpengawet\s+natrium\s+benzoat\b',
        'Natrium Benzoat', item, flags=re.IGNORECASE
    )
    item = re.sub(
        r'\bnatrium\s+benzoat\b',
        'Natrium Benzoat', item, flags=re.IGNORECASE
    )
    # Sisa "Benzoat" tunggal
    item = re.sub(
        r'\bbenzoat\b', 'Benzoat', item, flags=re.IGNORECASE
    )

    # ---- Pengemulsi ----
    # Berbagai varian ("Pengelmusi", "Pengemulsi Nabati", dst.) → "Pengemulsi"
    item = re.sub(
        r'\bpengelm[uo]lsi\b', 'Pengemulsi', item, flags=re.IGNORECASE
    )
    item = re.sub(
        r'\bpengemulsi\b', 'Pengemulsi', item, flags=re.IGNORECASE
    )

    return item.strip()


def bersihkan_komposisi(komposisi_str: str) -> str:
    """
    Split → standarisasi tiap item → deduplikasi → join kembali.
    """
    items = komposisi_str.split(",")
    cleaned = []
    seen = set()

    for raw in items:
        bersih = standarisasi_item(raw)
        if not bersih:
            continue
        key = bersih.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(bersih)

    return ",".join(cleaned)


# ============================================================
# TAHAP 3: TERAPKAN PEMBERSIHAN
# ============================================================
df["Komposisi_Bersih"] = df["Komposisi"].apply(bersihkan_komposisi)

df_output = df[["ID_Produk", "Komposisi_Bersih"]].copy()
df_output.columns = ["ID_Produk", "Komposisi"]

# ============================================================
# TAHAP 4: SIMPAN — FORMAT BASKET
# Setiap baris = satu transaksi; items dipisah koma
# Siap dibaca oleh arules::read.transactions(format="basket")
# ============================================================
df_output.to_csv(
    "komposisi_bersih_python.csv",
    index=False,
    sep=",",
    encoding="utf-8"
)

print(f"[INFO] File 'komposisi_bersih_python.csv' berhasil disimpan.")
print(f"[INFO] Total transaksi: {len(df_output)}")
print(f"\n[PREVIEW] 5 baris pertama:")
print(df_output.head(5).to_string(index=False))

# ============================================================
# TAHAP 5: VALIDASI BTP
# ============================================================
all_items = []
for row in df_output["Komposisi"]:
    all_items.extend([i.strip() for i in row.split(",")])

item_series = pd.Series(all_items)

# BTP target + varian yang perlu dihitung
target_map = {
    "MSG"               : "msg",
    "Pengemulsi"        : "pengemulsi",
    "Kalsium Propionat" : "kalsium propionat",
    "Natrium Benzoat"   : "natrium benzoat",
}

print("\n[VALIDASI] Frekuensi bahan BTP setelah standarisasi:")
for label, key in target_map.items():
    count = item_series.str.lower().eq(key).sum()
    # Hitung juga varian yang masih mengandung kata kunci (partial)
    partial = item_series.str.lower().str.contains(
        key.split()[-1], na=False
    ).sum()
    print(f"  {label:<25}: {count} exact | {partial} mengandung kata kunci")

print(f"\n[INFO] Total unique items  : {item_series.nunique()}")
print(f"[INFO] Total item records  : {len(item_series)}")
print("[SELESAI] Data siap untuk pemodelan di R.")
