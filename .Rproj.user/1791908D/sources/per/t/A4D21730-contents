library(arules)
library(arulesViz)

trx <- read.transactions(
  file          = "komposisi_bersih_python.csv",
  format        = "basket",
  sep           = ",",
  header        = TRUE,
  rm.duplicates = TRUE
)

cat("=================================================================\n")
cat(" RINGKASAN TRANSAKSI — PILIHAN 3: BAHAN UTAMA vs BTP/SUBSTITUSI\n")
cat("=================================================================\n")
summary(trx)

cat("\n[INFO] Item Frequency (top 20):\n")
itemFrequencyPlot(trx, topN = 20, type = "relative",
                  main = "Top 20 Item Frequency")

rules_all <- apriori(
  trx,
  parameter = list(supp = 0.005, conf = 0.25, minlen = 2)
)

cat("\n=================================================================\n")
cat(" TOTAL RULES TERBENTUK:", length(rules_all), "\n")
cat("=================================================================\n")

btp_pattern <- paste(
  c("^msg$", "^pengemulsi$", "^propionat$", "^benzoat$"),
  collapse = "|"
)

rhs_lower  <- tolower(as(rhs(rules_all), "list"))
btp_idx    <- sapply(rhs_lower, function(x) any(grepl(btp_pattern, x, perl = TRUE)))
rules_btp  <- rules_all[btp_idx]

if (length(rules_btp) > 0) {

  rules_final <- sort(rules_btp, by = "lift", decreasing = TRUE)

  cat("\n=================================================================\n")
  cat(" PILIHAN 3 — LHS (Bahan Utama) => RHS (BTP/Substitusi)\n")
  cat(" Diurutkan: Lift Ratio (Tertinggi -> Terendah)\n")
  cat("=================================================================\n")
  inspect(head(rules_final, 10))

  cat("\n--- RINGKASAN METRIK 10 ATURAN TERBAIK ---\n")
  print(quality(head(rules_final, 10)))

} else {

  cat("\n[WARNING] Filter BTP menghasilkan 0 aturan — fallback ke aturan umum.\n")
  rules_final <- sort(rules_all, by = "lift", decreasing = TRUE)

  cat("\n=================================================================\n")
  cat(" TOP 10 ATURAN UMUM (fallback)\n")
  cat("=================================================================\n")
  inspect(head(rules_final, 10))

}

rules_viz <- head(rules_final, 10)

cat("\n[INFO] Membuat visualisasi jaringan interaktif...\n")

plot(
  rules_viz,
  method = "graph",
  engine = "htmlwidget"
)
