from PIL import Image

def test_image_resize():
    img = Image.new("RGB", (500, 300))
    img.thumbnail((150, 150))
    assert img.size[0] <= 150
    assert img.size[1] <= 150
