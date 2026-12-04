import csv
from pathlib import Path
from collections import Counter


# ============================================================
# 1. PATH
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = PROJECT_ROOT / "data" / "dataset.csv"


# ============================================================
# 2. CẤU HÌNH DATASET
# ============================================================

REQUIRED_COLUMNS = [
    "id",
    "category",
    "sender",
    "subject",
    "body",
    "should_reply",
    "reply_type",
    "difficulty",
]

VALID_REPLY_TYPES = {
    "normal_reply",
    "request_acknowledgement",
    "none",
}

VALID_DIFFICULTIES = {
    "easy",
    "medium",
    "hard",
}


# ============================================================
# 3. LOAD CSV
# ============================================================

def load_dataset():

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Không tìm thấy dataset:\n{DATASET_PATH}"
        )

    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        columns = reader.fieldnames

        rows = list(reader)

    return columns, rows


# ============================================================
# 4. CHECK COLUMNS
# ============================================================

def check_columns(columns):

    print("\n=== 1. CHECK COLUMNS ===")

    missing = [
        column
        for column in REQUIRED_COLUMNS
        if column not in columns
    ]

    if missing:

        print("❌ Thiếu cột:")

        for column in missing:
            print(f"   - {column}")

        return False

    print("✅ Đầy đủ các cột cần thiết.")

    return True


# ============================================================
# 5. TOTAL EMAILS
# ============================================================

def check_total(rows):

    print("\n=== 2. TOTAL EMAILS ===")

    total = len(rows)

    print(f"Total emails: {total}")

    if total == 50:
        print("✅ Dataset có đúng 50 email.")
    else:
        print(
            f"⚠️ Dataset hiện có {total} email, "
            "mong muốn là 50."
        )


# ============================================================
# 6. DUPLICATE ID
# ============================================================

def check_duplicate_ids(rows):

    print("\n=== 3. DUPLICATE IDs ===")

    ids = [
        row["id"].strip()
        for row in rows
    ]

    counts = Counter(ids)

    duplicates = [
        email_id
        for email_id, count in counts.items()
        if count > 1
    ]

    if not duplicates:
        print("✅ Không có ID bị trùng.")
        return

    print("❌ Có ID bị trùng:")

    for email_id in duplicates:
        print(f"   - {email_id}")


# ============================================================
# 7. MISSING VALUES
# ============================================================

def check_missing_values(rows):

    print("\n=== 4. MISSING VALUES ===")

    missing = Counter()

    for row in rows:

        for column in REQUIRED_COLUMNS:

            value = row.get(column)

            if value is None or value.strip() == "":
                missing[column] += 1

    if not missing:
        print("✅ Không có giá trị bị thiếu.")
        return

    print("❌ Có giá trị bị thiếu:")

    for column, count in missing.items():
        print(
            f"   {column}: {count}"
        )


# ============================================================
# 8. SHOULD_REPLY
# ============================================================

def check_should_reply(rows):

    print("\n=== 5. SHOULD_REPLY ===")

    values = [
        row["should_reply"].strip()
        for row in rows
    ]

    counts = Counter(values)

    print(f"0 : {counts.get('0', 0)}")
    print(f"1 : {counts.get('1', 0)}")

    invalid = [
        row["id"]
        for row in rows
        if row["should_reply"].strip()
        not in {"0", "1"}
    ]

    if not invalid:
        print("✅ should_reply chỉ chứa 0 hoặc 1.")
        return

    print("❌ should_reply không hợp lệ:")

    for email_id in invalid:
        print(f"   - {email_id}")


# ============================================================
# 9. REPLY TYPE
# ============================================================

def check_reply_type(rows):

    print("\n=== 6. REPLY_TYPE ===")

    values = [
        row["reply_type"].strip()
        for row in rows
    ]

    counts = Counter(values)

    for reply_type, count in counts.items():
        print(
            f"{reply_type:<25}: {count}"
        )

    invalid = [
        row["id"]
        for row in rows
        if row["reply_type"].strip()
        not in VALID_REPLY_TYPES
    ]

    if not invalid:
        print("✅ Tất cả reply_type hợp lệ.")
        return

    print("❌ reply_type không hợp lệ:")

    for email_id in invalid:
        print(f"   - {email_id}")


# ============================================================
# 10. LABEL LOGIC
# ============================================================

