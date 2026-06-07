import pandas as pd
import re
import unicodedata
import sys
import os
from pathlib import Path
from datetime import datetime

# Cek apakah matplotlib tersedia untuk visualisasi
try:
    import matplotlib.pyplot as plt
    import matplotlib
    matplotlib.use('Agg')  # Use non-interactive backend
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

# ============================================================
# CLEANING DATA PRODUK - BRAND - KOMPOSISI
# Output utama: file basket untuk R package arules
# Cara pakai:
# python cleaning_komposisi_produk.py "komposisi_mentah.txt" "hasil_cleaning_komposisi"
# atau
# python cleaning_komposisi_produk.py "komposisi_mentah.xlsx" "hasil_cleaning_komposisi"
# ============================================================

INPUT_FILE = sys.argv[1] if len(sys.argv) > 1 else "Dataset Komposisi Produk Makanan (2).xlsx"
OUTPUT_DIR = sys.argv[2] if len(sys.argv) > 2 else "hasil_cleaning_komposisi"
Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)


def normalize_text(text):
    if pd.isna(text):
        return ""
    text = str(text)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("utf-8")
    text = text.lower()
    text = text.replace("’", "'").replace("–", "-").replace("—", "-")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def clean_product_brand(text):
    text = normalize_text(text)
    text = re.sub(r"\s*/\s*", " / ", text)
    return re.sub(r"\s+", " ", text).strip().title()


def preprocess_komposisi_text(text):
    text = normalize_text(text)
    text = text.replace(".", "")

    typo_map = {
        "pengelmusi": "pengemulsi",
        "magnessium": "magnesium",
        "coklat": "cokelat",
        "yoghurt": "yogurt",
        "asesulfam-k": "acesulfame-k",
        "acesulfam-k": "acesulfame-k",
        "mononatrium glutamat": "msg",
        "monosodium glutamat": "msg",
    }
    for wrong, right in typo_map.items():
        text = text.replace(wrong, right)

    # Vitamin/mineral dalam kurung tidak dipecah menjadi item A, B1, B2, dst.
    text = re.sub(r"vitamin\s*\([^)]*\)", "vitamin", text)
    text = re.sub(r"mineral\s*\([^)]*\)", "mineral", text)

    # Isi kurung seperti (MSG), (Aspartam, Siklamat) tetap disimpan.
    text = re.sub(r"\(([^)]*)\)", r", \1, ", text)
    text = text.replace("&", ",")
    text = re.sub(r",+", ",", text)
    text = re.sub(r"\s+", " ", text).strip(" ,")
    return text


