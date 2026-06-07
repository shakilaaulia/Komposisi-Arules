# Let's see the frequencies of the target RHS items in our cleaned dataset to know if they appear enough.
import pandas as pd
df_bersih = pd.read_csv("komposisi_bersih_python.csv")

target_items = ["MSG", "Msg", "Pengemulsi", "Propionat", "Kalsium Propionat", "Benzoat", "Natrium Benzoat", "Sukralosa", "Asesulfam-K"]
counts = {}
for item in target_items:
    counts[item] = df_bersih['Komposisi'].str.contains(item, case=False, na=False).sum()

print("Frequencies of target items out of", len(df_bersih), "products:")
print(counts)
print("\nLet's check overall top items:")
from collections import Counter
all_items = []
for c in df_bersih['Komposisi'].dropna():
    all_items.extend(c.split(','))
print(Counter(all_items).most_common(20))