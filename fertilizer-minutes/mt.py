#!/usr/bin/env python3
"""비료 미팅록 보조 스크립트.
clean  <in> [out] : 녹취록 정리(타임스탬프·추임새·중복 줄 제거) -> 읽을 분량 축소
fix    <in> [out] : 작성한 면담록의 용어·단위·형식을 규칙대로 자동 교정
check  <in>       : 남은 규칙 위반을 경고로 출력 (교정 후 점검용)
"""
import re, sys

TERMS = [(r"\bUrea\b", "요소"), (r"\bAMSUL\b|Ammonium Sulfate", "암설"), (r"\bAmmonia\b", "암모니아"),
         (r"\bPotash\b|염화가리", "MOP"), (r"Rock Phosphate", "인광석"), (r"Sulfuric Acid", "황산"),
         (r"\bSulfur\b", "유황"), (r"\bGranular\b", "입상"), (r"\bPrilled\b", "분상"),
         (r"\bCompacted\b", "컴팩"), (r"Water-soluble Fertilizer", "수용성 비료"),
         (r"인산계", "인산질"), (r"질소계", "질소질"), (r"가리계", "가리질"),
         (r"Samsung C&T|삼성물산", "당사")]
ITEMS = "요소|암설|암모니아|MOP|SOP|DAP|MAP|TSP|SSP|NPK|NPS|인광석|황산|유황|비료"
FILLER = r"(?<![가-힣])(음+|어+|아+|그+|뭐|저기|이제|약간|막)(?=[\s,.]|$)"

def mt(n):  # 톤 수 -> 만톤/천톤
    n = int(n.replace(",", ""))
    if n >= 10000 and n % 10000 == 0: return f"{n//10000:,}만톤"
    if n >= 1000 and n % 1000 == 0: return f"{n//1000:,}천톤"
    return f"{n:,}톤"

def fix(t):
    for a, b in TERMS: t = re.sub(a, b, t, flags=re.I)
    t = re.sub(r"([가-힣]{2,6})산(\s*(?:" + ITEMS + r"))", r"\1품\2", t)     # 중국산 요소 -> 중국품 요소
    t = re.sub(r"(?:USD|US\$|\$)\s?([\d,.]+)\s?/\s?(?:MT|mt|톤)", r"$\1/톤", t)
    t = re.sub(r"([\d,]{4,})\s?(?:MT|mt|M/T)\b", lambda m: mt(m.group(1)), t)
    t = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m.group(1) or m.group(2), t)  # 굵게 제거
    t = re.sub(r"(?m)^\s*[·•*]\s*", "- ", t)                                      # 글머리표 통일
    t = re.sub(r"(?m)^\s+-\s", "- ", t)                                           # 들여쓰기 제거
    t = re.sub(r"(?m)^\s*(-{3,}|={3,}|_{3,})\s*$\n?", "", t)                      # 구분선 제거
    return re.sub(r"\n{3,}", "\n\n", t).strip() + "\n"

def check(t):
    w = []
    for i, l in enumerate(t.splitlines(), 1):
        if re.search(r"\$[\d,]", l) and not re.search(r"FOB|CFR|CIF|CPT|DAP\s?(조건|기준)", l):
            w.append(f"{i}행: 가격에 FOB/CFR 기준 없음(원문에도 없으면 무시) -> {l.strip()[:60]}")
        if re.search(r"[가-힣]산\s*(" + ITEMS + ")", l): w.append(f"{i}행: 원산지 '산' 표기 -> {l.strip()[:60]}")
        if re.search(r"[A-Za-z]{4,}", l) and re.search(r"\b(Urea|Potash|AMSUL|Ammonia)\b", l, re.I):
            w.append(f"{i}행: 영문 품목명 남음")
        if l.strip() and not re.match(r"\s*(□|-|\[면담록|\[)", l) and not l.startswith("```"):
            w.append(f"{i}행: '□'/'-'로 시작하지 않음 -> {l.strip()[:40]}")
    n = len(re.findall(r"(?m)^- ", t))
    w.append(f"요약: 대분류 {t.count('□')}개, 항목 {n}개, [확인 필요] {t.count('[확인 필요]')}개")
    return "\n".join(w)

def clean(t):
    t = re.sub(r"\[?\(?\d{1,2}:\d{2}(?::\d{2})?\)?\]?", "", t)                    # 타임스탬프
    t = re.sub(FILLER, "", t)
    out, prev = [], None
    for l in (re.sub(r"\s{2,}", " ", x).strip() for x in t.splitlines()):
        if l and l != prev and len(re.sub(r"[\W_]", "", l)) > 1: out.append(l)
        prev = l
    return "\n".join(out) + "\n"

if __name__ == "__main__":
    cmd, src = sys.argv[1], sys.argv[2]
    text = open(src, encoding="utf-8").read()
    res = {"clean": clean, "fix": fix, "check": check}[cmd](text)
    if len(sys.argv) > 3: open(sys.argv[3], "w", encoding="utf-8").write(res)
    else: print(res)
    if cmd == "clean": print(f"[clean] {len(text):,}자 -> {len(res):,}자", file=sys.stderr)