def standardize_item(item):
    item = normalize_text(item)
    item = re.sub(r"\b(mengandung|pilihan|asli|murni|fresh|segar|alami|identik|sintetik|artifisial)\b", "", item)
    item = re.sub(r"\b(kelas iv|lebih rendah|sesuai varian|100%|ber-ph tinggi|pasteurisasi)\b", "", item)
    item = re.sub(r"\s+", " ", item).strip(" ,-/")

    if item in {"", "a", "b", "b1", "b2", "b3", "b6", "b12", "d", "d3", "e", "niacin", "kelas", "iv"}:
        return ""

    patterns = [
        (r".*\bmsg\b.*", "msg"),
        (r".*disodium inosinat.*|.*dinatrium inosinat.*|^inosinat$", "disodium inosinat"),
        (r".*disodium guanilat.*|.*dinatrium guanilat.*|^guanilat$", "disodium guanilat"),
        (r"^penguat rasa$", "penguat rasa"),
        (r".*aspartam.*", "aspartam"),
        (r".*acesulfame-k.*", "acesulfame-k"),
        (r".*sukralosa.*", "sukralosa"),
        (r".*sorbitol.*", "sorbitol"),
        (r".*maltitol.*", "maltitol"),
        (r".*xylitol.*", "xylitol"),
        (r"^pemanis buatan$", "pemanis buatan"),
        (r".*natrium benzoat.*", "natrium benzoat"),
        (r".*kalium sorbat.*", "kalium sorbat"),
        (r".*natrium nitrit.*", "natrium nitrit"),
        (r".*kalsium propionat.*", "kalsium propionat"),
        (r".*asam sorbat.*", "asam sorbat"),
        (r".*lesitin kedelai.*", "lesitin kedelai"),
        (r".*pengemulsi.*|^emulsi.*", "pengemulsi"),
        (r".*pengatur keasaman.*|.*asam sitrat.*|.*asam fosfat.*|.*citrat.*|.*sitrat.*", "pengatur keasaman"),
        (r".*penstabil.*|.*stabilisat.*", "penstabil"),
        (r".*pengental.*", "pengental"),
        (r".*antioksidan.*", "antioksidan"),
        (r".*pewarna.*|.*tartrazin.*|.*karmin.*|.*merah allura.*|.*karamel.*", "pewarna makanan"),
        (r"^perisa.*|.*perisa.*", "perisa"),
        (r"^tepung$|^terigu$|.*tepung terigu.*", "tepung terigu"),
        (r".*tepung tapioka.*|^tapioka$|.*pati tapioka.*", "tepung tapioka"),
        (r".*tepung gandum.*|.*gandum utuh.*", "tepung gandum"),
        (r".*tepung jagung.*|.*pati jagung.*", "pati jagung"),
        (r".*pati modifikasi.*", "pati modifikasi"),
        (r".*tepung mocaf.*", "tepung mocaf"),
        (r".*minyak olein kelapa sawit.*|.*minyak olahan kelapa sawit.*|.*minyak kelapa sawit.*|.*minyak sawit.*", "minyak kelapa sawit"),
        (r".*minyak sayur.*|.*minyak nabati.*|.*lemak nabati.*|.*campuran minyak nabati.*", "minyak nabati"),
        (r".*lemak kakao.*", "lemak kakao"),
        (r"^gula pasir$|^gula tebu$|^sukrosa$|^gula$", "gula"),
        (r".*sirup glukosa.*", "sirup glukosa"),
        (r"^glukosa$", "glukosa"),
        (r"^fruktosa$|.*sirup fruktosa.*", "fruktosa"),
        (r".*maltodekstrin.*", "maltodekstrin"),
        (r".*laktosa.*", "laktosa"),
        (r".*susu skim bubuk.*|.*susu bubuk skim.*", "susu bubuk skim"),
        (r".*susu bubuk full cream.*", "susu bubuk full cream"),
        (r".*susu bubuk.*|.*bubuk susu.*", "susu bubuk"),
        (r".*susu sapi.*|.*susu cair.*|.*susu segar.*|^susu$", "susu sapi"),
        (r".*whey powder.*|.*whey bubuk.*|.*bubuk whey.*", "whey bubuk"),
        (r".*krimer nabati.*|^krimer$", "krimer nabati"),
        (r".*bawang putih.*", "bawang putih"),
        (r".*bawang merah.*", "bawang merah"),
        (r".*cabai.*|.*cabe.*", "cabai"),
        (r".*kakao bubuk.*|.*bubuk kakao.*", "bubuk kakao"),
        (r".*kakao massa.*|.*massa kakao.*", "kakao massa"),
        (r".*cokelat.*", "cokelat"),
        (r".*ekstrak malt.*", "ekstrak malt"),
        (r".*vitamin.*", "vitamin"),
        (r".*mineral.*", "mineral"),
        (r".*garam.*|.*natrium klorida.*", "garam"),
        (r"^air$|.*air mineral.*|.*air berkarbonasi.*|.*air mata air.*", "air"),
    ]
    for pattern, replacement in patterns:
        if re.match(pattern, item):
            return replacement

    item = re.sub(r"[^a-z0-9\-\s]", "", item)
    return re.sub(r"\s+", " ", item).strip()


def komposisi_to_items(text):
    text = preprocess_komposisi_text(text)
    candidates = [x.strip() for x in text.split(",")]
    items = []
    for candidate in candidates:
        clean = standardize_item(candidate)
        if clean and clean not in items:
            items.append(clean)
    return items


# 1. Load data. Support untuk .xlsx dan .txt (tab-separated)
if not os.path.exists(INPUT_FILE):
    print(f"❌ Error: File '{INPUT_FILE}' tidak ditemukan")
    sys.exit(1)

