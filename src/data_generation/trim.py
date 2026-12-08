"""Disk trimming after a capture finishes (2026-12-08 policy, approved by the user).

Accepted capture: raw image frames that are not hard-linked into the delivered sample are removed; the first and last
raw RGB frames stay for figures. Rejected capture: all image frames are removed after a small preview video is made.
Every JSON report, log, the USD scene and geometry audit stay. Each removed file is listed with its size and SHA-256 in
trim_record.json, so the trim is auditable (the frames themselves are not recoverable).
"""
import hashlib
import json
from pathlib import Path

IMAGE_FOLDERS = ('rgb', 'depth', 'masks', 'amodal_masks')


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def frame_files(root):
    root = Path(root)
    for folder in IMAGE_FOLDERS:
        directory = root / folder
        if directory.is_dir():
            yield from sorted(p for p in directory.iterdir() if p.is_file() and p.suffix in ('.png', '.npy', '.npz'))


def preview(raw, out, step=3, width=320):
    """Low-resolution MP4 of the raw RGB frames (rejected attempts keep this instead of the frames)."""
    frames = sorted((Path(raw) / 'rgb').glob('*.png'))[::step]
    if not frames:
        return None
    import imageio.v2 as iio
    import numpy as np
    from PIL import Image
    with iio.get_writer(out, fps=30 / step, codec='libx264', quality=6, macro_block_size=8) as writer:
        for path in frames:
            image = Image.open(path).convert('RGB')
            image = image.resize((width, round(image.height * width / image.width) // 8 * 8))
            writer.append_data(np.asarray(image))
    return str(out)


def plan_trim(output, accepted):
    """Files to remove: unshared raw frames (accepted) or every frame (rejected)."""
    output = Path(output)
    raw, sample = output / 'raw', output / 'sample'
    remove = []
    if accepted:
        rgb = sorted((raw / 'rgb').glob('*.png'))
        keep = {rgb[0], rgb[-1]} if rgb else set()
        for path in frame_files(raw):
            if path in keep or path.stat().st_nlink > 1:  # hard-linked into the delivered sample
                continue
            remove.append(path)
    else:
        remove = list(frame_files(raw)) + list(frame_files(sample))
    return remove


def trim_capture(output, accepted, dry_run=False):
    output = Path(output)
    record_path = output / 'trim_record.json'
    if record_path.exists():
        raise FileExistsError(f'{output} was already trimmed')
    remove = plan_trim(output, accepted)
    made_preview = None
    if not accepted and not dry_run:
        try:
            made_preview = preview(output / 'raw', output / 'rejected_preview.mp4')
        except Exception as exc:  # a missing encoder must not keep the frames forever; record it
            made_preview = f'preview failed: {type(exc).__name__}: {exc}'
    listing = [{'path': str(p.relative_to(output)), 'bytes': p.stat().st_size, 'sha256': sha256(p)} for p in remove]
    record = {'policy': 'accepted: unshared raw frames removed, first/last raw RGB kept' if accepted else
              'rejected: all image frames removed after a preview video',
              'accepted': accepted, 'removed_files': len(listing), 'removed_bytes': sum(r['bytes'] for r in listing),
              'preview': made_preview, 'dry_run': dry_run, 'files': listing}
    if not dry_run:
        for p in remove:
            p.unlink()
        with record_path.open('x') as stream:
            json.dump(record, stream, indent=1)
            stream.write('\n')
    return record
