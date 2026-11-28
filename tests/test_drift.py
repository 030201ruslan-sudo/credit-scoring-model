from scipy.stats import ks_2samp

from src.monitoring.psi import calculate_psi


# Проверяем одинаковые данные
def test_no_drift():
    reference = [20, 25, 30, 35, 40]
    current = [20, 25, 30, 35, 40]

    _statistic, p_value = ks_2samp(reference, current)

    assert p_value >= 0.05

# Проверяем разные распределения
def test_drift():
    reference = list(range(20, 120))
    current = list(range(200, 300))

    _statistic, p_value = ks_2samp(reference, current)

    assert p_value < 0.05
    
# Проверяем PSI для одинаковых данных
def test_psi_no_drift():
    reference = list(range(1, 101))
    current = list(range(1, 101))

    psi = calculate_psi(reference, current)

    assert abs(psi) < 0.0001


# Проверяем PSI для разных данных
def test_psi_drift():
    reference = list(range(1, 101))
    current = list(range(101, 201))

    psi = calculate_psi(reference, current)

    assert psi > 0.1

