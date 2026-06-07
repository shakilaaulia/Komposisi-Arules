import pandas as pd
import re

# ==============================================================
# LOAD DATA
# ==============================================================
df = pd.read_csv(
    "Dataset.csv",
    header=0
)
df.columns = ["ID_Produk", "Brand", "Komposisi"]
df = df.dropna(subset=["Komposisi"]).reset_index(drop=True)
print(f"[INFO] Total baris awal  : {len(df)}")


# ==============================================================
# STEP A: SMART PARENTHESIS RESOLVER
#   Kasus khusus — isi kurung yang perlu DIANGKAT jadi item:
#   "(MSG)" atau "(mengandung MSG)" → tambahkan "MSG" sebagai item
#   Isi kurung lainnya (deskripsi, kode, sub-bahan) → HAPUS beserta kurung
# ==============================================================
MSG_IN_PAREN = re.compile(
    r'\((?:[^)]*\b(?:msg|monosodium\s+glutamat|mononatrium\s+glutamat|'
    r'penguat\s+rasa\s+msg)[^)]*)\)',
    re.IGNORECASE
)

def resolve_parentheses(text: str) -> str:
    """
    1. Jika kurung mengandung MSG → ganti kurung + isinya dengan ', MSG'
    2. Sisa kurung → hapus beserta isinya (noise deskriptif)
    """
    text = MSG_IN_PAREN.sub(", MSG", text)
    text = re.sub(r'\([^)]*\)', '', text)
    return text


# ==============================================================
# STEP B: STANDARISASI SATU ITEM
# ==============================================================
def standarisasi_item(raw: str) -> str:
    s = raw.strip()
    if not s:
        return ""

    sl = s.lower()

    # ── BTP 1: MSG ──────────────────────────────────────────────
    # Cocokkan item yang SELURUHNYA adalah varian MSG
    if re.fullmatch(
        r'(msg|monosodium\s+glutamat|mononatrium\s+glutamat|'
        r'penguat\s+rasa(?:\s+msg)?|penguat\s+rasa\s+mononatrium\s+glutamat)',
        sl
    ):
        return "MSG"

    # ── BTP 2: Pengemulsi ───────────────────────────────────────
    # Cocokkan item yang SELURUHNYA adalah varian Pengemulsi (apa pun sub-tipenya)
    if re.match(r'pengelm[uo]lsi|pengemulsi|emulsi\s+lesitin', sl):
        return "Pengemulsi"

    # ── BTP 3: Propionat ────────────────────────────────────────
    if re.search(r'propionat', sl):
        return "Propionat"

    # ── BTP 4: Benzoat ──────────────────────────────────────────
    if re.search(r'benzoat', sl):
        return "Benzoat"

    # ── Lesitin Kedelai mandiri → Pengemulsi ────────────────────
    if re.fullmatch(r'lesitin\s+kedelai', sl):
        return "Pengemulsi"

    # ── Umum: Title Case bersih ─────────────────────────────────
    return s.title()


# ==============================================================
# STEP C: PIPELINE PEMBERSIHAN PER BARIS
# ==============================================================
def bersihkan_baris(komposisi_str: str) -> str:
    # 1. Selesaikan kurung (angkat MSG, buang noise)
    teks = resolve_parentheses(komposisi_str)

    # 2. Split dan standarisasi tiap item
    items = teks.split(",")
    cleaned = []
    seen = set()

    for raw in items:
        item = standarisasi_item(raw)
        if not item:
            continue
        key = item.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(item)

    return ",".join(cleaned)


# ==============================================================
# APPLY
# ==============================================================
df["Komposisi_Bersih"] = df["Komposisi"].apply(bersihkan_baris)

df_output = df[["ID_Produk", "Komposisi_Bersih"]].copy()
df_output.columns = ["ID_Produk", "Komposisi"]

# ==============================================================
# SIMPAN
# ==============================================================
df_output.to_csv(
    "komposisi_bersih_python.csv",
    index=False,
    sep=",",
    encoding="utf-8"
)

print(f"[INFO] Total transaksi disimpan : {len(df_output)}")
print(f"\n[PREVIEW] 8 baris pertama setelah cleaning:")
print(df_output.head(8).to_string(index=False))

# ==============================================================
# LAPORAN VALIDASI BTP
# ==============================================================
all_items = []
for row in df_output["Komposisi"]:
    all_items.extend([i.strip() for i in row.split(",")])

s = pd.Series(all_items)

targets = {
    "MSG"        : "msg",
    "Pengemulsi" : "pengemulsi",
    "Propionat"  : "propionat",
    "Benzoat"    : "benzoat",
}

print("\n[VALIDASI] Frekuensi BTP setelah standarisasi:")
for label, key in targets.items():
    exact   = s.str.lower().eq(key).sum()
    partial = s.str.lower().str.contains(key, na=False).sum()
    print(f"  {label:<14}: {exact:>3} exact  |  {partial:>3} mengandung kata kunci")

print(f"\n[INFO] Total unique items  : {s.nunique()}")
print(f"[INFO] Total item records  : {len(s)}")
print("[SELESAI] Data siap untuk skrip R (Pilihan 3).")
