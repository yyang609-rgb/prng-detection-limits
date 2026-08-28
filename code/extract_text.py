"""Extract the full prose of the thesis to plain text.

Resolves \Cref and \cite to readable text, renders math symbols as words,
keeps table and figure captions, and marks where tabular data was omitted.
Run after a full LaTeX build so main.aux exists.
"""
import re, sys

labels = {}
for m in re.finditer(r'\\newlabel\{([^}]+)\}\{\{([^}]*)\}', open('main.aux').read()):
    labels[m.group(1)] = m.group(2)

bib = open('bib/thesis.bib').read()
cites = {}
for e in re.finditer(r'@\w+\{([^,]+),(.*?)\n\}', bib, re.S):
    key, body = e.group(1).strip(), e.group(2)
    a = re.search(r'author\s*=\s*\{(.*?)\}\s*,\s*\n', body, re.S)
    y = re.search(r'year\s*=\s*\{?(\d{4})', body)
    name = 'Anon'
    if a:
        parts = a.group(1).split(' and ')
        name = parts[0].split(',')[0].strip().replace('\\', '').replace('{', '').replace('}', '')
        if len(parts) > 1:
            name += ' et al.'
    cites[key] = f"{name} ({y.group(1) if y else 'n.d.'})"

SYM = {'pi':'pi','beta':'beta','alpha':'alpha','tau':'tau','sigma':'sigma','mu':'mu','nu':'nu',
 'chi':'chi','lambda':'lambda','Delta':'Delta','delta':'delta','epsilon':'epsilon','gamma':'gamma',
 'rho':'rho','langle':'<','rangle':'>','sqrt':'sqrt','pm':'+/-','infty':'infinity','ldots':'...',
 'in':'in','times':'x','cdot':'x','approx':'~','leq':'<=','geq':'>=','ll':'<<','gg':'>>','sim':'~',
 'to':'to','log':'log','ln':'ln','exp':'exp','max':'max','min':'min','Pr':'Pr','ast':'*','star':'*',
 'neq':'!=','equiv':'==','bmod':'mod','mathbf':'','mathrm':'','mathcal':'','tfrac':'','frac':'',
 'left':'','right':'','hat':'','bar':'','dfrac':'','textsuperscript':'','operatorname':'','Tr':'Tr'}

def resolve(s):
    def cref(m):
        keys = [k.strip() for k in m.group(2).split(',')]
        nums = [labels.get(k, '?') for k in keys]
        w = 'Section'
        if any(k.startswith('tab:') for k in keys): w = 'Table'
        elif any(k.startswith('fig:') for k in keys): w = 'Figure'
        elif any(k.startswith('eq:') for k in keys): w = 'Equation'
        elif any(k.startswith('chap:') for k in keys): w = 'Chapter'
        elif any(k.startswith('app:') for k in keys): w = 'Appendix'
        return f"{w} {', '.join(nums)}"
    s = re.sub(r'\\(Cref|cref|ref)(?:\[[^\]]*\])?\{([^}]*)\}', cref, s)
    def cit(m):
        cmd, keys = m.group(1), m.group(3)
        names = [cites.get(k.strip(), k.strip()) for k in keys.split(',')]
        if cmd.startswith('citet'):
            return '; '.join(names)
        return '(' + '; '.join(n.replace(' (', ', ').rstrip(')') for n in names) + ')'
    return re.sub(r'\\(citet|citep|citeauthor)(\[[^\]]*\])?\{([^}]*)\}', cit, s)

def math(m):
    t = m.group(1)
    t = re.sub(r'\\(mathrm|mathbf|text|texttt|mathcal|operatorname)\{([^{}]*)\}', r'\2', t)
    t = re.sub(r'\\([a-zA-Z]+)', lambda k: SYM.get(k.group(1), k.group(1)), t)
    return re.sub(r'\s+', ' ', t.replace('{', '').replace('}', '')).strip()

