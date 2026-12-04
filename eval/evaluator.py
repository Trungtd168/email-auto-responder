import json
from pathlib import Path


def compute_metrics(rows: list[dict]) -> dict:
    tp = fp = tn = fn = 0

    for row in rows:
        gt = int(row["ground_truth"])
        pred = int(row["prediction"])

        if gt == 1 and pred == 1:
            tp += 1
        elif gt == 1 and pred == 0:
            fn += 1
        elif gt == 0 and pred == 1:
            fp += 1
        else:
            tn += 1

    total = tp + fn + fp + tn

    gt_reply = tp + fn
    gt_no_reply = tn + fp

    recall = tp / gt_reply if gt_reply else 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    specificity = tn / gt_no_reply if gt_no_reply else 0.0
    false_reply_rate = fp / gt_no_reply if gt_no_reply else 0.0
    missed_reply_rate = fn / gt_reply if gt_reply else 0.0
    accuracy = (tp + tn) / total if total else 0.0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )

    return {
        "total": total,

        "ground_truth_reply": gt_reply,
        "ground_truth_no_reply": gt_no_reply,

        "tp": tp,
        "fn": fn,
        "fp": fp,
        "tn": tn,

        "reply_recall": recall,
        "missed_reply_rate": missed_reply_rate,
        "reply_precision": precision,
        "false_reply_rate": false_reply_rate,
        "specificity": specificity,
        "accuracy": accuracy,
        "f1": f1,
    }


def print_metrics(
    metrics: dict,
    title: str = "END-TO-END PIPELINE",
) -> None:
    print()
    print("=" * 68)
    print(title)
    print("=" * 68)

    print(f"Evaluated emails      : {metrics['total']}")
    print()

    print("MAIL CẦN REPLY")
    print(f"  Tổng số             : {metrics['ground_truth_reply']}")
    print(f"  Được reply đúng TP  : {metrics['tp']}")
    print(f"  Bị bỏ sót FN        : {metrics['fn']}")
    print(
        f"  Reply Recall        : "
        f"{metrics['reply_recall'] * 100:.2f}%"
    )
    print(
        f"  Missed Reply Rate   : "
        f"{metrics['missed_reply_rate'] * 100:.2f}%"
    )

    print()

    print("MAIL KHÔNG CẦN REPLY")
    print(f"  Tổng số             : {metrics['ground_truth_no_reply']}")
    print(f"  Bị reply nhầm FP    : {metrics['fp']}")
    print(f"  Được loại đúng TN   : {metrics['tn']}")
    print(
        f"  Filtered Correctly  : "
        f"{metrics['specificity'] * 100:.2f}%"
    )
    print(
        f"  False Reply Rate    : "
        f"{metrics['false_reply_rate'] * 100:.2f}%"
    )

    print()
    print("-" * 68)

    print(
        f"Reply Precision       : "
        f"{metrics['reply_precision'] * 100:.2f}%"
    )
    print(
        f"Accuracy              : "
        f"{metrics['accuracy'] * 100:.2f}%"
    )
    print(
        f"F1                    : "
        f"{metrics['f1'] * 100:.2f}%"
    )

    print("=" * 68)


def save_summary(
    path: Path,
    metrics: dict,
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(
            metrics,
            f,
            ensure_ascii=False,
            indent=2,
        )
