from pathlib import Path
import frontmatter
import sys

CONTENT_DIR = Path("content")

REQUIRED_FIELDS = ["title", "slug", "status", "type"]

VALID_STATUSES = {"draft", "publish", "pending", "private"}
VALID_TYPES = {"post", "page"}

def validate_file(path: Path) -> list[str]:
    errors = []

    try:
        post = frontmatter.load(path)
    except Exception as e:
        return [f"{path}: Could not parse frontmatter: {e}"]

    for field in REQUIRED_FIELDS:
        if field not in post.metadata or not str(post.metadata[field]).strip():
            errors.append(f"{path}: Missing required field: {field}")

    status = post.metadata.get("status")
    if status and status not in VALID_STATUSES:
        errors.append(
            f"{path}: Invalid status '{status}'. "
            f"Expected one of: {', '.join(sorted(VALID_STATUSES))}"
        )

    content_type = post.metadata.get("type")
    if content_type and content_type not in VALID_TYPES:
        errors.append(
            f"{path}: Invalid type '{content_type}'. "
            f"Expected one of: {', '.join(sorted(VALID_TYPES))}"
        )

    return errors

def main():
    md_files = list(CONTENT_DIR.glob("*.md"))

    if not md_files:
        print("No Markdown files found in content/.")
        return 0

    all_errors = []
    for md_file in md_files:
        all_errors.extend(validate_file(md_file))

    if all_errors:
        print("Metadata validation failed:")
        for error in all_errors:
            print(f"- {error}")
        return 1

    print(f"Metadata validation passed for {len(md_files)} file(s).")
    return 0

if __name__ == "__main__":
    sys.exit(main())
