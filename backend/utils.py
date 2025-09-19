# import re
# import io
# from pdf import PdfReader
# from docx import Document

# # Keywords to look for (expand as needed)
# KEYWORDS = [
#     'deadline', 'submit', 'submission', 'due', 'attendance', 'minimum', '%',
#     'notice', 'week', 'month', 'day', 'time', 'midnight', 'noon', 'pm', 'am'
# ]

# # --- Text extraction helpers ---------------------------------------------
# def extract_text_from_file(path):
#     path = str(path)
#     if path.lower().endswith('.txt'):
#         return _text_from_txt(path)
#     elif path.lower().endswith('.pdf'):
#         return _text_from_pdf(path)
#     elif path.lower().endswith('.docx'):
#         return _text_from_docx(path)
#     else:
#         # try txt fallback
#         return _text_from_txt(path)

# def _text_from_txt(path):
#     with open(path, 'r', encoding='utf-8', errors='ignore') as f:
#         return f.read()

# def _text_from_pdf(path):
#     try:
#         r = PdfReader(path)
#         text = []
#         for p in r.pages:
#             txt = p.extract_text() or ''
#             text.append(txt)
#         return "\n".join(text)
#     except Exception as e:
#         print("PDF read error:", e)
#         return ""

# def _text_from_docx(path):
#     try:
#         doc = Document(path)
#         paras = [p.text for p in doc.paragraphs]
#         return "\n".join(paras)
#     except Exception as e:
#         print("DOCX read error:", e)
#         return ""

# # --- Simple sentence splitting -------------------------------------------
# def split_sentences(text):
#     # naive split on punctuation + newlines
#     s = re.split(r'(?<=[\.\:\?\n])\s+', text.strip())
#     sentences = [x.strip().replace('\n',' ') for x in s if x and len(x.strip())>4]
#     return sentences

# # --- Extraction helpers --------------------------------------------------
# def find_numbers(s):
#     # percentages, simple numbers, times (like 10 PM), durations (2 weeks)
#     perc = re.findall(r'\b\d{1,3}\s?%',' '+s)
#     nums = re.findall(r'\b\d+\b', s)
#     times = re.findall(r'\b\d{1,2}(:\d{2})?\s?(AM|PM|am|pm)\b', s)
#     # flatten times to strings
#     times_str = [''.join(t) for t in times]
#     return {'perc':perc, 'nums':nums, 'times':times_str}

# def contains_keyword(s):
#     s_low = s.lower()
#     for k in KEYWORDS:
#         if k in s_low:
#             return True
#     return False

# # convert "midnight"/"noon" etc to standardized tokens
# def normalize_time_token(s):
#     sl = s.lower()
#     if 'midnight' in sl:
#         return '00:00'
#     if 'noon' in sl:
#         return '12:00'
#     # capture e.g. "10 PM" or "10:30am"
#     m = re.search(r'(\d{1,2})(:(\d{2}))?\s?(am|pm|AM|PM)', s)
#     if m:
#         h = int(m.group(1))
#         minpart = int(m.group(3)) if m.group(3) else 0
#         ampm = m.group(4).lower()
#         if ampm == 'pm' and h != 12:
#             h += 12
#         if ampm == 'am' and h == 12:
#             h = 0
#         return f"{h:02d}:{minpart:02d}"
#     return None

# # --- Conflict detection --------------------------------------------------
# def find_conflicts(textA, textB):
#     sA = split_sentences(textA)
#     sB = split_sentences(textB)
#     conflicts = []

#     # look for sentence pairs that share keywords
#     for a in sA:
#         if not contains_keyword(a):
#             continue
#         for b in sB:
#             if not contains_keyword(b):
#                 continue

#             # quick similarity: share any keyword token
#             if not _share_topic(a, b):
#                 continue

#             na = find_numbers(a)
#             nb = find_numbers(b)

