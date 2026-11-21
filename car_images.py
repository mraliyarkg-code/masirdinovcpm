# car_images.py
import os

# Сюда ты будешь добавлять пути к картинкам, когда они появятся.
# Пример: 153: "images/cars/153.jpg"
CAR_IMAGE_MAP = {
    # 0: "images/cars/0.jpg",
    # 14: "images/cars/14.jpg",
    # 153: "images/cars/153.jpg",
}

def get_car_image_path(car_id: int) -> str:
    """Возвращает путь к картинке, если она есть, иначе None"""
    path = CAR_IMAGE_MAP.get(car_id)
    if path and os.path.exists(path):
        return path
    return None