if INPUT_FILE.endswith('.xlsx') or INPUT_FILE.endswith('.xls'):
    df = pd.read_excel(INPUT_FILE, dtype=str)
else:
    df = pd.read_csv(INPUT_FILE, sep="\t", dtype=str, engine="python")

# Normalize column names: lowercase dan strip whitespace
df.columns = [c.strip().lower() for c in df.columns]

# Mapping kolom dari berbagai nama yang mungkin
col_rename = {}

# Deteksi kolom produk
for col in df.columns:
    if col in {'produk', 'nama produk', 'namaproduct', 'product', 'nama_produk', '/////'}:
        col_rename[col] = 'produk'

# Deteksi kolom brand
for col in df.columns:
    if col in {'brand', 'merek', 'nama brand', 'nama_brand'} and 'brand' not in col_rename.values():
        col_rename[col] = 'brand'

# Deteksi kolom komposisi
for col in df.columns:
    if col in {'komposisi', 'ingredient', 'ingredients', 'bahan', 'isi'} and 'komposisi' not in col_rename.values():
        col_rename[col] = 'komposisi'

# Rename kolom
df = df.rename(columns=col_rename)

required_cols = {"produk", "brand", "komposisi"}
missing_cols = required_cols - set(df.columns)
if missing_cols:
    print(f"❌ Error: Kolom wajib tidak ditemukan: {missing_cols}")
    print(f"Kolom yang tersedia: {list(df.columns)}")
    sys.exit(1)

jumlah_awal = len(df)

# 2. Hapus noise baris.
df = df.dropna(how="all").copy()
df = df[~(
    (df["produk"].astype(str).str.strip().str.lower() == "produk") &
    (df["brand"].astype(str).str.strip().str.lower() == "brand") &
    (df["komposisi"].astype(str).str.strip().str.lower() == "komposisi")
)].copy()
df = df.dropna(subset=["produk", "brand", "komposisi"]).copy()

df["produk_clean"] = df["produk"].apply(clean_product_brand)
df["brand_clean"] = df["brand"].apply(clean_product_brand)
df = df.drop_duplicates(subset=["produk_clean", "brand_clean", "komposisi"]).copy()

# 3. Bersihkan komposisi dan ubah ke basket items.
df["items"] = df["komposisi"].apply(komposisi_to_items)
df = df[df["items"].apply(len) > 0].copy()
df["transaction_id"] = [f"T{idx+1:04d}" for idx in range(len(df))]
df["komposisi_clean"] = df["items"].apply(lambda x: ",".join(x))

# 4. Export.
wide_cols = ["transaction_id", "produk_clean", "brand_clean", "komposisi_clean"]
df[wide_cols].to_csv(f"{OUTPUT_DIR}/komposisi_bersih_wide.csv", index=False, encoding="utf-8-sig")
df[["komposisi_clean"]].to_csv(f"{OUTPUT_DIR}/komposisi_basket_arules.csv", index=False, header=False, encoding="utf-8")

long_df = df[["transaction_id", "produk_clean", "brand_clean", "items"]].explode("items")
long_df = long_df.rename(columns={"items": "item"})
long_df.to_csv(f"{OUTPUT_DIR}/komposisi_bersih_long.csv", index=False, encoding="utf-8-sig")

freq_item = long_df["item"].value_counts().reset_index()
freq_item.columns = ["item", "frekuensi"]
freq_item["persentase_transaksi"] = (freq_item["frekuensi"] / len(df) * 100).round(2)
freq_item.to_csv(f"{OUTPUT_DIR}/frekuensi_item.csv", index=False, encoding="utf-8-sig")

# 5. Buat laporan ringkasan
from datetime import datetime
ringkasan = {
    "Metrik": [
        "Jumlah baris awal",
        "Jumlah transaksi setelah cleaning",
        "Jumlah baris yang dihapus",
        "Data retention rate (%)",
        "Jumlah item unik",
        "Tanggal pemrosesan"
    ],
    "Nilai": [
        jumlah_awal,
        len(df),
        jumlah_awal - len(df),
        f"{(len(df)/jumlah_awal*100):.2f}%",
        long_df['item'].nunique(),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ]
}
ringkasan_df = pd.DataFrame(ringkasan)
ringkasan_df.to_csv(f"{OUTPUT_DIR}/ringkasan_cleaning.csv", index=False, encoding="utf-8-sig")

