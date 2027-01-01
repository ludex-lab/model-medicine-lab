#!/usr/bin/env python3
"""Neural MRI manuscript -> xelatex, in the same layout as Paper 1. Stdlib only.
usage: md2tex.py in.md out.tex"""
import re, sys
md = open(sys.argv[1], encoding="utf-8").read()
title = md.split("\n")[0][2:].strip()
lines = md[md.index("## Abstract"):].split("\n")
MAP = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
       "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}", "–": "--"}
esc = lambda s: "".join(MAP.get(c, c) for c in s)
# column shares per table number
W = {1: [16, 25, 45, 14], 2: [30, 14, 26, 20], 3: [17, 11, 21, 21, 15, 15], 4: [20, 15, 23, 21, 21], 5: [60, 20, 20],
     6: [25, 15, 12, 12, 12, 12, 12], 7: [29, 33, 22, 16], 8: [26, 20, 17, 20, 17], 9: [21, 15, 11, 15, 11, 27], 10: [19, 13, 15, 15, 11, 27]}


def inline(s):
    held = []
    def hold(t):
        held.append(t); return "\x00%d\x00" % (len(held) - 1)
    def code(m):
        c = m.group(1)
        if re.search("[가-힣]", c): return hold(r"{\ko " + esc(c) + "}")
        return hold(r"\texttt{" + re.sub(r"(\\_|/)(?=\w)", r"\1\\allowbreak{}", esc(c)) + "}")
    s = re.sub(r"`([^`]*)`", code, s)
    s = s.replace("\\*", hold("*"))
    s = re.sub(r"<(https?://[^>]+)>", r"\1", s)
    s = re.sub(r"(?<![\w\-–\x00.])-(?=\d)", "−", s)
    s = re.sub(r"https?://[^\s)]+", lambda m: hold(r"\url{" + m.group(0).rstrip(".,;") + "}") + m.group(0)[len(m.group(0).rstrip(".,;")):], s)
    s = re.sub(r"\b(arXiv:)(\d{4}\.\d{5})", lambda m: hold(r"\href{https://arxiv.org/abs/" + m.group(2) + "}{arXiv:" + m.group(2) + "}"), s)
    s = re.sub(r"\bdoi:(10\.\S+?)(?=\.?$)", lambda m: hold(r"\href{https://doi.org/" + m.group(1) + "}{doi:" + m.group(1) + "}"), s)
    s = esc(s)
    s = re.sub(r'"([^"]+)"', r"``\1''", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\\emph{\1}", s)
    s = re.sub(r"\b(Table|Tables|Figure|Section) (?=\d)", r"\1~", s)
    for _ in range(3): s = re.sub("\x00(\\d+)\x00", lambda m: held[int(m.group(1))], s)
    return s


def table(rows, cap):
    n = int(re.match(r"Table (\d+)", cap).group(1))
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    w = W[n]; assert len(w) == len(cells[0]) and all(len(r) == len(w) for r in cells), cap
    num = [all(re.match(r"^\d+( \(\+\d+\))?$|^\d+\.\d%$", r[k]) for r in cells[2:]) for k in range(len(w))]
    spec = "".join(r">{\%s\arraybackslash}p{\dimexpr %.4f\linewidth-2\tabcolsep\relax}" % ("centering" if num[k] else "raggedright", x / sum(w)) for k, x in enumerate(w))
    o = [r"\begin{table}[!htbp]\footnotesize\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.15}",
         r"{\small\textbf{" + inline(cap) + r"}\par}\vspace{4pt}", r"\begin{tabular}{@{}" + spec + "@{}}", r"\toprule",
         " & ".join(r"\textbf{" + inline(h) + "}" for h in cells[0]) + r" \\", r"\midrule"]
    prev = None
    for r in cells[2:]:
        if n >= 5 and prev and r[0] != prev: o.append(r"\addlinespace[3pt]")
        prev = r[0]; o.append(" & ".join(inline(c) for c in r) + r" \\")
    return "\n".join(o + [r"\bottomrule", r"\end{tabular}", r"\end{table}"])


body, i, mode, cap = [], 0, None, None
def close():
    global mode
    if mode: body.append(r"\end{%s}" % mode)
    mode = None
while i < len(lines):
    ln = lines[i]
    if not ln.strip(): i += 1; continue
    h = re.match(r"(#{2,4}) (.*)", ln)
    if h:
        lv, name = len(h.group(1)), h.group(2).strip()
        if lv == 4: cap = name; i += 1; continue
        close()
        if name == "Abstract": body.append(r"\begin{abstract}"); mode = "abstract"
        elif name == "References":
            body.append(r"\section*{References}\begin{list}{}{\setlength{\leftmargin}{1.5em}\setlength{\itemindent}{-1.5em}\setlength{\itemsep}{2pt}\setlength{\parsep}{0pt}\small\raggedright}"); mode = "list"
        else: body.append("\\%s*{%s}\\addcontentsline{toc}{%s}{%s}" % (("section", inline(name), "section", inline(name)) if lv == 2 else ("subsection", inline(name), "subsection", inline(name))))
        i += 1; continue
    if ln.startswith("![]("):
        f = ln[4:-1].replace(".png", ".pdf"); i += 1
        while not lines[i].strip(): i += 1
        assert lines[i].startswith("**Figure"), lines[i]
        body.append("\\begin{figure}[!htbp]\\centering\\includegraphics[width=%s\\linewidth]{%s}\\par\\vspace{4pt}{\\small\\raggedright " % ({"fig1.pdf": ".82", "fig3.pdf": ".8"}.get(f, ""), f) + inline(lines[i].strip()) + "\\par}\\end{figure}"); i += 1; continue
    j = i
    while j < len(lines) and lines[j].strip(): j += 1
    blk = lines[i:j]; i = j
    if ln.startswith("|"):
        k = i
        while k < len(lines) and not lines[k].strip(): k += 1
        out = table(blk, cap); cap = None
        if re.match(r"\*[^*]", lines[k]) and lines[k].rstrip().endswith("*"):  # the note stays with its table
            out = out.replace(r"\end{table}", r"\par\vspace{4pt}{\footnotesize\raggedright " + inline(lines[k].strip()) + r"\par}\end{table}"); i = k + 1
        body.append(out); continue
    m = re.match(r"(- |\d+\. )", ln)
    if m:
        items = [r"\item " + inline(re.sub(r"^(- |\d+\. )", "", x)) for x in blk]
        if mode == "list": body += items
        else:
            e = "itemize" if m.group(1) == "- " else "enumerate"
            body += [r"\begin{%s}[leftmargin=1.5em,itemsep=2pt,topsep=2pt]" % e] + items + [r"\end{%s}" % e]
        continue
    body.append(inline(" ".join(blk)) + "\n")
close(); assert cap is None
pre = r"""\documentclass[11pt]{article}
\usepackage[a4paper,margin=1in]{geometry}
\usepackage{fontspec}
\setmainfont{STIXGeneral}[Path=./,Extension=.ttf,UprightFont=STIXGeneral,BoldFont=STIXGeneralBol,ItalicFont=STIXGeneralItalic,BoldItalicFont=STIXGeneralBolIta]
\setmonofont{PTM55FT.ttf}[Path=./,Scale=0.82]
\newfontfamily\ko{Noto Serif CJK KR}[Scale=0.9]
\usepackage{microtype}
\usepackage{booktabs,array,enumitem,xcolor,fancyhdr,graphicx}
\usepackage[section]{placeins}
\usepackage[hidelinks]{hyperref}
\hypersetup{pdftitle={""" + esc(title) + r"""},pdfauthor={Jihoon Jeong}}
\setlength{\emergencystretch}{3em}\linespread{1.08}\setlength{\parskip}{4pt}\setlength{\parindent}{0pt}\frenchspacing
\renewcommand{\topfraction}{.9}\renewcommand{\bottomfraction}{.8}\renewcommand{\textfraction}{.08}\renewcommand{\floatpagefraction}{.8}
\clubpenalty=10000\widowpenalty=10000
\pagestyle{fancy}\fancyhf{}\fancyhead[R]{\small\color{gray}\thepage}\renewcommand{\headrulewidth}{0pt}
\begin{document}
\begin{center}
{\LARGE\bfseries """ + esc(title).replace(": ", r":\\ ", 1) + r"""\par}\vspace{8pt}
{\large Jihoon Jeong, MD, MPH, PhD\par}
{\normalsize Department of Electrical Engineering and Computer Science\par}
{\normalsize Daegu Gyeongbuk Institute of Science and Technology (DGIST)\par}
{\normalsize ModuLabs\par}
{\normalsize jihoon.jeong@dgist.ac.kr\par}
\vspace{4pt}{\normalsize January 2027\par}
\end{center}
\vspace{6pt}
"""
open(sys.argv[2], "w", encoding="utf-8").write(pre + "\n".join(body) + "\n\\end{document}\n")
