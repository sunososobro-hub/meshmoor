"""The .glb container (glTF 2.0 binary): JSON and binary data in, bytes out, and back. What the JSON says is the caller's business."""
import json, os, struct

MAGIC, VERSION, JSON, BIN = 0x46546C67, 2, 0x4E4F534A, 0x004E4942
HEAD, CHUNK, ALIGN = 12, 8, 4                            # bytes: file header, chunk header, every chunk ends on this

def pad(b, fill=b'\0'):
    return b + fill * (-len(b) % ALIGN)

def pack(j, data):
    t = pad(json.dumps(j, separators=(',', ':')).encode(), b' '); data = pad(data)
    return b''.join((struct.pack('<III', MAGIC, VERSION, HEAD + 2 * CHUNK + len(t) + len(data)),
                     struct.pack('<II', len(t), JSON), t, struct.pack('<II', len(data), BIN), data))

def unpack(b):
    """(json, binary data); ValueError when it is not a whole glb"""
    if len(b) < HEAD + CHUNK or struct.unpack_from('<III', b) != (MAGIC, VERSION, len(b)): raise ValueError('not a whole glb')
    out, at = {}, HEAD
    while at + CHUNK <= len(b):
        size, kind = struct.unpack_from('<II', b, at); at += CHUNK
        if at + size > len(b): raise ValueError('a chunk runs past the end')
        out.setdefault(kind, b[at:at + size]); at += size
    if JSON not in out: raise ValueError('no JSON chunk')
    return json.loads(out[JSON]), out.get(BIN, b'')

def save(path, j, data):
    with open(path, 'wb') as f: f.write(pack(j, data))

def load(path):
    with open(path, 'rb') as f: return unpack(f.read())
