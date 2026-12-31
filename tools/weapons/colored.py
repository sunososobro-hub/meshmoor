"""The buffers of a small part coloured on its corners (no pictures): points, normals, colours and indices, one view each."""


def buffers(arrays):
    """(P, N, C as float32 x 3, I as uint16) -> (binary data, bufferViews, accessors); the accessors are in that order"""
    blob, views, accessors = b'', [], []
    for i, a in enumerate(arrays):
        data = a.tobytes()
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data), 'target': 34963 if i == 3 else 34962})
        acc = {'bufferView': i, 'componentType': 5123 if i == 3 else 5126, 'count': len(a), 'type': 'SCALAR' if i == 3 else 'VEC3'}
        if i == 0:
            acc.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        accessors.append(acc)
        blob += data + b'\0' * (-len(data) % 4)
    return blob, views, accessors
