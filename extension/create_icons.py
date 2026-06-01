"""
Generate placeholder icons for the browser extension.
Run this script to create the icon PNG files.

Requirements: pip install Pillow
"""
from PIL import Image, ImageDraw
import os

def create_icons():
    # Ensure icons directory exists
    os.makedirs('icons', exist_ok=True)

    sizes = [16, 48, 128]
    color = (78, 201, 176)  # Teal color (#4ec9b0)

    for size in sizes:
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Draw rounded rectangle background
        padding = size // 8
        draw.rounded_rectangle(
            [padding, padding, size - padding, size - padding],
            radius=size // 6,
            fill=color
        )

        # Draw a simple "J" letter in white
        letter_size = size // 2
        center_x = size // 2
        center_y = size // 2
        bar_width = max(2, size // 8)

        # Vertical bar of J
        draw.rectangle([
            center_x - bar_width // 2,
            center_y - letter_size // 3,
            center_x + bar_width // 2,
            center_y + letter_size // 3
        ], fill='white')

        # Bottom curve of J (horizontal bar)
        draw.rectangle([
            center_x - letter_size // 3,
            center_y + letter_size // 3 - bar_width,
            center_x + bar_width // 2,
            center_y + letter_size // 3
        ], fill='white')

        filename = f'icons/icon{size}.png'
        img.save(filename)
        print(f'Created {filename}')

    print('\nIcons created successfully!')
    print('You can now load the extension in Chrome.')


if __name__ == '__main__':
    create_icons()
