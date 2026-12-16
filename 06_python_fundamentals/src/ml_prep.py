"""NumPy data preparation: column-wise z-score normalisation and a reproducible train / validation / test split."""
import numpy as np


def zscore(X, mean=None, std=None):
    """Standardise columns. Pass the TRAINING mean/std when transforming validation or test data (avoids leakage)."""
    X = np.asarray(X, dtype=float)
    mean = X.mean(axis=0) if mean is None else mean
    std = X.std(axis=0) if std is None else std
    return (X - mean) / np.where(std == 0, 1, std), mean, std


def train_val_test_split(X, fractions=(0.6, 0.2, 0.2), seed=0):
    if abs(sum(fractions) - 1) > 1e-9:
        raise ValueError("fractions must sum to 1")
    idx = np.random.default_rng(seed).permutation(len(X))
    a = int(round(fractions[0] * len(X))); b = a + int(round(fractions[1] * len(X)))
    return X[idx[:a]], X[idx[a:b]], X[idx[b:]]
