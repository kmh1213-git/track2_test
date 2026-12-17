"""기능 ID · 매핑(notes/FEATURE_MAP.md) · 테스트 주석 · 함수 이름이 서로 어긋나지 않는지 검사한다.

테스트 바로 위에는 주석 두 줄이 있다(CLAUDE.md 「이름 규칙」).

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    # 경우: 영업 3 · 4 + 휴업 10 → 「7개」 / 영업 0 + 휴업 5 → 「품절」
    def test_r4_stock_sums_open_stores_only(self): ...

잡는 것
  - 주석 두 줄이 없거나 형식이 틀렸다(경우 줄에는 「입력 → 정답」이 있어야 한다)
  - ID 형식, F-ID와 T-ID의 영역 · 번호가 서로 다르다, T-ID가 중복이다
  - 괄호 안 번호(R4)와 함수 이름(test_r4_…)이 다르다, 검증 기준 표에 없는 번호다
  - 기능 이름이 검증 기준 표의 문구와 다르다, 기능 번호가 표 순서(지킬 기능 → 재현 테스트)와 다르다
  - 매핑에 없는 테스트가 있다, 매핑의 T-ID가 테스트에 없다
  - 매핑의 함수 이름 · 경우 · 기능 ID · 기능 이름 · 검증 기준 번호가 테스트 주석과 다르다
테스트 칸이 빈 매핑 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.

문제마다 검사할 테스트 파일은 PROBLEM_TESTS에 적는다. 이 모듈은 앱 코드가 아니라 테스트 도구다.
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]

PROBLEM_TESTS = {
    1: ["catalog/tests/test_1_features.py", "catalog/tests/test_1_problem.py", "catalog/tests/test_smoke.py"],
    # 문제 2 · 3은 3단계(기능 중심 테스트)에서 테스트 파일이 생긴다. 아직 없는 파일은 건너뛴다.
    2: ["catalog/tests/test_2_features.py", "catalog/tests/test_2_problem.py"],
    3: ["reservations/tests/test_3_features.py", "reservations/tests/test_3_problem.py"],
}

DOMAINS = {"CATALOG", "PRICING", "PICKUP", "COMMON"}
COMMON_LABEL = "공통"  # 검증 기준 번호가 없는 공통 기능(화면 열림 등)의 번호 자리

F_ID = re.compile(r"F-([A-Z]+)-(\d{3})")
T_ID = re.compile(r"T-([A-Z]+)-(\d{3})-(FUNC|REG|INT|PERF)-(\d{3})")
DEF = re.compile(r"^\s*def (test_\w+)\(")
FEATURE_LINE = re.compile(r"^\s*# 기능: (?P<name>.+?) \((?P<label>[^()]+)\) · (?P<fid>\S+) · (?P<tid>\S+)\s*$")
CASE_LINE = re.compile(r"^\s*# 경우: (?P<case>.+?)\s*$")
ENTRY = re.compile(r"(?P<tid>T-\S+) → (?P<func>test_\w+) \((?P<case>.+)\)")
CONTRACT_ROW = re.compile(r"\|\s*([A-Z]+\d*)\s*\|\s*([^|]+?)\s*\|")


def parse_contract(text):
    """검증 기준의 「지킬 기능」 · 「재현 테스트」 표 → ({번호: 문구}, {번호: 문구})."""
    sections = {"지킬 기능": {}, "재현 테스트": {}}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = next((name for name in sections if line[3:].startswith(name)), None)
            continue
        row = CONTRACT_ROW.match(line)
        if row and current in sections:
            sections[current][row.group(1)] = row.group(2).replace("`", "")
    return sections["지킬 기능"], sections["재현 테스트"]


def parse_mapping(text):
    """매핑 파일의 「## 문제 N」 표 → {N: [행]}. 행 = {fid, name, code, entries, label}."""
    rows_by_problem, problem = {}, None
    for line in text.splitlines():
        heading = re.match(r"^## 문제 (\d+)", line)
        if heading:
            problem = int(heading.group(1))
            continue
        if problem is None or not line.startswith("| F-"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            rows_by_problem.setdefault(problem, []).append({"fid": cells[0], "bad": line})
            continue
        entries = [e.strip() for e in cells[3].split("<br>") if e.strip()]
        rows_by_problem.setdefault(problem, []).append(
            {"fid": cells[0], "name": cells[1], "code": cells[2], "entries": entries, "label": cells[4]}
        )
    return rows_by_problem


def _read_tests(tests):
    """테스트 파일 글 → ({T-ID: 정보}, 오류 목록). 함수마다 바로 위 두 줄 주석을 읽는다."""
    found, errors = {}, []
    for path, text in tests.items():
        lines = text.splitlines()
        for i, line in enumerate(lines):
            m = DEF.match(line)
            if not m:
                continue
            func, where = m.group(1), f"{path}:{i + 1} {m.group(1)}"
            feat = FEATURE_LINE.match(lines[i - 2]) if i >= 2 else None
            case = CASE_LINE.match(lines[i - 1]) if i >= 1 else None
            if not feat:
                errors.append(f"{where}: 바로 위 둘째 줄에 「# 기능: 이름 (번호) · F-… · T-…」 주석이 없거나 형식이 틀렸다")
            if not case:
                errors.append(f"{where}: 바로 위 줄에 「# 경우: 입력 → 정답」 주석이 없다(경우 줄 없음)")
            elif " → " not in case.group("case"):
                errors.append(f"{where}: 「# 경우:」 줄에 「입력 → 정답」 꼴의 ' → '가 없다")
            if not feat:
                continue
            info = {
                "where": where, "func": func, "name": feat.group("name"), "label": feat.group("label"),
                "fid": feat.group("fid"), "tid": feat.group("tid"), "case": case.group("case") if case else None,
            }
            if info["tid"] in found:
                errors.append(f"{where}: T-ID {info['tid']}가 중복이다(먼저 쓴 곳 {found[info['tid']]['where']})")
            else:
                found[info["tid"]] = info
    return found, errors


def _check_ids(info, features, repro, errors):
    where, fid, tid, label = info["where"], info["fid"], info["tid"], info["label"]
    f, t = F_ID.fullmatch(fid), T_ID.fullmatch(tid)
    if not f:
        errors.append(f"{where}: 기능 ID 「{fid}」가 F-{{영역}}-{{NNN}} 형식이 아니다")
    if not t:
        errors.append(f"{where}: 테스트 ID 「{tid}」가 T-{{영역}}-{{NNN}}-{{종류}}-{{NNN}} 형식이 아니다")
    if f and f.group(1) not in DOMAINS:
        errors.append(f"{where}: 영역 「{f.group(1)}」은 {sorted(DOMAINS)} 중 하나여야 한다")
    if f and t and (f.group(1), f.group(2)) != (t.group(1), t.group(2)):
        errors.append(f"{where}: 기능 ID {fid}와 테스트 ID {tid}의 영역 · 번호가 다르다")
    if re.fullmatch(r"[A-Z]+\d*", label):  # 검증 기준 표 파서(CONTRACT_ROW)와 같다: R4 · P4 · RP6 · OK · PRIO
        prefix = re.match(r"test_([a-z]+\d*)_", info["func"])
        if not prefix or prefix.group(1).upper() != label:
            errors.append(f"{where}: 함수 이름의 번호와 주석의 ({label})가 다르다(함수 이름은 test_{label.lower()}_ 로 시작해야 한다)")
        table = features if label in features else repro if label in repro else None
        if table is None:
            errors.append(f"{where}: 번호 {label}가 검증 기준의 「지킬 기능」 · 「재현 테스트」 표에 없다")
            return
        if info["name"] != table[label]:
            errors.append(f"{where}: 기능 이름이 검증 기준 표의 문구와 다르다(표: 「{table[label]}」)")
        order = [*features, *repro]
        if f and int(f.group(2)) != order.index(label) + 1:
            errors.append(f"{where}: 기능 번호 {f.group(2)}가 표 순서와 다르다({label}는 {order.index(label) + 1:03d}번)")
        kind = "FUNC" if label in features else "REG"
        if t and t.group(3) != kind:
            errors.append(f"{where}: {label}는 {'지킬 기능' if kind == 'FUNC' else '재현 테스트'} 표의 번호라 종류가 {kind}여야 한다")
    elif label == COMMON_LABEL:
        if f and f.group(1) != "COMMON":
            errors.append(f"{where}: ({COMMON_LABEL}) 기능은 영역이 COMMON이어야 한다")
    else:
        errors.append(f"{where}: 괄호 안은 검증 기준 번호(R4 …) 또는 「{COMMON_LABEL}」이어야 한다: ({label})")


def check(tests, mapping, contract, problem):
    """글 세 가지(테스트 파일들 · 매핑 · 검증 기준)를 맞춰 본다. 어긋난 곳을 한국어 문장 목록으로 돌려준다(없으면 빈 목록)."""
    features, repro = parse_contract(contract)
    found, errors = _read_tests(tests)
    for info in found.values():
        _check_ids(info, features, repro, errors)

    # 같은 기능 ID를 쓰는 테스트끼리 기능 이름 · 번호가 같아야 한다
    by_feature = {}
    for info in found.values():
        by_feature.setdefault(info["fid"], set()).add((info["name"], info["label"]))
    for fid, variants in by_feature.items():
        if len(variants) > 1:
            errors.append(f"{fid}: 같은 기능 ID인데 테스트마다 기능 이름 · 번호가 다르다: {sorted(variants)}")

    rows = parse_mapping(mapping).get(problem, [])
    seen_rows, mapped = set(), set()
    for row in rows:
        if "bad" in row:
            errors.append(f"매핑 행의 칸이 다섯 개(기능 ID · 기능 · 코드 · 테스트 · 검증 기준 번호)가 아니다: {row['bad']}")
            continue
        fid = row["fid"]
        if not F_ID.fullmatch(fid):
            errors.append(f"매핑 {fid}: 기능 ID 형식이 F-{{영역}}-{{NNN}}이 아니다")
        if fid in seen_rows:
            errors.append(f"매핑 {fid}: 기능 ID가 두 행에 있다")
        seen_rows.add(fid)
        for entry in row["entries"]:  # 테스트 칸이 빈 행은 반복이 돌지 않아 건너뛴다
            em = ENTRY.fullmatch(entry)
            if not em:
                errors.append(f"매핑 {fid}: 테스트 칸 「{entry}」가 「T-… → test_… (경우 → 정답)」 형식이 아니다")
                continue
            tid, func, case = em.group("tid"), em.group("func"), em.group("case")
            mapped.add(tid)
            info = found.get(tid)
            if info is None:
                errors.append(f"매핑 {fid}: {tid}가 테스트 주석에 없다")
                continue
            if info["func"] != func:
                errors.append(f"매핑 {tid}: 함수 이름이 테스트와 다르다(매핑 {func} · 테스트 {info['func']})")
            if info["case"] != case:
                errors.append(f"매핑 {tid}: 경우 · 정답이 테스트 주석과 다르다(매핑 「{case}」 · 주석 「{info['case']}」)")
            if info["fid"] != fid:
                errors.append(f"매핑 {tid}: 기능 ID가 다르다(매핑 행 {fid} · 테스트 주석 {info['fid']})")
            if info["name"] != row["name"]:
                errors.append(f"매핑 {tid}: 기능 이름이 테스트 주석과 다르다(매핑 「{row['name']}」 · 주석 「{info['name']}」)")
            if info["label"] != row["label"]:
                errors.append(f"매핑 {tid}: 검증 기준 번호가 다르다(매핑 {row['label']} · 주석 {info['label']})")
    for tid, info in found.items():
        if tid not in mapped:
            errors.append(f"{info['where']}: {tid}가 notes/FEATURE_MAP.md 문제 {problem} 표에 없다(매핑에 없다)")
    return errors


def check_problem(problem):
    """저장소의 실제 파일로 문제 N을 검사한다."""
    if problem not in PROBLEM_TESTS:
        raise ValueError(f"문제 {problem}의 테스트 파일이 PROBLEM_TESTS에 없다")
    # 아직 만들지 않은 테스트 파일은 건너뛴다(그 문제의 3단계 전)
    tests = {rel: (APP / rel).read_text(encoding="utf-8") for rel in PROBLEM_TESTS[problem] if (APP / rel).exists()}
    mapping = (APP / "notes" / "FEATURE_MAP.md").read_text(encoding="utf-8")
    contract = (APP / "harness" / f"CONTRACT-{problem}.md").read_text(encoding="utf-8")
    return check(tests, mapping, contract, problem)
