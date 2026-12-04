import argparse
import csv
import json
import random
import sys
import time
from pathlib import Path


# ============================================================
# PROJECT PATH
# ============================================================

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"

sys.path.insert(0, str(SRC))


from email_auto_responder.crews.email_filter_crew.email_filter_crew import (
    EmailFilterCrew,
)
from email_auto_responder.types import Email
from email_auto_responder.utils.emails import format_emails

from evaluator import (
    compute_metrics,
    print_metrics,
    save_summary,
)


# ============================================================
# PATHS
# ============================================================

DATASET_PATH = ROOT / "data" / "dataset.csv"

DEFAULT_OUTPUT = ROOT / "eval" / "dataset_results.csv"

DEFAULT_SUMMARY = ROOT / "eval" / "dataset_summary.json"


# ============================================================
# DATASET
# ============================================================

def load_dataset(
    path: Path,
    seed: int,
) -> list[dict]:

    with path.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as f:
        rows = list(csv.DictReader(f))

    samples = []

    for row in rows:
        samples.append(
            {
                "id": row["id"],
                "thread_id": f"thread_{row['id']}",
                "category": row["category"],
                "sender": row["sender"],
                "subject": row["subject"],
                "body": row["body"],
                "ground_truth": int(row["should_reply"]),
                "difficulty": row.get("difficulty", ""),
                "thread_messages": json.loads(
                    row["thread_messages"]
                ),
            }
        )

    random.Random(seed).shuffle(samples)

    return samples


# ============================================================
# AGENT 1 INPUT
# ============================================================

def make_email(sample: dict) -> Email:
    return Email(
        id=sample["id"],
        threadId=sample["thread_id"],
        snippet=sample["body"],
        sender=sample["sender"],
    )


# ============================================================
# FULL THREAD FOR AGENT 2
# ============================================================