#             # 1) percentage mismatch
#             if na['perc'] and nb['perc'] and set(na['perc']) != set(nb['perc']):
#                 conflicts.append({
#                     'conflict': _short_topic(a,b),
#                     'docA': a,
#                     'docB': b,
#                     'explanation': f"Different percentages found: {', '.join(na['perc'])} vs {', '.join(nb['perc'])}.",
#                     'suggestion': "Decide on a single percentage and update all documents."
#                 })
#                 continue

#             # 2) numeric mismatch (e.g., 2 weeks vs 1 month)
#             if na['nums'] and nb['nums'] and set(na['nums']) != set(nb['nums']):
#                 # further check for presence of units (week/month/day)
#                 unitA = _extract_unit(a)
#                 unitB = _extract_unit(b)
#                 # if units are different or numbers differ -> conflict
#                 if unitA != unitB or na['nums'][0] != nb['nums'][0]:
#                     conflicts.append({
#                         'conflict': _short_topic(a,b),
#                         'docA': a,
#                         'docB': b,
#                         'explanation': f"Numeric or unit mismatch: ({na['nums']} {unitA}) vs ({nb['nums']} {unitB}).",
#                         'suggestion': "Clarify the unit or numeric value (e.g., '2 weeks' or '1 month') consistently across docs."
#                     })
#                     continue

#             # 3) time mismatch (10 PM vs midnight)
#             if na['times'] and nb['times'] or ('midnight' in a.lower() or 'midnight' in b.lower()) or ('noon' in a.lower() or 'noon' in b.lower()):
#                 # attempt normalization
#                 tA = None
#                 tB = None
#                 # search both text pieces for time-like tokens
#                 for token in re.findall(r'\b(?:midnight|noon|\d{1,2}(?::\d{2})?\s?(?:AM|PM|am|pm))\b', a):
#                     tA = normalize_time_token(token)
#                     if tA:
#                         break
#                 for token in re.findall(r'\b(?:midnight|noon|\d{1,2}(?::\d{2})?\s?(?:AM|PM|am|pm))\b', b):
#                     tB = normalize_time_token(token)
#                     if tB:
#                         break
#                 if tA and tB and tA != tB:
#                     conflicts.append({
#                         'conflict': _short_topic(a,b),
#                         'docA': a,
#                         'docB': b,
#                         'explanation': f"Different times found: {tA} vs {tB}.",
#                         'suggestion': "Pick one time for deadlines and update all documents to match."
#                     })
#                     continue

#             # 4) other heuristic: same keyword but no numeric match and sentences differ significantly
#             if _soft_conflict(a,b):
#                 conflicts.append({
#                     'conflict': _short_topic(a,b),
#                     'docA': a,
#                     'docB': b,
#                     'explanation': "These statements relate to the same topic but contain different wording that might cause ambiguity.",
#                     'suggestion': "Review and harmonize the statements to remove ambiguity."
#                 })
#                 continue

#     # dedupe conflicts by text
#     unique = []
#     seen = set()
#     for c in conflicts:
#         key = (c['docA'][:80], c['docB'][:80])
#         if key not in seen:
#             unique.append(c)
#             seen.add(key)
#     return unique

# # --- small helpers ------------------------------------------------------
# def _extract_unit(s):
#     s_low = s.lower()
#     if 'week' in s_low:
#         return 'weeks'
#     if 'month' in s_low:
#         return 'months'
#     if 'day' in s_low:
#         return 'days'
#     if '%' in s_low:
#         return '%'
#     return ''

# def _share_topic(a, b):
#     a_low = a.lower()
#     b_low = b.lower()
#     for k in KEYWORDS:
#         if k in a_low and k in b_low:
#             return True
#     # also check overlap of words
#     aw = set(re.findall(r'\w+', a_low))
#     bw = set(re.findall(r'\w+', b_low))
#     if len(aw & bw) >= 2:
#         return True
#     return False

# def _short_topic(a,b):
#     # produce brief label: look for keyword occurrences
#     for k in KEYWORDS:
#         if k in a.lower():
#             return k.capitalize()
#         if k in b.lower():
#             return k.capitalize()
#     return "Possible Conflict"

