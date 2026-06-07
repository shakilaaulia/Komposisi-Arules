library(arules)
library(arulesViz)

raw <- readLines("komposisi_basket_arules2.csv")
raw <- gsub('^"|"$', '', raw)
raw <- raw[nzchar(trimws(raw))]

clean_items <- function(x) {
  items <- strsplit(x, ",")[[1]]
  items <- trimws(items)
  items <- tolower(items)
  items <- ifelse(items %in% c("msg", "penguat rasa", "penguat rasa msg"), "MSG", items)
  items <- ifelse(grepl("^pengemulsi|^lesitin kedelai|^emulsi lesitin", items), "Pengemulsi", items)
  items <- ifelse(grepl("propionat", items), "Propionat", items)
  items <- ifelse(grepl("benzoat",   items), "Benzoat",   items)
  items <- tools::toTitleCase(items)
  items <- unique(items[nzchar(items)])
  items
}

trx_list <- lapply(raw, clean_items)
trx_list <- trx_list[sapply(trx_list, length) > 0]
trx      <- as(trx_list, "transactions")

cat("=================================================================\n")
cat(" RINGKASAN DATASET\n")
cat("=================================================================\n")
cat("Jumlah transaksi :", length(trx), "\n")
cat("Jumlah item unik :", length(itemLabels(trx)), "\n")
summary(trx)

cat("\n=== ITEM FREQUENCY — BTP TARGET ===\n")
btp_items <- c("MSG", "Pengemulsi", "Propionat", "Benzoat")
btp_exist <- btp_items[btp_items %in% itemLabels(trx)]
freq_all  <- itemFrequency(trx)
for (b in btp_exist) {
  cat(sprintf("  %-14s : supp = %.4f  (%.0f transaksi)\n",
              b, freq_all[b], freq_all[b] * length(trx)))
}

cat("\n=================================================================\n")
cat(" MINING RULES — supp=0.005, conf=0.20, minlen=2, maxlen=6\n")
cat("=================================================================\n")
rules_all <- apriori(
  trx,
  parameter = list(supp = 0.005, conf = 0.20, minlen = 2, maxlen = 6),
  control   = list(verbose = FALSE)
)
cat("Total rules terbentuk          :", length(rules_all), "\n")

btp_pattern <- "^(MSG|Pengemulsi|Propionat|Benzoat)$"
rhs_vec     <- as.character(unlist(as(rhs(rules_all), "list")))
btp_idx     <- grepl(btp_pattern, rhs_vec, perl = TRUE)
rules_btp   <- rules_all[btp_idx]
cat("Rules dengan RHS = BTP         :", length(rules_btp), "\n")

rules_btp   <- rules_btp[!is.redundant(rules_btp)]
cat("Rules setelah pruning redundant:", length(rules_btp), "\n")

rules_final <- sort(rules_btp, by = "lift", decreasing = TRUE)
top10       <- head(rules_final, 10)

cat("\n=================================================================\n")
cat(" TOP 10 RULES: LHS (Bahan Utama) => RHS (BTP)\n")
cat(" Sorted by: Lift Ratio (descending)\n")
cat("=================================================================\n")
inspect(top10)

cat("\n=================================================================\n")
cat(" PERFORMANCE MEASUREMENT — QUALITY METRICS TOP 10\n")
cat("=================================================================\n")
q <- as.data.frame(quality(top10))
q$coverage   <- round(q$support / q$confidence, 4)
q$conviction <- round((1 - q$lift^-1 * q$confidence) / (1 - q$confidence + 1e-9), 4)
q$support    <- round(q$support,    4)
q$confidence <- round(q$confidence, 4)
q$lift       <- round(q$lift,       4)
q$count      <- as.integer(q$count)
print(q[, c("support","confidence","lift","conviction","coverage","count")])

cat("\n=================================================================\n")
cat(" BREAKDOWN PER BTP — TOP 3 MASING-MASING\n")
cat("=================================================================\n")
for (b in btp_items) {
  sub_r <- subset(rules_btp, rhs %in% b)
  if (length(sub_r) == 0) {
    cat(sprintf("\n  [%-12s] : 0 rules terbentuk (data terlalu sedikit)\n", b))
  } else {
    sub_r <- sort(sub_r, by = "lift", decreasing = TRUE)
    cat(sprintf("\n  [%s] — %d rules | lift min=%.2f max=%.2f avg=%.2f | conf avg=%.2f\n",
                b, length(sub_r),
                min(quality(sub_r)$lift),
                max(quality(sub_r)$lift),
                mean(quality(sub_r)$lift),
                mean(quality(sub_r)$confidence)))
    inspect(head(sub_r, 3))
  }
}

cat("\n=================================================================\n")
cat(" DISTRIBUSI STATISTIK SEMUA RULES BTP\n")
cat("=================================================================\n")
q_all           <- as.data.frame(quality(rules_btp))
q_all$conviction <- (1 - q_all$lift^-1 * q_all$confidence) / (1 - q_all$confidence + 1e-9)
cat("Support   :", sprintf("min=%.4f  Q1=%.4f  median=%.4f  mean=%.4f  max=%.4f\n",
    min(q_all$support), quantile(q_all$support,.25), median(q_all$support),
    mean(q_all$support), max(q_all$support)))
cat("Confidence:", sprintf("min=%.4f  Q1=%.4f  median=%.4f  mean=%.4f  max=%.4f\n",
    min(q_all$confidence), quantile(q_all$confidence,.25), median(q_all$confidence),
    mean(q_all$confidence), max(q_all$confidence)))
cat("Lift      :", sprintf("min=%.4f  Q1=%.4f  median=%.4f  mean=%.4f  max=%.4f\n",
    min(q_all$lift), quantile(q_all$lift,.25), median(q_all$lift),
    mean(q_all$lift), max(q_all$lift)))
cat("Conviction:", sprintf("min=%.4f  Q1=%.4f  median=%.4f  mean=%.4f  max=%.4f\n",
    min(q_all$conviction), quantile(q_all$conviction,.25), median(q_all$conviction),
    mean(q_all$conviction), max(q_all$conviction)))
cat(sprintf("Rules confidence=1.0 : %d\n", sum(q_all$confidence == 1.0)))
cat(sprintf("Rules lift > 4.0     : %d\n", sum(q_all$lift > 4.0)))
cat(sprintf("Rules lift > 2.0     : %d\n", sum(q_all$lift > 2.0)))

cat("\n=================================================================\n")
cat(" EKSPERIMEN BENZOAT — threshold conf=0.05 (diagnosa)\n")
cat("=================================================================\n")
rules_benz_lax <- apriori(
  trx,
  parameter       = list(supp = 0.003, conf = 0.05, minlen = 2, maxlen = 4),
  appearance      = list(rhs = "Benzoat"),
  control         = list(verbose = FALSE)
)
cat("Rules Benzoat (conf>=5%) :", length(rules_benz_lax), "\n")
if (length(rules_benz_lax) > 0) {
  rules_benz_lax <- sort(rules_benz_lax, by = "lift", decreasing = TRUE)
  inspect(head(rules_benz_lax, 5))
}

cat("\n=================================================================\n")
cat(" VISUALISASI JARINGAN INTERAKTIF — TOP 10 BTP RULES\n")
cat("=================================================================\n")
plot(
  top10,
  method  = "graph",
  engine  = "htmlwidget",
  control = list(main = "Association Rules: Bahan Utama => BTP")
)
