"""Static token directory, delta-coded postings and separately paged display rows."""
from base64 import b64encode
import json
import re
import unicodedata

BUDGET = 64 * 1024  # uncompressed UTF-8 bytes, including the root and hot terms
# Classic external scripts work on file: too. Only JSON literals follow this
# fixed assignment. No string interpolation into executable expressions.
PREFIX = b'document.currentScript.payload='
SLOTS = 64
KINDS = ('learn', 'wiki', 'papers', 'ideas', 'problems', 'questions', 'people',
         'decisions', 'timeline', 'projects', 'video', 'case', 'pages')


def words(text):
    # Same folding and token boundaries as shell/search.js.
    folded = unicodedata.normalize('NFKD', text.lower())
    return re.findall(r'[^\W_]+', ''.join(c for c in folded if not unicodedata.category(c).startswith('M')))


def encode(value):
    return json.dumps(value, separators=(',', ':'), ensure_ascii=False).encode()


class Posting:
    """One increasing sequence of row addresses per word. Low bit marks title matches."""
    __slots__ = ('last', 'data')

    def __init__(self):
        self.last = 0
        self.data = bytearray()

    def add(self, address, title):
        value = (address - self.last) * 2 + title
        self.last = address
        while value >= 128:
            self.data.append(128 | (value & 127))
            value >>= 7
        self.data.append(value)


def build(rows, labels, write, budget=BUDGET):
    """Stream documents. Retain only the compressed inverted index while building."""
    limit = min(BUDGET, budget) - len(PREFIX)
    if limit < 900:
        raise ValueError('Search shard budget too small')

    def emit(name, payload):
        if len(payload) > limit:
            raise ValueError(f'Search shard {name} exceeds budget ({len(payload)} bytes)')
        write(name + '.js', PREFIX + payload)

    serial = 0

    def part(payload):
        nonlocal serial
        serial += 1
        emit(str(serial), payload)
        return serial

    def pages(entries, leaf):
        # Each directory entry gives the first term in the child. Even a very
        # large vocabulary needs no unbounded manifest.
        page, size, children = [], 2, []
        for key, value in entries:
            entry = encode([key, value])
            if page and size + len(entry) + 1 > limit:
                children.append((first, part(b'[' + b','.join(page) + b']')))
                page, size = [], 2
            if not page:
                first = key
            page.append(entry)
            size += len(entry) + 1
        if page:
            children.append((first, part(b'[' + b','.join(page) + b']')))
        if not leaf and len(children) >= len(entries):
            raise ValueError('Search directory exceeds budget')
        return children

    postings = {}
    block, size, count, docs = 0, 2, 0, []
    for row in rows:
        kind = KINDS.index(row['kind'])
        data = encode(row)
        if len(data) + 2 > limit:
            # Even a single long wiki article can exceed a page. Split it
            # without dropping matches or breaking UTF-8 characters.
            text = row['text']
            step = limit // 6
            chunks = [part(encode(text[i:i+step])) for i in range(0, len(text), step)]
            data = encode(dict(row, text=chunks))
        if docs and (len(docs) == SLOTS or size + len(data) + 1 > limit):
            emit('r'+str(block), b'[' + b','.join(docs) + b']')
            docs, size = [], 2
            block += 1
        address = (block * SLOTS + len(docs)) * len(KINDS) + kind
        docs.append(data)
        size += len(data) + 1
        count += 1
        # A paper title is context on every paragraph. Index it just once
        # on the landing row, so a title query doesn't return the whole paper.
        heading = [] if row['kind'] == 'papers' and '#' in row['url'] else words(row['title'])
        title = set(heading)
        terms = title.union(words(row['text']), words(row.get('aliases', '')))
        for term in terms:
            if len(term) <= 120:
                if term not in postings:
                    postings[term] = Posting()
                postings[term].add(address, term in title)
        exact = '=' + ' '.join(heading)
        if heading and len(exact) <= 121:
            postings.setdefault(exact, Posting()).add(address, True)
    if not docs:
        raise ValueError('Empty search index')
    emit('r'+str(block), b'[' + b','.join(docs) + b']')

    def entries():
        for term in sorted(postings, key=lambda word: word.encode('utf-16-be')):
            raw = b64encode(postings.pop(term).data)
            if len(raw) < limit // 3:
                yield term, raw.decode('ascii')
            else:
                # The client joins before decoding, including split varints.
                step = limit - 2
                yield term, [part(b'"'+raw[i:i+step]+b'"') for i in range(0, len(raw), step)]

    directory = pages(entries(), True)
    depth = 0
    while len(directory) > 1:
        directory = pages(directory, False)
        depth += 1
    emit('index', encode(dict(root=directory[0][1], depth=depth, slots=SLOTS,
                              kinds=KINDS, labels=labels, count=count, capacity=(block+1)*SLOTS)))
    return count