def check_label_logic(rows):

    print("\n=== 7. LABEL LOGIC ===")

    errors = []

    for row in rows:

        email_id = row["id"].strip()

        should_reply = row[
            "should_reply"
        ].strip()

        reply_type = row[
            "reply_type"
        ].strip()

        # Nếu không cần reply
        # thì reply_type phải là none
        if (
            should_reply == "0"
            and reply_type != "none"
        ):
            errors.append(
                (
                    email_id,
                    should_reply,
                    reply_type,
                )
            )

        # Nếu cần reply
        # thì reply_type không được none
        if (
            should_reply == "1"
            and reply_type == "none"
        ):
            errors.append(
                (
                    email_id,
                    should_reply,
                    reply_type,
                )
            )

    if not errors:

        print(
            "✅ should_reply và reply_type "
            "khớp logic."
        )

        return

    print("❌ Có label sai logic:")

    for (
        email_id,
        should_reply,
        reply_type,
    ) in errors:

        print(
            f"   {email_id}: "
            f"should_reply={should_reply}, "
            f"reply_type={reply_type}"
        )


# ============================================================
# 11. DIFFICULTY
# ============================================================

def check_difficulty(rows):

    print("\n=== 8. DIFFICULTY ===")

    values = [
        row["difficulty"].strip()
        for row in rows
    ]

    counts = Counter(values)

    for difficulty, count in counts.items():
        print(
            f"{difficulty:<10}: {count}"
        )

    invalid = [
        row["id"]
        for row in rows
        if row["difficulty"].strip()
        not in VALID_DIFFICULTIES
    ]

    if not invalid:
        print("✅ Tất cả difficulty hợp lệ.")
        return

    print("❌ Difficulty không hợp lệ:")

    for email_id in invalid:
        print(f"   - {email_id}")


# ============================================================
# 12. CATEGORY DISTRIBUTION
# ============================================================

def show_categories(rows):

    print("\n=== 9. CATEGORY DISTRIBUTION ===")

    categories = [
        row["category"].strip()
        for row in rows
    ]

    counts = Counter(categories)

    for category in sorted(counts):

        print(
            f"{category:<25}: "
            f"{counts[category]}"
        )

    print(
        f"\nTotal categories: "
        f"{len(counts)}"
    )


# ============================================================
# 13. REPLY DISTRIBUTION
# ============================================================

def show_reply_distribution(rows):

    print("\n=== 10. REPLY DISTRIBUTION ===")

    reply = sum(
        row["should_reply"].strip() == "1"
        for row in rows
    )

    no_reply = sum(
        row["should_reply"].strip() == "0"
        for row in rows
    )

    print(f"Reply    : {reply}")
    print(f"No reply : {no_reply}")
    print(f"Total    : {len(rows)}")

    if reply == 25 and no_reply == 25:
        print(
            "✅ Dataset cân bằng 25 / 25."
        )
    else:
        print(
            "⚠️ Dataset chưa cân bằng "
            "25 reply / 25 no-reply."
        )


# ============================================================
# 14. SHOW SAMPLE
# ============================================================

def show_samples(rows):

    print("\n=== 11. SAMPLE EMAILS ===")

    print(
        f"{'ID':<10}"
        f"{'CATEGORY':<25}"
        f"{'REPLY':<8}"
        f"REPLY TYPE"
    )

    print("-" * 75)

    for row in rows[:10]:

        print(
            f"{row['id']:<10}"
            f"{row['category']:<25}"
            f"{row['should_reply']:<8}"
            f"{row['reply_type']}"
        )


# ============================================================
# 15. MAIN
# ============================================================

def main():

    print("=" * 70)

    print(
        "EMAIL AUTO RESPONDER - "
        "DATASET CHECK"
    )

    print("=" * 70)

    print(
        f"\nDataset path:\n"
        f"{DATASET_PATH}"
    )

    columns, rows = load_dataset()

    if not check_columns(columns):
        return

    check_total(rows)

    check_duplicate_ids(rows)

    check_missing_values(rows)

    check_should_reply(rows)

    check_reply_type(rows)

    check_label_logic(rows)

    check_difficulty(rows)

    show_categories(rows)

    show_reply_distribution(rows)

    show_samples(rows)

    print("\n" + "=" * 70)

    print("DATASET CHECK COMPLETED")

    print("=" * 70)


if __name__ == "__main__":
    main()