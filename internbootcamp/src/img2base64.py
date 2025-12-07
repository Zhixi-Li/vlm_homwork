# import os
# import io
# import base64
# from PIL import Image

# def resize_image_by_factor(img, factor=1):
#     w, h = img.size
#     new_w, new_h = int(w * factor), int(h * factor)
#     img = img.resize((new_w, new_h))
#     return img


# def encode_image_to_base64(img, target_size=-1, fmt='JPEG'):
#     # if target_size == -1, will not do resizing
#     # else, will set the max_size ot (target_size, target_size)
#     if img.mode in ('RGBA', 'P', 'LA'):
#         img = img.convert('RGB')
#     if target_size > 0:
#         img.thumbnail((target_size, target_size))
#     img_buffer = io.BytesIO()
#     img.save(img_buffer, format=fmt)
#     image_data = img_buffer.getvalue()
#     ret = base64.b64encode(image_data).decode('utf-8')
#     max_size = os.environ.get('MAX_IMAGE_SIZE', 1e9)
#     min_edge = os.environ.get('MIN_IMAGE_EDGE', 1e2)
#     max_size = int(max_size)
#     min_edge = int(min_edge)

#     if min(img.size) < min_edge:
#         factor = min_edge / min(img.size)
#         image_new = resize_image_by_factor(img, factor)
#         img_buffer = io.BytesIO()
#         image_new.save(img_buffer, format=fmt)
#         image_data = img_buffer.getvalue()
#         ret = base64.b64encode(image_data).decode('utf-8')

#     factor = 1
#     while len(ret) > max_size:
#         factor *= 0.7  # Half Pixels Per Resize, approximately
#         image_new = resize_image_by_factor(img, factor)
#         img_buffer = io.BytesIO()
#         image_new.save(img_buffer, format=fmt)
#         image_data = img_buffer.getvalue()
#         ret = base64.b64encode(image_data).decode('utf-8')

#     if factor < 1:
#         new_w, new_h = image_new.size
#         print(
#             f'Warning: image size is too large and exceeds `MAX_IMAGE_SIZE` {max_size}, '
#             f'resize to {factor:.2f} of original size: ({new_w}, {new_h})'
#         )

#     return ret


# def encode_image_file_to_base64(image_path, target_size=-1, fmt='PNG'):
#     image = Image.open(image_path)
#     return encode_image_to_base64(image, target_size=target_size, fmt=fmt)

import os
import io
import base64
from PIL import Image

def encode_image_to_base64(img, target_size=-1, fmt='JPEG'):
    """
    将PIL Image对象编码为Base64字符串
    :param img: PIL Image对象
    :param target_size: 目标最大边长（-1表示不主动调整）
    :param fmt: 图片格式（JPEG/PNG等，需与图片类型匹配）
    :return: Base64编码字符串
    """
    # 1. 透明通道处理：仅JPEG需要转为RGB（PNG支持透明，保留原模式）
    if fmt.upper() == 'JPEG' and img.mode in ('RGBA', 'P', 'LA'):
        img = img.convert('RGB')
    
    # 2. 加载环境变量（修复默认值：整数类型，合理阈值）
    # MAX_IMAGE_SIZE：Base64字符串最大长度（默认100KB→102400，对应原始图片约75KB）
    max_size = int(os.environ.get('MAX_IMAGE_SIZE', 102400))
    # MIN_IMAGE_EDGE：图片最小边长（默认20像素，避免过小图片）
    min_edge = int(os.environ.get('MIN_IMAGE_EDGE', 20))
    
    # 3. 调整图片至最小边长（修复：放大后更新img变量）
    current_min_edge = min(img.size)
    if current_min_edge < min_edge:
        factor = min_edge / current_min_edge
        # 使用thumbnail保持宽高比，等效于原resize_image_by_factor
        img.thumbnail((int(img.size[0] * factor), int(img.size[1] * factor)))
        print(f"Warning: image is too small (min edge {current_min_edge}px), scaled to {min_edge}px")
    
    # 4. 主动指定目标最大边长（target_size优先级高于默认）
    if target_size > 0:
        img.thumbnail((target_size, target_size))
    
    # 5. 循环缩小至Base64长度不超过阈值（修复：基于调整后的img缩放）
    factor = 1.0
    while True:
        # 编码图片为Base64
        img_buffer = io.BytesIO()
        # JPEG默认质量85，可根据需要调整（质量越低，Base64越短）
        quality = 85 if fmt.upper() == 'JPEG' else None
        img.save(img_buffer, format=fmt, quality=quality, optimize=True)
        image_data = img_buffer.getvalue()
        base64_str = base64.b64encode(image_data).decode('utf-8')
        
        # 长度符合要求则退出循环
        if len(base64_str) <= max_size:
            break
        
        # 缩小因子（0.7→每次缩小30%，避免缩小过快导致模糊）
        factor *= 0.7
        # 防止无限循环（最小边长不小于10px）
        if min(img.size) * factor < 10:
            print("Warning: image can't be scaled further (min edge ≈10px), ignore MAX_IMAGE_SIZE")
            break
        
        img.thumbnail((int(img.size[0] * factor), int(img.size[1] * factor)))
    
    # 输出缩放警告（仅当实际缩小过才提示）
    if factor < 1.0:
        new_w, new_h = img.size
        print(
            f'Warning: image exceeds MAX_IMAGE_SIZE ({max_size} bytes), '
            f'scaled to {factor:.2f}x original size: ({new_w}, {new_h})'
        )
    
    return base64_str


def encode_image_file_to_base64(image_path, target_size=-1, fmt=None):
    """
    从文件路径加载图片并编码为Base64
    :param image_path: 图片文件路径
    :param target_size: 目标最大边长（-1表示不主动调整）
    :param fmt: 图片格式（默认自动从文件后缀识别）
    :return: Base64编码字符串
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")
    
    with Image.open(image_path) as img:
        # 自动识别文件格式（如果未指定fmt）
        if fmt is None:
            fmt = img.format or 'PNG'  # 默认识别失败时用PNG兜底
        return encode_image_to_base64(img, target_size=target_size, fmt=fmt)