library(arules)
library(arulesViz)

raw <- readLines("komposisi_basket_arules.csv")
raw <- gsub('^"|"$', '', raw)
raw <- raw[nzchar(trimws(raw))]

clean_items <- function(x) {
  items <- strsplit(x, ",")[[1]]
  items <- trimws(items)
  items <- tolower(items)
  items <- ifelse(items %in% c("msg", "penguat rasa", "penguat rasa msg"), "MSG", items)
  items <- ifelse(grepl("^pengemulsi|^lesitin kedelai|^emulsi lesitin", items), "Pengemulsi", items)
  items <- ifelse(grepl("propionat", items), "Propionat", items)
  items <- ifelse(grepl("benzoat", items), "Benzoat", items)
  items <- tools::toTitleCase(items)
  items <- unique(items[nzchar(items)])
  items
}

trx_list <- lapply(raw, clean_items)
trx_list <- trx_list[sapply(trx_list, length) > 0]

trx <- as(trx_list, "transactions")

cat("=================================================================\n")
cat(" RINGKASAN TRANSAKSI — PILIHAN 3: BAHAN UTAMA vs BTP\n")
cat("=================================================================\n")
cat("Jumlah transaksi :", length(trx), "\n")
cat("Jumlah item unik :", length(itemLabels(trx)), "\n\n")
summary(trx)

cat("\n=== ITEM FREQUENCY (BTP Target) ===\n")
btp_items <- c("MSG", "Pengemulsi", "Propionat", "Benzoat")
btp_exist  <- btp_items[btp_items %in% itemLabels(trx)]
if (length(btp_exist) > 0) {
  freq_btp <- itemFrequency(trx)[btp_exist]
  print(round(freq_btp, 4))
}

rules_all <- apriori(
  trx,
  parameter = list(supp = 0.005, conf = 0.20, minlen = 2, maxlen = 6),
  control   = list(verbose = FALSE)
)

cat("\n=================================================================\n")
cat(" TOTAL RULES TERBENTUK :", length(rules_all), "\n")
cat("=================================================================\n")

btp_pattern <- "^(MSG|Pengemulsi|Propionat|Benzoat)$"
rhs_vec     <- as.character(unlist(as(rhs(rules_all), "list")))
btp_idx     <- grepl(btp_pattern, rhs_vec, perl = TRUE)
rules_btp   <- rules_all[btp_idx]

cat("Rules dengan RHS = BTP :", length(rules_btp), "\n")

if (length(rules_btp) >= 1) {

  rules_btp <- rules_btp[!is.redundant(rules_btp)]
  rules_final <- sort(rules_btp, by = "lift", decreasing = TRUE)
  top10 <- head(rules_final, 10)

  cat("\n=================================================================\n")
  cat(" TOP 10: LHS (Bahan Utama) => RHS (BTP/Substitusi)\n")
  cat(" Sorted by: Lift Ratio (desc)\n")
  cat("=================================================================\n")
  inspect(top10)

  cat("\n--- QUALITY METRICS ---\n")
  q <- quality(top10)
  q$coverage  <- round(q$support / q$confidence, 4)
  q$support   <- round(q$support,   4)
  q$confidence<- round(q$confidence,4)
  q$lift      <- round(q$lift,      4)
  q$count     <- round(q$count,     0)
  print(q)

  cat("\n=== BREAKDOWN PER BTP ===\n")
  for (b in btp_items) {
    sub_r <- subset(rules_btp, rhs %in% b)
    if (length(sub_r) == 0) {
      cat(sprintf("  %-12s : 0 aturan\n", b))
    } else {
      sub_r <- sort(sub_r, by = "lift", decreasing = TRUE)
      cat(sprintf("\n  [%s] — %d aturan, top 3:\n", b, length(sub_r)))
      inspect(head(sub_r, 3))
    }
  }

} else {

  cat("\n[WARNING] 0 rules BTP — menampilkan 10 aturan umum terbaik.\n")
  rules_final <- sort(rules_all, by = "lift", decreasing = TRUE)
  top10       <- head(rules_final, 10)
  inspect(top10)

}

cat("\n=================================================================\n")
cat(" VISUALISASI JARINGAN INTERAKTIF — TOP 10 BTP RULES\n")
cat("=================================================================\n")

plot(
  top10,
  method  = "graph",
  engine  = "htmlwidget",
  control = list(
    main   = "Association Rules: Bahan Utama => BTP",
    nodeCol = c("#E74C3C","#3498DB","#2ECC71","#F39C12","#9B59B6")
  )
)

