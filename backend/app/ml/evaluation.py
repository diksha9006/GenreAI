"""Compute and save evaluation reports. Every number comes from real predictions on held-out data."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

STANDARD_LIMITATIONS = [
    "Metrics describe performance on THIS test split only; they do not guarantee accuracy on other music or videos.",
    "Small datasets give noisy estimates - a different random split can change the numbers noticeably.",
    "Class imbalance and domain mismatch (recording quality, language, era, video style) can lower real-world accuracy.",
    "Confidence scores are softmax outputs and are not calibrated probabilities of being correct.",
]


def classification_metrics(y_true, y_pred, class_names: list[str]) -> dict:
    labels = list(range(len(class_names)))
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    mp, mr, mf, _ = precision_recall_fscore_support(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    wp, wr, wf, _ = precision_recall_fscore_support(y_true, y_pred, labels=labels, average="weighted", zero_division=0)
    return {
        "samples": int(len(y_true)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_precision": float(mp), "macro_recall": float(mr), "macro_f1": float(mf),
        "weighted_precision": float(wp), "weighted_recall": float(wr), "weighted_f1": float(wf),
        "per_class": {
            class_names[i]: {"precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]), "support": int(s[i])}
            for i in labels
        },
        "labels": class_names,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
    }


def _markdown(report: dict) -> str:
    lines = [f"# Evaluation report - {report['model_name']}", "", f"Evaluated at: {report['evaluated_at']}", ""]
    for key, title in (("primary_level", "Primary level"), ("secondary_level", "Secondary level")):
        block = report.get(key)
        if not block:
            continue
        m = block["metrics"]
        lines += [
            f"## {title}: {block['name']}", "",
            f"- Samples: {m['samples']}",
            f"- Accuracy: {m['accuracy']:.4f}",
            f"- Macro precision / recall / F1: {m['macro_precision']:.4f} / {m['macro_recall']:.4f} / {m['macro_f1']:.4f}",
            f"- Weighted precision / recall / F1: {m['weighted_precision']:.4f} / {m['weighted_recall']:.4f} / {m['weighted_f1']:.4f}",
            "", "| Class | Precision | Recall | F1 | Support |", "|---|---|---|---|---|",
        ]
        for name, v in m["per_class"].items():
            lines.append(f"| {name} | {v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.3f} | {v['support']} |")
        lines += ["", "Confusion matrix (rows = true, columns = predicted):", "", "```"]
        header = "true\\pred " + " ".join(f"{n[:8]:>8}" for n in m["labels"])
        lines.append(header)
        for n, row in zip(m["labels"], m["confusion_matrix"]):
            lines.append(f"{n[:9]:<9} " + " ".join(f"{v:>8d}" for v in row))
        lines += ["```", ""]
    lines += ["## Dataset / split", "", "```json", json.dumps(report.get("dataset", {}), indent=2), "```", "", "## Limitations", ""]
    lines += [f"- {x}" for x in report["limitations"]]
    return "\n".join(lines) + "\n"


def write_report(report: dict, json_path: Path, md_path: Path) -> None:
    report = {**report, "evaluated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "limitations": STANDARD_LIMITATIONS + report.get("extra_limitations", [])}
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_path.write_text(_markdown(report), encoding="utf-8")