# 6. Visualisasi Top 15 items dan statistik
chart_note = ""
if MATPLOTLIB_AVAILABLE:
    try:
        top_15 = freq_item.head(15)
        
        plt.figure(figsize=(12, 6))
        plt.barh(range(len(top_15)), top_15['frekuensi'].values, color='steelblue')
        plt.yticks(range(len(top_15)), top_15['item'].values)
        plt.xlabel('Frekuensi', fontsize=11, fontweight='bold')
        plt.title('Top 15 Item Paling Sering Muncul di Komposisi Produk Makanan', 
                  fontsize=13, fontweight='bold', pad=20)
        plt.gca().invert_yaxis()
        
        for i, v in enumerate(top_15['frekuensi'].values):
            plt.text(v + 2, i, f'{v} ({top_15.iloc[i]["persentase_transaksi"]:.1f}%)', 
                    va='center', fontsize=10)
        
        plt.tight_layout()
        plt.savefig(f"{OUTPUT_DIR}/top_15_items.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        top_10 = freq_item.head(10)
        ax1.pie(top_10['frekuensi'], labels=top_10['item'], autopct='%1.1f%%', startangle=90)
        ax1.set_title('Top 10 Items Distribution', fontsize=12, fontweight='bold')
        
        metrics = [len(df), jumlah_awal - len(df)]
        labels_metrics = ['Transaksi Valid', 'Baris Dihapus']
        colors_metrics = ['#2ecc71', '#e74c3c']
        ax2.pie(metrics, labels=labels_metrics, autopct='%1.1f%%', colors=colors_metrics, startangle=90)
        ax2.set_title('Data Quality', fontsize=12, fontweight='bold')
        
        plt.tight_layout()
        plt.savefig(f"{OUTPUT_DIR}/visualisasi_ringkasan.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        chart_note = "   ✓ top_15_items.png\n     → Chart batang 15 item terbanyak\n   ✓ visualisasi_ringkasan.png\n     → Pie chart distribusi item dan kualitas data\n"
    except Exception as e:
        print(f"⚠️  Visualisasi gagal: {str(e)}")
else:
    chart_note = "   (Matplotlib tidak terinstall - skip visualisasi. Install dengan: pip install matplotlib)\n"

print("\n" + "="*50)
print("✅ RINGKASAN CLEANING DATA KOMPOSISI PRODUK")
print("="*50)
print(f"Jumlah baris awal                 : {jumlah_awal}")
print(f"Jumlah transaksi setelah cleaning : {len(df)}")
print(f"Jumlah item unik                  : {long_df['item'].nunique()}")
print(f"\n📊 Data Reduction: {len(df)}/{jumlah_awal} ({(len(df)/jumlah_awal*100):.1f}%)")
print("\n🏆 Top 15 item terbanyak:")
print(freq_item.head(15).to_string(index=False))
print("\n📁 File output tersimpan di folder: " + os.path.abspath(OUTPUT_DIR))
print(f"\n📋 FILE DATA:")
print(f"   ✓ komposisi_bersih_wide.csv")
print(f"     → Format tabel dengan kolom: transaction_id, produk, brand, item")
print(f"   ✓ komposisi_basket_arules.csv")
print(f"     → Format untuk R package arules (satu baris = satu transaksi)")
print(f"   ✓ komposisi_bersih_long.csv")
print(f"     → Format long: satu baris = satu item per transaksi")
print(f"   ✓ frekuensi_item.csv")
print(f"     → Frekuensi dan persentase setiap item")
print(f"   ✓ ringkasan_cleaning.csv")
print(f"     → Ringkasan statistik proses cleaning")
if MATPLOTLIB_AVAILABLE:
    print(f"\n📊 FILE VISUALISASI:")
    print(chart_note.rstrip())
print("\n" + "="*50)
