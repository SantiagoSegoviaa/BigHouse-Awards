from io import BytesIO

from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

register_heif_opener()

AVATAR_SIZE = 512
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "HEIF"}


def process_avatar(data: bytes) -> bytes:
    """Recibe la imagen original y devuelve un WebP de 512x512, sin EXIF."""
    img = Image.open(BytesIO(data))
    if img.format not in ALLOWED_FORMATS:
        raise ValueError(f"unsupported format: {img.format}")

    img = ImageOps.exif_transpose(img)
    img = img.convert("RGBA")
    img = ImageOps.fit(img, (AVATAR_SIZE, AVATAR_SIZE), method=Image.Resampling.LANCZOS)

    out = BytesIO()
    img.save(out, "WEBP", quality=85)
    return out.getvalue()