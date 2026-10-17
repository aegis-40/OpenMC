# -*- coding: utf-8 -*-
"""Apply the pre-submission edits for Nuclear Engineering and Technology.

Works on a copy (manuscript8_NET.docx) so Ismailov's manuscript7_clean.docx
stays untouched. Run-level edits throughout, so subscripts and italics survive.
"""
import copy
import re
import shutil

import docx

BASE = (r"D:\projects\teknofest-2026-aegis-40-ipwr\docs\competition\papers"
        r"\01_rod-worth-invessel-crdm")
SRC = BASE + r"\manuscript7_clean.docx"
DST = BASE + r"\manuscript8_NET.docx"

shutil.copyfile(SRC, DST)
d = docx.Document(DST)
log = []


def sub_runs(paras, old, new, label, limit=1):
    """Replace text inside a single run, preserving that run's formatting."""
    n = 0
    for p in paras:
        for r in p.runs:
            if old in r.text and n < limit:
                r.text = r.text.replace(old, new, 1)
                n += 1
    log.append("%-34s %s" % (label, "OK" if n else "*** NOT FOUND ***"))
    return n


all_paras = list(d.paragraphs)
cell_paras = [p for t in d.tables for row in t.rows for c in row.cells
              for p in c.paragraphs]

# ---------------------------------------------------------------- 1. antecedent
sub_runs(all_paras, "cannot meet it (\u00a74.1)",
         "cannot meet that \u2018on its own\u2019 requirement (\u00a74.1)",
         "2.3 antecedent")

# ------------------------------------------------------------- 2. brackets word
for scope in (all_paras, cell_paras):
    if sub_runs(scope, "position in brackets", "position in parentheses",
                "Table 7 'parentheses'"):
        break

# ------------------------------------------------- 3. AI declaration: writing only
DECL = ("During the preparation of this work the authors used Claude (Anthropic) "
        "to draft and edit the text of this article and to review the manuscript "
        "for clarity and consistency. After using this tool, the authors reviewed "
        "and edited the content as needed and take full responsibility for the "
        "content of the published article.")
i = next(n for n, p in enumerate(all_paras)
         if p.text.strip().startswith("Declaration of generative AI"))
body = all_paras[i + 1]
for r in body.runs[1:]:
    r.text = ""
body.runs[0].text = DECL
log.append("%-34s OK (%d words)" % ("AI declaration -> writing only", len(DECL.split())))

# ------------------- 4. the methodology half moves to Data availability
METH = (" The model-revision, analysis and plotting scripts archived here were "
        "written with the assistance of Claude (Anthropic); every calculation was "
        "executed and its result verified by the authors.")
j = next(n for n, p in enumerate(all_paras)
         if p.text.strip().startswith("Data availability"))
da = all_paras[j + 1]
da.runs[-1].text = da.runs[-1].text.rstrip() + METH
log.append("%-34s OK" % "scripts -> Data availability")

# ----------------------------------------------------------- 5. Highlights
HL = ["Symmetric extensions of the 16-cluster pattern: hot 1 % margin met at 54 % rodded",
      "With 16 clusters the most reactive stuck cluster is outer, not the highest-worth one",
      "At hot zero power an outer cluster ejected from the critical bank is worth 2.46 $",
      "At 294 K the core stays supercritical with all 16 clusters inserted",
      "Cold shutdown by boron alone needs 2,220 ppm against 3,000 ppm credited"]
ab = next(n for n, p in enumerate(all_paras) if p.text.strip() == "Abstract")
anchor, sample = all_paras[ab], all_paras[ab + 1]


def insert_before(ref, text, style_src):
    el = copy.deepcopy(style_src._p)
    ref._p.addprevious(el)
    np_ = docx.text.paragraph.Paragraph(el, ref._parent)
    for r in np_.runs[1:]:
        r.text = ""
    if np_.runs:
        np_.runs[0].text = text
    return np_


h = insert_before(anchor, "Highlights", anchor)
h.style = anchor.style
for t in HL:
    p = insert_before(anchor, "\u2022  " + t, sample)
    p.style = sample.style
log.append("%-34s OK (%d, max %d chars)"
           % ("Highlights", len(HL), max(len(x) for x in HL)))

# -------------------------------------------------------- 6. split long 4.3 paras
def split_para(p):
    """Split at a run boundary whose previous run ends a sentence, nearest the
    middle. Runs are moved, not rewritten, so formatting is preserved."""
    runs = p.runs
    total = sum(len(r.text) for r in runs)
    if total < 900:
        return None
    acc, best = 0, None
    for idx in range(1, len(runs)):
        acc += len(runs[idx - 1].text)
        if runs[idx - 1].text.rstrip().endswith((".", ".\u201d")) and runs[idx].text[:1].isupper():
            score = abs(acc - total / 2.0)
            if best is None or score < best[1]:
                best = (idx, score)
    if best is None:
        return None
    idx = best[0]
    el = copy.deepcopy(p._p)
    p._p.addnext(el)
    new = docx.text.paragraph.Paragraph(el, p._parent)
    for r in new.runs[idx:]:
        r._r.getparent().remove(r._r)      # new keeps the tail
    for r in new.runs[:idx]:
        r._r.getparent().remove(r._r)
    # rebuild: new should hold runs[idx:], p should hold runs[:idx]
    return idx


k = next(n for n, p in enumerate(all_paras)
         if p.text.strip().startswith("4.3 Rodded fraction"))
done = 0
for p in all_paras[k + 1:k + 3]:
    words = len(p.text.split())
    if words > 250:
        runs = p.runs
        total = sum(len(r.text) for r in runs)
        acc, best = 0, None
        for idx in range(1, len(runs)):
            acc += len(runs[idx - 1].text)
            if runs[idx - 1].text.rstrip().endswith(".") and runs[idx].text[:1].isupper():
                score = abs(acc - total / 2.0)
                if best is None or score < best[1]:
                    best = (idx, score)
        if best is None:
            continue
        idx = best[0]
        el = copy.deepcopy(p._p)
        for child in list(el):
            if child.tag.endswith('}r'):
                el.remove(child)
        p._p.addnext(el)
        new = docx.text.paragraph.Paragraph(el, p._parent)
        for r in list(p.runs[idx:]):
            new._p.append(r._r)
        done += 1
log.append("%-34s %s" % ("4.3 long paragraphs split", "%d of 2" % done))

# --------------------------------------------------------------- 7. references
refs_idx = [n for n, p in enumerate(all_paras) if p.text.strip() == "References"][-1]
refs = [p for p in all_paras[refs_idx + 1:] if p.text.strip()]
REF_ADD = {
    5:  " https://aris.iaea.org (accessed 17 October 2026).",
    21: " U.S. NRC, Washington, DC, 2026 edition.",
    33: " U.S. NRC, Washington, DC, 2026 edition.",
    34: " [ICSBEP EDITION YEAR TO CONFIRM].",
}
for n, extra in REF_ADD.items():
    p = refs[n - 1]
    p.runs[-1].text = p.runs[-1].text.rstrip() + extra
log.append("%-34s OK (5, 21, 33, 34)" % "reference tails")

d.save(DST)
for line in log:
    print("  " + line)
print("\nsaved:", DST)
