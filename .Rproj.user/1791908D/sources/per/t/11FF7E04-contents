library(arules)
library(arulesViz)

trx <- read.transactions(
  file      = "komposisi_bersih_python.csv",
  format    = "basket",
  sep       = ",",
  header    = TRUE,
  rm.duplicates = TRUE
)

cat("============================================================\n")
cat(" RINGKASAN TRANSAKSI\n")
cat("============================================================\n")
summary(trx)

rules_all <- apriori(
  trx,
  parameter = list(supp = 0.005, conf = 0.25, minlen = 2)
)

cat("\n============================================================\n")
cat(" TOTAL ATURAN YANG TERBENTUK:", length(rules_all), "\n")
cat("============================================================\n")

btp_keywords <- c("msg", "pengemulsi", "propionat", "benzoat")

rhs_labels <- tolower(labels(rhs(rules_all)))
btp_filter <- grepl(
  paste(btp_keywords, collapse = "|"),
  rhs_labels
)

rules_btp <- rules_all[btp_filter]

if (length(rules_btp) > 0) {
  rules_final <- sort(rules_btp, by = "lift", decreasing = TRUE)
  cat("\n============================================================\n")
  cat(" TOP 10 ATURAN — RHS: BAHAN TAMBAHAN PANGAN (BTP)\n")
  cat("============================================================\n")
  inspect(head(rules_final, 10))
} else {
  cat("\n[WARNING] Tidak ada aturan BTP ditemukan.\n")
  cat("[INFO] Menampilkan 10 aturan umum terbaik berdasarkan lift.\n")
  rules_final <- sort(rules_all, by = "lift", decreasing = TRUE)
  cat("\n============================================================\n")
  cat(" TOP 10 ATURAN UMUM (fallback)\n")
  cat("============================================================\n")
  inspect(head(rules_final, 10))
}

rules_viz <- head(rules_final, 10)

plot(
  rules_viz,
  method = "graph",
  engine = "htmlwidget"
)
