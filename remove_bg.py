from PIL import Image

def remove_background(image_path, output_path):
    img = Image.open(image_path).convert("RGBA")
    data = img.load()
    width, height = img.size
    
    # BFS queue for flood fill
    queue = []
    visited = set()
    
    # Add all border pixels to queue
    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))
    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))
        
    for x, y in queue:
        visited.add((x, y))
        
    def is_background(pixel):
        r, g, b, a = pixel
        # The background is white and grey checkerboard with compression artifacts
        # We assume background is generally light (all RGB > 175) and roughly neutral
        if r > 170 and g > 170 and b > 170:
            return True
        return False

    while queue:
        x, y = queue.pop(0)
        
        pixel = data[x, y]
        if is_background(pixel):
            # Make it transparent
            data[x, y] = (0, 0, 0, 0)
            
            # Check neighbors
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in visited:
                    visited.add((nx, ny))
                    queue.append((nx, ny))

    img.save(output_path)
    print("Background removed and saved to", output_path)

if __name__ == "__main__":
    remove_background('static/images/logo.png', 'static/images/logo_transparent.png')
