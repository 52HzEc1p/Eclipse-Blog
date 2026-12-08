from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from PIL import Image, UnidentifiedImageError

MAX_IMAGE_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_IMAGE_FORMATS = {'PNG', 'JPEG', 'WEBP', 'GIF'}


class ImageValidationError(ValueError):
    """Raised when an uploaded image fails security or integrity validation."""


def validate_video_url(value):
    """Accept HTTP(S) links and same-origin video paths, including demo assets."""
    if value.startswith('/') and not value.startswith('//'):
        if '\\' not in value and not any(char.isspace() for char in value):
            return
        raise ValidationError('本地视频路径不能包含空白或反斜杠。')
    URLValidator(schemes=['http', 'https'])(value)


def validate_uploaded_image(uploaded_file) -> None:
    """Validate size, disallow SVG/XSS vectors, and verify real image bytes via Pillow."""
    if not uploaded_file:
        raise ImageValidationError('请选择要上传的图片')

    size = getattr(uploaded_file, 'size', None)
    if size is not None and size > MAX_IMAGE_UPLOAD_BYTES:
        raise ImageValidationError('图片大小不能超过 10 MB')

    name = getattr(uploaded_file, 'name', '') or ''
    ext = Path(name).suffix.lower()
    content_type = (getattr(uploaded_file, 'content_type', '') or '').lower()

    if ext == '.svg' or 'svg' in content_type:
        raise ImageValidationError('出于安全考虑不支持上传 SVG，请使用 PNG / JPG / WebP / GIF')

    if content_type and not content_type.startswith('image/'):
        raise ImageValidationError('只能上传图片文件')

    try:
        if hasattr(uploaded_file, 'seek'):
            uploaded_file.seek(0)
        with Image.open(uploaded_file) as img:
            img_format = (img.format or '').upper()
            img.verify()
    except (UnidentifiedImageError, OSError, ValueError):
        raise ImageValidationError('文件内容不是有效的图片，请检查后重试')
    finally:
        if hasattr(uploaded_file, 'seek'):
            uploaded_file.seek(0)

    if img_format not in ALLOWED_IMAGE_FORMATS:
        raise ImageValidationError(f'暂不支持 {img_format or "该"} 格式，请使用 PNG / JPG / WebP / GIF')
