# Epsilon Calibration Report

epsilon_values = [0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.1, 0.15, 0.2]
calibration_regimes = ['common-cancel', 'independent residual', 'NLOS-heavy-tail']
rho_max = 0.02
selected_epsilon_star = 0.1
selection_rule = choose shortest average update interval among epsilons whose maximum controlled-regime overlap does not exceed rho_max
selection_rule_applied = yes
all_later_experiments_use_epsilon_star = yes
