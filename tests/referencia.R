# Execute na raiz com Rscript --vanilla tests/referencia.R
options(digits = 16)
dados <- read.csv("tests/casos.csv")
voos <- na.omit(read.csv("exemplo/voos.csv", na.strings = c("NR", "")))
dados <- rbind(dados, data.frame(caso = "exemplo", voos))

conferir <- function(d) {
  md <- metafor::escalc(measure = "MD", m1i = media_a, sd1i = dp_a, n1i = n_a,
                        m2i = media_b, sd2i = dp_b, n2i = n_b, data = d)
  comum <- metafor::rma(yi, vi, data = md, method = "FE")
  re <- metafor::rma(yi, vi, data = md, method = "REML", test = "knha",
                     control = list(threshold = 1e-12, maxiter = 1000))
  ip <- predict(re)
  q <- meta::metacont(n_a, media_a, dp_a, n_b, media_b, dp_b,
                      data = d, sm = "MD", method.I2 = "Q")
  bin <- subset(d, eventos_a + eventos_b > 0)
  mh <- metafor::rma.mh(ai = eventos_a, n1i = n_a, ci = eventos_b, n2i = n_b,
                         data = bin, measure = "RR", add = 0, to = "none", drop00 = FALSE)
  # Um log-RR individual pode ser infinito. Confira quantas tabelas entraram na RR.
  stopifnot(mh$k == nrow(bin))
  data.frame(caso = d$caso[1], k_dm = nrow(d), comum = as.numeric(coef(comum)),
             comum_inf = comum$ci.lb, comum_sup = comum$ci.ub,
             aleatorio = as.numeric(coef(re)), aleatorio_inf = re$ci.lb,
             aleatorio_sup = re$ci.ub, i_quadrado = 100*q$I2, tau_quadrado = re$tau2,
             pred_inf = if (nrow(d) >= 3) ip$pi.lb else NA,
             pred_sup = if (nrow(d) >= 3) ip$pi.ub else NA,
             k_rr = mh$k, rr = exp(as.numeric(coef(mh))),
             rr_inf = exp(mh$ci.lb), rr_sup = exp(mh$ci.ub))
}
ref <- do.call(rbind, lapply(split(dados, dados$caso), conferir))
write.csv(ref, "tests/referencia.csv", row.names = FALSE, na = "")
retiradas <- lapply(seq_len(nrow(voos)), function(i) {
  conferir(data.frame(caso = voos$estudo[i], voos[-i, ]))
})
tab <- do.call(rbind, retiradas)
tab[-1] <- round(tab[-1], 14)
write.csv(tab, "tests/retiradas.csv", row.names = FALSE, na = "")
writeLines(c(paste("R", getRversion()), paste("meta", packageVersion("meta")),
             paste("metafor", packageVersion("metafor"))), "tests/versoes.txt")