# def _soft_conflict(a,b):
#     # basic fuzzy check: if they share at least one keyword but sentences are not nearly identical
#     if not _share_topic(a,b):
#         return False
#     la = len(a.split()); lb = len(b.split())
#     if la < 6 or lb < 6:
#         return False
#     # if common word overlap is small relative to length, treat as potential conflict
#     aw = set(re.findall(r'\w+', a.lower()))
#     bw = set(re.findall(r'\w+', b.lower()))
#     overlap = len(aw & bw)
#     if overlap < max(2, min(len(aw), len(bw)) * 0.4):
#         return True
#     return False
import re
import io
from pdf import PdfReader
from docx import Document

# Keywords grouped by topic for more accurate matching
TOPIC_KEYWORDS = {
    'deadline': ['deadline', 'submit', 'submission', 'due', 'date'],
    'time': ['time', 'noon', 'midnight', 'pm', 'am', 'morning', 'evening', 'meeting'],
    'duration': ['week', 'weeks', 'month', 'months', 'day', 'days', 'hour', 'hours', 'timeline'],
    'percentage': ['%', 'percent', 'percentage'],
    'numeric': ['minimum', 'maximum', 'at least', 'up to', 'number', 'count', 'amount', 'budget', 'cost', '$'],
}

ALL_KEYWORDS = [item for sublist in TOPIC_KEYWORDS.values() for item in sublist]

# --- Text extraction helpers ---------------------------------------------
def extract_text_from_file(path):
    path = str(path)
    if path.lower().endswith('.txt'):
        return _text_from_txt(path)
    elif path.lower().endswith('.pdf'):
        return _text_from_pdf(path)
    elif path.lower().endswith('.docx'):
        return _text_from_docx(path)
    else:
        # try txt fallback
        return _text_from_txt(path)

def _text_from_txt(path):
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        return f.read()

def _text_from_pdf(path):
    try:
        r = PdfReader(path)
        text = []
        for p in r.pages:
            txt = p.extract_text() or ''
            text.append(txt)
        return "\n".join(text)
    except Exception as e:
        print("PDF read error:", e)
        return ""

def _text_from_docx(path):
    try:
        doc = Document(path)
        paras = [p.text for p in doc.paragraphs]
        return "\n".join(paras)
    except Exception as e:
        print("DOCX read error:", e)
        return ""

# --- Simple sentence splitting -------------------------------------------
def split_sentences(text):
    # This regex splits on . ? : or newlines, with a lookbehind to keep the delimiter.
    # It also handles list items and headers on separate lines.
    sentences = re.split(r'(?<=[.?!:\n])\s*', text.strip())
    # Clean up and filter
    return [s.strip().replace('\n', ' ') for s in sentences if s and len(s.strip()) > 4]

# --- Extraction helpers --------------------------------------------------
def find_numbers(s):
    # Find numbers and monetary values
    monetary = re.findall(r'(\$\s?\d{1,3}(?:,\d{3})*)', s)
    # Find percentages
    perc = re.findall(r'\b\d{1,3}\s?%', ' ' + s)
    # Find general numbers
    nums = re.findall(r'\b\d+\b', s)
    # Find times (10 AM, 11:30 PM)
    times = re.findall(r'\b\d{1,2}(?::\d{2})?\s?(?:AM|PM|am|pm)\b', s)
    return {'monetary': monetary, 'perc': perc, 'nums': nums, 'times': times}

def get_sentence_topic(s):
    s_low = s.lower()
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(k in s_low for k in keywords):
            return topic
    return None

def normalize_time_token(s):
    sl = s.lower()
    if 'midnight' in sl:
        return '00:00'
    if 'noon' in sl:
        return '12:00'
    m = re.search(r'(\d{1,2})(?::(\d{2}))?\s?(am|pm|AM|PM)', s)
    if m:
        h = int(m.group(1))
        minpart = int(m.group(2)) if m.group(2) else 0
        ampm = m.group(3).lower()
        if ampm == 'pm' and h != 12:
            h += 12
        if ampm == 'am' and h == 12:
            h = 0
        return f"{h:02d}:{minpart:02d}"
    return None