def build_full_thread(sample: dict) -> str:
    messages = []

    for index, message in enumerate(
        sample["thread_messages"],
        start=1,
    ):
        role = message["role"]
        sender = message.get(
            "sender",
            sample["sender"],
        )

        if role == "outgoing":
            from_address = "me"
            to_address = sample["sender"]
            labels = ["SENT"]
        else:
            from_address = sender
            to_address = "me"
            labels = ["INBOX"]

        messages.append(
            {
                "id": f"{sample['id']}_m{index}",
                "labels": labels,
                "from": from_address,
                "to": to_address,
                "subject": sample["subject"],
                "date": "",
                "body": message["body"],
            }
        )

    return json.dumps(
        {
            "thread_id": sample["thread_id"],
            "messages": messages,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


# ============================================================
# BATCH
# ============================================================

def chunks(
    items: list[dict],
    size: int,
):
    for i in range(0, len(items), size):
        yield items[i : i + size]


# ============================================================
# RUN ONE BATCH
# ============================================================

def evaluate_batch(
    batch: list[dict],
    pipeline: EmailFilterCrew,
) -> list[dict]:

    emails = [
        make_email(sample)
        for sample in batch
    ]

    # --------------------------------------------------------
    # AGENT 1
    # --------------------------------------------------------

    filter_result = (
        pipeline
        .filter_crew()
        .kickoff(
            inputs={
                "emails": format_emails(emails)
            }
        )
    )

    decisions = (
        filter_result
        .pydantic
        .decisions
    )

    valid_ids = {
        sample["id"]
        for sample in batch
    }

    agent1_by_id = {
        decision.email_id: decision
        for decision in decisions
        if decision.email_id in valid_ids
    }

    rows = []

    # --------------------------------------------------------
    # AGENT 2 / FINAL PREDICTION
    # --------------------------------------------------------

    for sample in batch:

        sample_id = sample["id"]

        agent1 = agent1_by_id.get(sample_id)

        agent1_is_human = (
            bool(agent1.is_human)
            if agent1 is not None
            else False
        )

        agent2_called = False
        agent2_should_reply = False
        agent2_email_id = ""
        agent2_thread_id = ""
        error = ""

        # Agent 1 filtered -> final prediction NO_REPLY
        if not agent1_is_human:

            prediction = 0

        else:

            agent2_called = True

            try:
                full_thread = build_full_thread(sample)

                decision_result = (
                    pipeline
                    .decision_crew()
                    .kickoff(
                        inputs={
                            "email_id": sample_id,
                            "thread_id": sample[
                                "thread_id"
                            ],
                            "thread": full_thread,
                        }
                    )
                )

                decision = decision_result.pydantic

                agent2_should_reply = bool(
                    decision.should_reply
                )

                agent2_email_id = (
                    decision.email_id
                )

                agent2_thread_id = (
                    decision.thread_id
                )

                prediction = int(
                    agent2_should_reply
                )

            except Exception as exc:
                # Nếu Agent 2 fail thì pipeline thực tế
                # cũng không tạo được reply.
                prediction = 0

                error = (
                    f"{type(exc).__name__}: {exc}"
                )

        ground_truth = sample[
            "ground_truth"
        ]

        if ground_truth == 1 and prediction == 1:
            result_type = "TP"

        elif ground_truth == 1 and prediction == 0:
            result_type = "FN"

        elif ground_truth == 0 and prediction == 1:
            result_type = "FP"

        else:
            result_type = "TN"

        rows.append(
            {
                "id": sample_id,
                "category": sample["category"],
                "difficulty": sample["difficulty"],
                "sender": sample["sender"],
                "subject": sample["subject"],

                "ground_truth": ground_truth,

                "agent1_is_human": int(
                    agent1_is_human
                ),

                "agent2_called": int(
                    agent2_called
                ),

                "agent2_should_reply": int(
                    agent2_should_reply
                ),

                "agent2_email_id": (
                    agent2_email_id
                ),

                "agent2_thread_id": (
                    agent2_thread_id
                ),

                "prediction": prediction,

                "result": result_type,

                "correct": int(
                    prediction == ground_truth
                ),

                "error": error,
            }
        )

    return rows


# ============================================================
# CSV OUTPUT
# ============================================================

CSV_FIELDS = [
    "id",
    "category",
    "difficulty",
    "sender",
    "subject",

    "ground_truth",

    "agent1_is_human",

    "agent2_called",
    "agent2_should_reply",
    "agent2_email_id",
    "agent2_thread_id",

    "prediction",
    "result",
    "correct",
    "error",
]


def write_results(
    path: Path,
    rows: list[dict],
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=CSV_FIELDS,
        )

        writer.writeheader()
        writer.writerows(rows)


# ============================================================
# DISPLAY PER BATCH
# ============================================================

def print_batch_results(
    rows: list[dict],
) -> None:

    print()
    print("-" * 68)
    print("BATCH RESULTS")
    print("-" * 68)

    for row in rows:

        icon = (
            "✅"
            if row["correct"]
            else "❌"
        )

        print(
            f"{row['id']:<10} "
            f"GT={row['ground_truth']}  "
            f"A1={row['agent1_is_human']}  "
            f"A2={row['agent2_should_reply']}  "
            f"PRED={row['prediction']}  "
            f"{row['result']:<2} "
            f"{icon}"
        )


# ============================================================
# ARGUMENTS
# ============================================================

def parse_args() -> argparse.Namespace:

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only evaluate N samples.",
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=5,
        help="Agent 1 batch size.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Dataset shuffle seed.",
    )

    parser.add_argument(
        "--dataset",
        type=Path,
        default=DATASET_PATH,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
    )

    parser.add_argument(
        "--summary",
        type=Path,
        default=DEFAULT_SUMMARY,
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
    )

    return parser.parse_args()


# ============================================================
# MAIN
# ============================================================

def main() -> int:

    args = parse_args()

    if args.batch_size < 1:
        raise ValueError(
            "--batch-size must be >= 1"
        )

    if (
        args.output.exists()
        and not args.overwrite
    ):
        raise FileExistsError(
            f"{args.output} already exists.\n"
            "Use --overwrite to replace it."
        )

    samples = load_dataset(
        args.dataset,
        args.seed,
    )

    if args.limit is not None:
        samples = samples[:args.limit]

    total_reply = sum(
        sample["ground_truth"]
        for sample in samples
    )

    total_no_reply = (
        len(samples) - total_reply
    )

    print("=" * 68)
    print(
        "EMAIL AUTO RESPONDER "
        "- AGENT 1 + AGENT 2 EVALUATION"
    )
    print("=" * 68)

    print(
        f"Dataset             : {args.dataset}"
    )
    print(
        f"Samples             : {len(samples)}"
    )
    print(
        f"Ground truth reply  : {total_reply}"
    )
    print(
        f"Ground truth no-reply: {total_no_reply}"
    )
    print(
        f"Agent 1 batch size  : {args.batch_size}"
    )
    print(
        f"Seed                : {args.seed}"
    )

    print()
    print("Gmail inbox API     : BYPASSED")
    print("Gmail thread API    : BYPASSED")
    print("Gmail draft creation: BYPASSED")
    print("Agent 1             : REAL")
    print("Agent 2             : REAL")
    print("Agent 3             : NOT USED")
    print("Ollama              : REAL")

    pipeline = EmailFilterCrew()

    all_rows = []

    started = time.time()

    batches = list(
        chunks(
            samples,
            args.batch_size,
        )
    )

    for batch_index, batch in enumerate(
        batches,
        start=1,
    ):

        print()
        print("=" * 68)

        print(
            f"BATCH {batch_index}/{len(batches)} "
            f"| {len(batch)} emails"
        )

        print("=" * 68)

        for sample in batch:
            print(
                f"{sample['id']:<10} "
                f"{sample['category']:<25} "
                f"GT={sample['ground_truth']}"
            )

        rows = evaluate_batch(
            batch,
            pipeline,
        )

        all_rows.extend(rows)

        print_batch_results(rows)

        batch_metrics = compute_metrics(
            rows
        )

        print_metrics(
            batch_metrics,
            title=(
                f"BATCH {batch_index} METRICS"
            ),
        )

        cumulative = compute_metrics(
            all_rows
        )

        print_metrics(
            cumulative,
            title=(
                f"CUMULATIVE AFTER "
                f"BATCH {batch_index}"
            ),
        )

    elapsed = time.time() - started

    # ========================================================
    # SAVE
    # ========================================================

    write_results(
        args.output,
        all_rows,
    )

    final_metrics = compute_metrics(
        all_rows
    )

    final_metrics[
        "batch_size"
    ] = args.batch_size

    final_metrics[
        "seed"
    ] = args.seed

    final_metrics[
        "elapsed_seconds"
    ] = elapsed

    error_count = sum(
        bool(row["error"])
        for row in all_rows
    )

    final_metrics[
        "errors"
    ] = error_count

    save_summary(
        args.summary,
        final_metrics,
    )

    # ========================================================
    # FINAL RESULT
    # ========================================================

    print_metrics(
        final_metrics,
        title="FINAL END-TO-END RESULT",
    )
    print(
        f"\nErrors                : "
        f"{error_count}"
    )
    print(
        f"Per-email results     : "
        f"{args.output}"
    )
    print(
        f"Summary               : "
        f"{args.summary}"
    )
    print(
        f"Elapsed               : "
        f"{elapsed:.1f}s "
        f"({elapsed / 60:.2f} min)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())