def clean(tex):
    s = re.sub(r'(?m)(?<!\\)%.*$', '', tex)            # comments only, not \%
    # keep captions, drop tabular payload
    def float_env(m):
        inner = m.group(2)
        cap = re.search(r'\\caption\{(.*?)\}\s*\n', inner, re.S)
        rows = len(re.findall(r'\\\\', inner))
        kind = 'Table' if m.group(1).startswith('table') else 'Figure'
        out = f"\n[{kind}] "
        if cap: out += resolve(cap.group(1))
        if kind == 'Table': out += f"  [{rows} rows of tabular data omitted]"
        return out + "\n"
    s = re.sub(r'\\begin\{(table|figure)\*?\}(.*?)\\end\{\1\*?\}', float_env, s, flags=re.S)
    s = re.sub(r'\\begin\{(verbatim|lstlisting)\}.*?\\end\{\1\}', '\n[code block omitted]\n', s, flags=re.S)
    s = re.sub(r'\\begin\{equation\*?\}(.*?)\\end\{equation\*?\}',
               lambda m: '\n[equation] ' + math(re.match(r'(.*)', m.group(1), re.S)) + '\n', s, flags=re.S)
    # strip layout commands first, so they cannot run into following text
    s = re.sub(r'\\(vspace|hspace|vskip|hskip)\*?\{[^}]*\}', ' ', s)
    s = re.sub(r'\\(noindent|clearpage|newpage|par|centering|small|footnotesize|normalsize|bigskip|medskip|smallskip)\b', ' ', s)
    s = resolve(s)
    s = re.sub(r'\\chapter\*?\{([^}]*)\}', r'\n\n== \1 ==\n', s)
    s = re.sub(r'\\section\*?\{([^}]*)\}', r'\n\n## \1\n', s)
    s = re.sub(r'\\subsection\*?\{([^}]*)\}', r'\n\n### \1\n', s)
    s = re.sub(r'\\paragraph\{([^}]*)\}', r'\n\n\1. ', s)
    s = re.sub(r'\\(begin|end)\{(itemize|enumerate|description)\}', '', s)
    s = re.sub(r'\\item\s*(\[[^\]]*\])?', '\n- ', s)
    for _ in range(3):
        s = re.sub(r'\\(textbf|emph|textit|texttt)\{([^{}]*)\}', r'\2', s)
    s = re.sub(r'\$([^$]*)\$', math, s)
    s = re.sub(r'\\addcontentsline\{[^}]*\}\{[^}]*\}\{[^}]*\}', '', s)
    s = re.sub(r'\\label\{[^}]*\}', '', s)
    s = re.sub(r'(\d)\{,\}(\d)', r'\1,\2', s)
    s = re.sub(r'\\,', ' ', s)
    s = re.sub(r'\\([%&#$_])', r'\1', s)
    s = s.replace('\\_', '_')
    s = re.sub(r'\\[a-zA-Z]+\*?', '', s)
    s = re.sub(r'[{}\\~]', ' ', s)
    s = s.replace('``', '"').replace("''", '"').replace('--', '-')
    s = re.sub(r'[ \t]+', ' ', s)
    s = re.sub(r'\n{3,}', '\n\n', s)
    # unwrap: a single newline inside a paragraph becomes a space
    out = []
    for block in s.split('\n\n'):
        block = block.strip()
        if block.startswith(('##', '==', '[')) or block.startswith('- '):
            lines = [l.strip() for l in block.split('\n')]
            out.append('\n'.join(l for l in lines if l))
        else:
            out.append(' '.join(l.strip() for l in block.split('\n') if l.strip()))
    return '\n\n'.join(b for b in out if b).strip()

ORDER = [('ABSTRACT','chapters/00-abstract.tex'),
         ('CHAPTER 1  INTRODUCTION','chapters/01-introduction.tex'),
         ('CHAPTER 2  BACKGROUND','chapters/02-background.tex'),
         ('CHAPTER 3  METHODS','chapters/03-methods.tex'),
         ('CHAPTER 4  RESULTS','chapters/04-results.tex'),
         ('CHAPTER 5  DISCUSSION AND CONCLUSION','chapters/05-discussion.tex'),
         ('APPENDIX A  REPRODUCIBILITY AND CODE','chapters/A-appendix.tex'),
         ('APPENDIX B  PER-TEST DIEHARDER RESULTS','chapters/B-dieharder-appendix.tex')]

out = ["EMPIRICAL EVALUATION OF PSEUDORANDOM NUMBER GENERATORS:",
       "THE DETECTION LIMITS OF STANDARD TEST BATTERIES", "",
       "Full prose of the thesis. Cross-references and citations are resolved to",
       "plain text. Table and figure captions are kept; tabular data, code blocks",
       "and the bibliography are omitted and marked.", "=" * 72]
for title, path in ORDER:
    out += ["", "=" * 72, title, "=" * 72, "", clean(open(path).read())]
open('/mnt/user-data/outputs/thesis_text.txt', 'w').write("\n".join(out))
print("words:", len("\n".join(out).split()))