def _extract_unit(s):
    s_low = s.lower()
    if 'week' in s_low:
        return 'weeks'
    if 'month' in s_low:
        return 'months'
    if 'day' in s_low:
        return 'days'
    if '$' in s_low or 'budget' in s_low or 'cost' in s_low:
        return 'monetary'
    if '%' in s_low:
        return '%'
    if 'am' in s_low or 'pm' in s_low or 'meeting' in s_low:
        return 'time'
    return ''

# --- Conflict detection --------------------------------------------------
def find_conflicts(textA, textB):
    sA = split_sentences(textA)
    sB = split_sentences(textB)
    conflicts = []

    topicsA = {s: get_sentence_topic(s) for s in sA}
    topicsB = {s: get_sentence_topic(s) for s in sB}

    for s_a, topic_a in topicsA.items():
        if not topic_a:
            continue
        for s_b, topic_b in topicsB.items():
            if topic_a != topic_b:
                continue

            na = find_numbers(s_a)
            nb = find_numbers(s_b)
            
            # --- Check for specific conflict types based on topic ---
            if topic_a in ['numeric', 'duration']:
                # Monetaey conflict check
                if na['monetary'] and nb['monetary'] and na['monetary'][0] != nb['monetary'][0]:
                    conflicts.append({
                        'conflict': 'Budget/Monetary',
                        'docA': s_a,
                        'docB': s_b,
                        'explanation': f"Monetary mismatch: ({na['monetary'][0]}) vs ({nb['monetary'][0]}).",
                        'suggestion': "Align on a single budget or cost value."
                    })
                    continue

                # General numeric/duration conflict check
                if na['nums'] and nb['nums'] and set(na['nums']) != set(nb['nums']):
                    unitA = _extract_unit(s_a)
                    unitB = _extract_unit(s_b)
                    if unitA == unitB:
                        conflicts.append({
                            'conflict': topic_a.capitalize(),
                            'docA': s_a,
                            'docB': s_b,
                            'explanation': f"Numeric mismatch found: ({na['nums']}) vs ({nb['nums']}).",
                            'suggestion': "Clarify the numeric value consistently across docs."
                        })
                    elif unitA and unitB:
                         conflicts.append({
                            'conflict': topic_a.capitalize(),
                            'docA': s_a,
                            'docB': s_b,
                            'explanation': f"Numeric or unit mismatch: ({na['nums']} {unitA}) vs ({nb['nums']} {unitB}).",
                            'suggestion': "Clarify the unit or numeric value consistently across docs."
                        })
                    continue

            # Time mismatch check
            if topic_a == 'time':
                tA = normalize_time_token(s_a)
                tB = normalize_time_token(s_b)
                if tA and tB and tA != tB:
                    conflicts.append({
                        'conflict': topic_a.capitalize(),
                        'docA': s_a,
                        'docB': s_b,
                        'explanation': f"Different times found: {tA} vs {tB}.",
                        'suggestion': "Pick one time for deadlines and update all documents to match."
                    })
                    continue

            # Deadline conflict check
            if topic_a == 'deadline':
                if na['nums'] and nb['nums'] and set(na['nums']) != set(nb['nums']):
                    conflicts.append({
                        'conflict': 'Deadline',
                        'docA': s_a,
                        'docB': s_b,
                        'explanation': f"Different dates found: ({na['nums'][0]}) vs ({nb['nums'][0]}).",
                        'suggestion': "Clarify the exact deadline date."
                    })
                    continue

    # Dedupe conflicts by text
    unique = []
    seen = set()
    for c in conflicts:
        key = (c['docA'], c['docB'])
        if key not in seen:
            unique.append(c)
            seen.add(key)
    return unique