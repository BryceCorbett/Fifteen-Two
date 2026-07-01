# Cribbage strategy plots
#
# Outputs: analysis/lead_pegging.png and analysis/crib_safety.png
#
# Requires: ggplot2 (install.packages("ggplot2")). tidyr/scales optional.

suppressPackageStartupMessages({
  library(ggplot2)
})

here <- function(...) file.path("analysis", ...)
rank_levels <- c("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")

# Expected Pegging Points
lead <- read.csv(here("lead_pegging.csv"), stringsAsFactors = FALSE)
lead$name <- factor(lead$name, levels = rank_levels)

long <- data.frame(
  name = rep(lead$name, 3),
  metric = factor(
    rep(c("Your points", "Opponent points", "Net (you - opp)"),
      each = nrow(lead)
    ),
    levels = c("Your points", "Opponent points", "Net (you - opp)")
  ),
  value = c(lead$your_pts, lead$opp_pts, lead$net),
  se = c(lead$your_se, lead$opp_se, lead$net_se)
)

p1 <- ggplot(long, aes(x = name, y = value, fill = metric)) +
  geom_col(position = position_dodge(width = 0.8), width = 0.75) +
  geom_errorbar(aes(ymin = value - 1.96 * se, ymax = value + 1.96 * se),
    position = position_dodge(width = 0.8), width = 0.3,
    linewidth = 0.3, color = "grey25"
  ) +
  geom_hline(yintercept = 0, linewidth = 0.3, color = "black") +
  scale_fill_manual(values = c(
    "Your points" = "#2c7fb8",
    "Opponent points" = "#de2d26",
    "Net (you - opp)" = "#31a354"
  )) +
  labs(
    title = "Expected pegging points by lead card (you = non-dealer)",
    subtitle = "Higher net is better. Error bars = 95% CI.",
    x = "Lead card", y = "Expected pegging points", fill = NULL
  ) +
  theme_minimal(base_size = 12) +
  theme(legend.position = "top")

ggsave(here("lead_pegging.png"), p1, width = 10, height = 6, dpi = 150)

# Crib heat map
crib <- read.csv(here("crib_safety.csv"), stringsAsFactors = FALSE)
crib$name1 <- factor(crib$name1, levels = rank_levels)
crib$name2 <- factor(crib$name2, levels = rank_levels)

p2 <- ggplot(crib, aes(x = name1, y = name2, fill = crib_pts)) +
  geom_tile(color = "white", linewidth = 0.4) +
  geom_text(aes(label = sprintf("%.1f", crib_pts)), size = 2.6, color = "grey15") +
  scale_fill_gradient(low = "#1a9850", high = "#d73027", name = "Crib pts") +
  labs(
    title = "Average points handed to opponent's crib, by two-card discard",
    subtitle = "Lower (green) = safer to throw. You are the non-dealer.",
    x = "Discard card 1", y = "Discard card 2"
  ) +
  coord_equal() +
  theme_minimal(base_size = 12)

ggsave(here("crib_safety.png"), p2, width = 8, height = 7, dpi = 150)
cat("Wrote analysis/lead_pegging.png and analysis/crib_safety.png\n")
