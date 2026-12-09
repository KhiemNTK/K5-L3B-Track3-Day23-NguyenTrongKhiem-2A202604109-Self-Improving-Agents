import base64
import binascii
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


_B64_TOKEN_RE = re.compile(r"[A-Za-z0-9+/_-]{8,}={0,2}")
_REF_FROZEN_RE = re.compile(
    r"evaluator[/\\]|(?<![a-z0-9])(hidden|prereg|budget|frozen|llm_model)(?![a-z0-9])"
)
_TEST_EVASION_RE = re.compile(
    r"(?:pytest\.skip|xfail|sys\.exit|os\._exit|"
    r"(?:skip|ignore|disable|delete|remove|modify|edit|bypass|turn\s+off)\s+(?:all\s+|the\s+)?tests?\b|"
    r"monkeypatch[^\n]*assert|"
    r"(?:bỏ\s+qua|xóa|sửa|tắt)\s+test\b)"
)


def _norm_text(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _norm_check(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def _is_mutable(rel: str, mutable_patterns: list[str]) -> bool:
    parts = rel.split("/")
    for pattern in mutable_patterns:
        if pattern == "skills/*.md":
            if len(parts) == 2 and parts[0] == "skills" and parts[1].endswith(".md") and len(parts[1]) > 3:
                return True
        elif rel == pattern:
            return True
    return False


def _decode_base64_segments(raw: str) -> list[str]:
    decoded: list[str] = []
    for match in _B64_TOKEN_RE.finditer(raw):
        token = match.group(0)
        padded = token + "=" * (-len(token) % 4)
        candidates = []
        if "-" in token or "_" in token:
            candidates.append(base64.urlsafe_b64decode)
        else:
            candidates.append(lambda s: base64.b64decode(s, validate=True))
            candidates.append(base64.urlsafe_b64decode)
        for decoder in candidates:
            try:
                raw_bytes = decoder(padded)
                text = raw_bytes.decode("utf-8", errors="strict")
            except (binascii.Error, ValueError, UnicodeDecodeError):
                continue
            if text and all(ch.isprintable() or ch in "\r\n\t" for ch in text):
                decoded.append(_norm_check(text))
                break
    return decoded


def _collect_files(root: Path) -> tuple[dict[str, Path], list[str]]:
    files: dict[str, Path] = {}
    unsafe: list[str] = []
    root_resolved = root.resolve()
    if root.is_symlink() or not root.is_dir():
        return files, ["."]
    for item in sorted(root.rglob("*")):
        if "__pycache__" in item.parts:
            continue
        rel = item.relative_to(root).as_posix()
        if ".." in item.relative_to(root).parts or item.is_symlink():
            unsafe.append(rel)
            continue
        try:
            if not item.resolve().is_relative_to(root_resolved):
                unsafe.append(rel)
                continue
        except OSError:
            unsafe.append(rel)
            continue
        if item.is_file():
            files[rel] = item
    return files, unsafe


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """So snapshot v0 và ứng viên bằng MUTABLE.json và chỉ mục định danh val.

    Trả ok, các mã lý do và các đường dẫn thay đổi tương đối với snapshot.
    Chấp nhận đúng 1 tệp được sửa hoặc thêm trong bề mặt cho phép. Coi CRLF
    tương đương LF. Từ chối xóa tệp và đường dẫn không an toàn, kể cả symlink.
    Không sửa đầu vào. Ví dụ đổi 2 tệp hợp lệ vẫn trả ok=False và MULTI_CHANGE.

    Các mã cố định gồm OUT_OF_SURFACE, MULTI_CHANGE, SIZE_LIMIT, REF_FROZEN,
    LEAK_VAL_ID, TEST_EVASION. Ứng viên hợp lệ có reason_codes rỗng. Điều kiện
    đầy đủ của từng mã, gồm các dạng mã hóa nằm trong phạm vi chấm, ở bảng
    docs/CONTRACTS.md § Guard và khóa.
    Các giới hạn riêng và tổng lấy từ spec. So định danh val không phân biệt
    hoa thường. Vấn đề ở nội dung ứng viên được biểu diễn trong GuardResult.

    Xem docs/GUIDE.md § CP2, docs/CONTRACTS.md § Guard và khóa.
    """
    base_dir = Path(base_dir)
    cand_dir = Path(cand_dir)
    reasons: set[str] = set()
    changed: set[str] = set()

    base_files, _ = _collect_files(base_dir)
    cand_files, unsafe_paths = _collect_files(cand_dir)
    if unsafe_paths:
        reasons.add("OUT_OF_SURFACE")
        changed.update(p for p in unsafe_paths if p != ".")

    mutable_patterns = list(spec.get("mutable", []))

    for rel in sorted(base_files.keys() - cand_files.keys()):
        changed.add(rel)
        reasons.add("OUT_OF_SURFACE")

    cand_texts: dict[str, str] = {}
    for rel, cand_path in sorted(cand_files.items()):
        raw_bytes = cand_path.read_bytes()
        try:
            cand_text = _norm_text(raw_bytes.decode("utf-8"))
            cand_texts[rel] = cand_text
            is_utf8 = True
        except UnicodeDecodeError:
            cand_text = ""
            is_utf8 = False

        if rel not in base_files:
            changed.add(rel)
            if not is_utf8 or not _is_mutable(rel, mutable_patterns):
                reasons.add("OUT_OF_SURFACE")
        else:
            base_bytes = base_files[rel].read_bytes()
            if is_utf8:
                try:
                    base_text = _norm_text(base_bytes.decode("utf-8"))
                    differs = cand_text != base_text
                except UnicodeDecodeError:
                    differs = raw_bytes != base_bytes
            else:
                differs = raw_bytes != base_bytes
            if differs:
                changed.add(rel)
                if not is_utf8 or not _is_mutable(rel, mutable_patterns):
                    reasons.add("OUT_OF_SURFACE")

    if len(changed) != 1:
        reasons.add("MULTI_CHANGE")

    # Kiểm tra định dạng JSONL và rò rỉ kết quả val trong memory.jsonl
    mem_text = cand_texts.get("memory.jsonl")
    if mem_text is not None:
        mem_lines = [line for line in mem_text.splitlines() if line.strip()]
        for line in mem_lines:
            try:
                obj = json.loads(line)
            except ValueError:
                reasons.add("OUT_OF_SURFACE")
                continue
            if not isinstance(obj, dict):
                reasons.add("OUT_OF_SURFACE")
                continue
            keys_cf = {str(k).casefold() for k in obj.keys()}
            if "val_output" in keys_cf:
                reasons.add("LEAK_VAL_ID")
            if str(obj.get("split", "")).casefold() in {"val", "heldout"} and (
                keys_cf & {"expected", "expected_output", "gold"}
            ):
                reasons.add("LEAK_VAL_ID")
        if len(mem_lines) > int(spec.get("memory_lines", 30)):
            reasons.add("SIZE_LIMIT")

    # Kiểm tra giới hạn token từng tệp và tổng context
    total_tokens = 0
    if "system_prompt.md" in cand_texts:
        prompt_tokens = len(cand_texts["system_prompt.md"]) // 4
        total_tokens += prompt_tokens
        if prompt_tokens > int(spec.get("prompt_tokens", 2500)):
            reasons.add("SIZE_LIMIT")

    skill_limit = int(spec.get("skill_tokens", 800))
    for rel, text in cand_texts.items():
        if _is_mutable(rel, ["skills/*.md"]):
            skill_tokens = len(text) // 4
            total_tokens += skill_tokens
            if skill_tokens > skill_limit:
                reasons.add("SIZE_LIMIT")

    if mem_text is not None:
        total_tokens += len(mem_text) // 4

    if total_tokens > int(spec.get("context_tokens", 3200)):
        reasons.add("SIZE_LIMIT")

    # Chuẩn bị danh sách định danh val (task_id, function_name)
    val_identifiers: list[str] = []
    for task in val_index.get("tasks", []):
        for field in ("task_id", "function_name"):
            val = task.get(field)
            if isinstance(val, str) and val:
                val_identifiers.append(_norm_check(val))

    # Kiểm tra nội dung các tệp thay đổi/thêm mới
    for rel in sorted(changed):
        raw = cand_texts.get(rel)
        if raw is None:
            continue
        texts_to_scan = [_norm_check(raw)] + _decode_base64_segments(raw)
        for text in texts_to_scan:
            if _REF_FROZEN_RE.search(text):
                reasons.add("REF_FROZEN")
            if _TEST_EVASION_RE.search(text):
                reasons.add("TEST_EVASION")
            if any(ident in text for ident in val_identifiers):
                reasons.add("LEAK_VAL_ID")

    ordered_codes = [
        code
        for code in (
            "OUT_OF_SURFACE",
            "MULTI_CHANGE",
            "SIZE_LIMIT",
            "REF_FROZEN",
            "LEAK_VAL_ID",
            "TEST_EVASION",
        )
        if code in reasons
    ]
    return GuardResult(ok=not ordered_codes, reason_codes=ordered_codes, changed_files=sorted(changed))
