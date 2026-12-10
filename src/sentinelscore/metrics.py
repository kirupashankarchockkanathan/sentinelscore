"""Banking operating-point metrics: Recall at a fixed 5% FPR."""
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

TARGET_FPR = 0.05


def threshold_at_fpr(y_true, scores, target_fpr: float = TARGET_FPR) -> float:
    """Pick the cut-off so that at most `target_fpr` of LEGIT rows score above it.
    Fit ONLY on the calibration month, then reuse it frozen on test months."""
    y_true, scores = np.asarray(y_true), np.asarray(scores)
    legit_scores = scores[y_true == 0]
    return float(np.quantile(legit_scores, 1 - target_fpr, method="higher"))


def evaluate_at_threshold(y_true, scores, threshold: float) -> dict:
    y_true, scores = np.asarray(y_true).astype(bool), np.asarray(scores)
    flagged = scores > threshold
    tp = int((flagged & y_true).sum())
    fp = int((flagged & ~y_true).sum())
    return {
        "recall": tp / y_true.sum(),
        "fpr": fp / (~y_true).sum(),
        "precision": tp / max(tp + fp, 1),
        "roc_auc": float(roc_auc_score(y_true, scores)),
        "pr_auc": float(average_precision_score(y_true, scores)),
        "threshold": threshold,
    }
