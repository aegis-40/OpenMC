# -*- coding: utf-8 -*-
"""Restructure manuscript8_NET.docx into the IMRaD shape of the reference paper.

    1 Introduction
    2 Methodology              (2.1 reference core, 2.2 model, 2.3 criteria)
    3 Results                  (3.1 ejection .. 3.6 boron dependency)
    4 Computational model credibility assessment   (was 2.4)
    5 Discussion               (5.1 drive-line topology, was 3.3)
    6 Conclusions

Also: abstract rewritten to ~280 words, Zenodo replaced by "on request",
and the most repetitive qualifier trimmed.
"""
import re
import shutil

import docx

BASE = (r"D:\projects\teknofest-2026-aegis-40-ipwr\docs\competition\papers"
        r"\01_rod-worth-invessel-crdm")
SRC = BASE + r"\manuscript8_NET.docx"
DST = BASE + r"\manuscript9_NET.docx"
shutil.copyfile(SRC, DST)
d = docx.Document(DST)
log = []

# ---------------------------------------------------------------- 0. locate
P = d.paragraphs
def find(prefix, style=None):
    for i, p in enumerate(P):
        if p.text.strip().startswith(prefix) and (style is None or p.style.name == style):
            return i
    raise SystemExit("not found: " + prefix)

i_24   = find("2.4 Code and methodology")
i_3    = find("3. The rod-ejection constraint")
i_33   = find("3.3 Consequence of drive-line")
i_4    = find("4. Attainable bank worth")
i_5    = find("5. Residual soluble-boron")
i_6    = find("6. Discussion")

blk_24 = [P[i].\
          _p for i in range(i_24, i_3)]                 # 2.4 heading + body
blk_33 = [P[i]._p for i in range(i_33, i_4)]            # 3.3 heading + body
el_6   = P[i_6]._p
el_4   = P[i_4]._p

# --------------------------------------------------------- 1. heading text
RENAME = [
    ("2. Reference core and computational method", "2. Methodology"),
    ("2.1 Core description",                       "2.1 Reference core"),
    ("2.4 Code and methodology benchmarking",
     "4. Computational model credibility assessment"),
    ("3. The rod-ejection constraint",             "3. Results"),
    ("3.3 Consequence of drive-line topology",     "5.1 Consequence of drive-line topology"),
    ("4.1 Rod-worth ladder and shutdown states",   "3.3 Rod-worth ladder and shutdown states"),
    ("4.2 Comparison with a published SBF core of the same geometry",
     "3.4 Comparison with a published SBF core of the same geometry"),
    ("4.3 Rodded fraction required",               "3.5 Rodded fraction required"),
    ("5. Residual soluble-boron dependency",       "3.6 Residual soluble-boron dependency"),
    ("5.1 Cold shutdown",                          "3.6.1 Cold shutdown"),
    ("5.2 Emergency boron requirement",            "3.6.2 Emergency boron requirement"),
    ("5.3 Reactivity along an assumed overcooling path",
     "3.6.3 Reactivity along an assumed overcooling path"),
    ("5.4 Planned cold states and long-term cooling",
     "3.6.4 Planned cold states and long-term cooling"),
    ("6. Discussion",                              "5. Discussion"),
    ("6.1 Which criterion binds",                  "5.2 Which criterion binds"),
    ("6.2 What",                                   None),   # handled below
    ("6.3 Limitations",                            "5.4 Limitations"),
    ("7. Conclusions",                             "6. Conclusions"),
]
done = 0
for old, new in RENAME:
    for p in P:
        t = p.text.strip()
        if t.startswith(old) and p.style.name.startswith("Heading"):
            if new is None:                       # 6.2 -> 5.3, keep the rest
                new2 = t.replace("6.2", "5.3", 1)
            else:
                new2 = new
            for r in p.runs[1:]:
                r.text = ""
            p.runs[0].text = new2
            done += 1
            break
log.append("headings renamed: %d" % done)

# ------------------------------------------------------- 2. heading levels
LEVEL = {"3.6 Residual soluble-boron dependency": "Heading 2",
         "3.6.1 Cold shutdown": "Heading 3",
         "3.6.2 Emergency boron requirement": "Heading 3",
         "3.6.3 Reactivity along an assumed overcooling path": "Heading 3",
         "3.6.4 Planned cold states and long-term cooling": "Heading 3",
         "4. Computational model credibility assessment": "Heading 1",
         "5.1 Consequence of drive-line topology": "Heading 2"}
for p in d.paragraphs:
    t = p.text.strip()
    if t in LEVEL:
        p.style = d.styles[LEVEL[t]]
log.append("heading levels set: %d" % len(LEVEL))

