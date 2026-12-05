"""Miniatura de Melodic Saint: el cuadro fijo del video, nunca la intro negra."""
from pathlib import Path

from core import youtube
from core import melodic_saint as ms


def save(still, output):
    """Convierte el cuadro fijo 1920×1080 en la miniatura JPG 1280×720."""
    from PIL import Image
    with Image.open(still) as frame:
        frame.resize((1280, 720), Image.Resampling.LANCZOS).convert('RGB').save(output, quality=90)
    return output


def send(video_id, thumbnail, tokens_dir=None):
    """Aplica la miniatura a un video ya subido. False si YouTube la rechaza."""
    from googleapiclient.http import MediaFileUpload
    media = None
    try:
        media = MediaFileUpload(str(thumbnail))
        service = youtube._service(youtube._load_credentials(ms.TOKEN_NAME, tokens_dir))
        service.thumbnails().set(videoId=video_id, media_body=media).execute()
        return True
    except Exception:
        return False
    finally:
        if media is not None:
            media.stream().close()


def repair(entry, images, assets, folder, tokens_dir=None, sender=send):
    """Rehace la miniatura de una publicación registrada a partir de su fondo."""
    from core.melodic_saint_render import make_frames
    row = next((r for r in images if r['id'] == entry['background_id']), None)
    if row is None:
        return False
    folder = Path(folder)
    image, still = folder / 'background.jpg', folder / 'still.png'
    assets.download(row['path'], image, 20 * 1024 ** 2, rev=row['rev'])
    make_frames(image, ms.PHRASES[int(entry['phrase_id'])], folder / 'intro.png', still)
    return sender(entry['youtube_id'], save(still, folder / 'thumbnail.jpg'), tokens_dir)
