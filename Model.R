library(arules)

dataset_pangan <- read.transactions(
  file = "komposisi_bersih_python.csv", 
  format = "basket", 
  sep = ",",          
  cols = 1,           
  skip = 1,           
  rm.duplicates = TRUE
)

rules_utama <- apriori(
  dataset_pangan, 
  parameter = list(supp = 0.05, conf = 0.50, minlen = 2)
)

rules_btp <- subset(
  rules_utama, 
  rhs %pin% "MSG" | 
    rhs %pin% "Pengemulsi" | 
    rhs %pin% "Propionat" | 
    rhs %pin% "Benzoat" | 
    rhs %pin% "Sukralosa" | 
    rhs %pin% "Asesulfam-K"
)

if (length(rules_btp) == 0) {
  rules_utama <- apriori(
    dataset_pangan, 
    parameter = list(supp = 0.02, conf = 0.50, minlen = 2)
  )
  rules_btp <- subset(
    rules_utama, 
    rhs %pin% "MSG" | rhs %pin% "Pengemulsi" | rhs %pin% "Propionat" | rhs %pin% "Benzoat"
  )
}

rules_final_sorted <- sort(rules_btp, by = "lift", decreasing = TRUE)

print("--- 10 ATURAN ASOSIASI BTP TERKUAT ---")
inspect(head(rules_final_sorted, 10))

library(arulesViz)
plot(head(rules_final_sorted, 10), method = "graph", engine = "htmlwidget")