# ------------------------------------------- 3. cross-reference renumbering
MAP = {"2.2": "2.2", "2.3": "2.3", "2.4": "4",
       "3.1": "3.1", "3.1.1": "3.1.1", "3.1.2": "3.1.2", "3.2": "3.2",
       "4": "3.3", "4.1": "3.3", "4.2": "3.4", "4.3": "3.5",
       "5": "3.6", "5.1": "3.6.1", "5.2": "3.6.2", "5.3": "3.6.3", "5.4": "3.6.4",
       "6": "5", "6.1": "5.2", "6.2": "5.3", "6.3": "5.4", "7": "6"}
CIT = re.compile(r"(\u00a7\s?)(\d+(?:\.\d+)*)")
n_ref = 0
def renum(paras):
    global n_ref
    for p in paras:
        if p.style.name.startswith("Heading"):
            continue
        for r in p.runs:
            if "\u00a7" in r.text:
                def f(m):
                    global n_ref
                    n_ref += 1
                    return m.group(1) + MAP.get(m.group(2), m.group(2))
                r.text = CIT.sub(f, r.text)
renum(d.paragraphs)
for t in d.tables:
    for row in t.rows:
        for c in row.cells:
            renum(c.paragraphs)
log.append("cross-references renumbered: %d" % n_ref)

# ------------------------------------------------------------- 4. the moves
for el in blk_24:                      # 2.4 block -> just before Discussion
    el_6.addprevious(el)
anchor = el_6
for el in blk_33:                      # 3.3 block -> first thing in Discussion
    anchor.addnext(el)
    anchor = el
el_4.getparent().remove(el_4)          # drop the bare "4. Attainable bank worth"
log.append("blocks moved: 2 ; bare heading removed: 1")

# --------------------------------------------------------- 5. abstract
ABS = ("Soluble-boron-free (SBF) operation removes the boron-dilution accident at "
"power but loads the cycle excess reactivity onto the control rods, raising "
"individual cluster worth until rod ejection becomes design-limiting. In-vessel "
"control-rod drives remove the pressure-boundary path for that ejection, and this "
"work quantifies what then constrains the rods. A 125 MWth, 37-assembly integral "
"PWR with 16 rodded assemblies (43 %) is analysed by three-dimensional "
"continuous-energy Monte Carlo (OpenMC 0.15.3, ENDF/B-VIII.0), explicit at pin "
"level across all assemblies, using standard B4C rodlets rather than an idealised "
"absorber. Four elements distinguish the analysis. The most reactive stuck cluster "
"is located by a search over symmetry-class representatives rather than assumed to "
"be the highest-worth cluster, and proves to be an outer cluster. Ejected-rod worth "
"is evaluated from the critical, deeply inserted bank as well as from all rods out. "
"The rodded fraction needed to meet each shutdown criterion is determined by "
"extending the cluster pattern in whole symmetry classes. The emergency-boron "
"requirement is placed on the boron-alone basis that SSR-2/1 asks of one of two "
"diverse shutdown means. Bank worth reaches 17,022 pcm at 90 at% 10B, yet the hot "
"zero-power stuck-rod margin is \u22121.4 % \u0394k/k, and at 294 K the core is "
"supercritical with every cluster inserted (k = 1.056). Among symmetric extensions "
"of the reference pattern, 20 rodded assemblies (54 %) meet the hot criterion and 36 "
"(97 %) the cold stuck-cluster criterion. An outer cluster ejected from the critical "
"bank is worth 2.46 $, against at most 1.05 $ from all rods out, so in-vessel drives "
"do remove a super-prompt-critical ejection. Boron alone needs 2,220 ppm against "
"3,000 ppm credited: the core is boron-free only at power.")
ia = find("Abstract", "Heading 1") if any(
    p.text.strip() == "Abstract" and p.style.name == "Heading 1" for p in d.paragraphs) else find("Abstract")
ab = d.paragraphs[ia + 1]
for r in ab.runs[1:]:
    r.text = ""
ab.runs[0].text = ABS
log.append("abstract rewritten: %d words" % len(ABS.split()))

# ------------------------------------------------- 6. Data availability
DA = ("The OpenMC model, the run scripts and the complete result files for every "
      "eigenvalue reported here are available from the corresponding author on "
      "request.")
ida = next(i for i, p in enumerate(d.paragraphs)
           if p.text.strip().startswith("Data availability"))
da = d.paragraphs[ida + 1]
for r in da.runs[1:]:
    r.text = ""
da.runs[0].text = DA
log.append("Data availability: Zenodo removed, 'on request'")

# ---------------------------------------------- 7. trim the repeated qualifier
TRIM = [("of the symmetric extensions of the 16-cluster pattern", "of the symmetric extensions"),
        ("Of the symmetric extensions of the 16-cluster pattern", "Of the symmetric extensions"),
        ("among the symmetric extensions of the 16-cluster pattern", "among the symmetric extensions")]
n_tr = 0
for p in d.paragraphs:
    for r in p.runs:
        for a, b in TRIM:
            if a in r.text:
                r.text = r.text.replace(a, b)
                n_tr += 1
log.append("repeated qualifier trimmed: %d" % n_tr)

d.save(DST)
for l in log:
    print("  " + l)
print("\nsaved:", DST)
