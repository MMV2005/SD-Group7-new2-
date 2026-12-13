# Shared loading helpers for obstacle and bonus sprites.
import pygame
from pathlib import Path

# sprites.1: Find a matching image, preferring PNG files.
def resolve_image_path(path):
    # Resolve an asset path case-insensitively, preferring PNG when ambiguous.
    path = Path(path)
    extensions = ('.png', '.jpg', '.jpeg')

    if path.parent.is_dir():
        # Compare both names and extensions without case sensitivity.
        matches = [file for file in path.parent.iterdir() if file.is_file() and file.stem.casefold() == path.stem.casefold() and file.suffix.casefold() in extensions]

        # Test extensions in priority order, returning the first unambiguous match.
        for extension in extensions:
            candidates = [file for file in matches if file.suffix.casefold() == extension]

            if len(candidates) == 1:
                return candidates[0]

            if len(candidates) > 1:
                exact = path.with_suffix(extension)

                # When duplicate files share an extension, prefer an exact path match.
                if exact in candidates:
                    return exact

                raise ValueError(f"Multiple images match {path}: {candidates}")

    # Include every attempted extension in the error to help locate missing assets.
    tried = ', '.join(path.stem + extension for extension in extensions)

    raise FileNotFoundError(f"No image found in {path.parent.resolve()}: {tried}. Check the folder and filename.")

# Load the image found by the resolver above.
def load_image(path):
    # Load the image found by the resolver above.
    return pygame.image.load(str(resolve_image_path(path)))

# sprites.2: Use the same maximum box and scale for every pose.
def load_frames(paths, max_size, trim=True):
    # Trim each pose first so transparent padding does not distort scale selection.
    sources = []
    for path in paths:
        image = load_image(path).convert_alpha()
        if trim:
            # Discard invisible borders before measuring the frame dimensions.
            bounds = image.get_bounding_rect(min_alpha=20)
            if not bounds.width or not bounds.height:
                raise ValueError(f"Image is empty: {path}")
            image = image.subsurface(bounds).copy()
        sources.append(image)
    # Fit the largest pose inside one shared canvas to keep animation frames aligned.
    width = max(s.get_width() for s in sources)
    height = max(s.get_height() for s in sources)
    ratio = min(max_size[0] / width, max_size[1] / height)
    canvas_size = (max(1, round(width * ratio)), max(1, round(height * ratio)))
    # Use one ratio for all frames so animation poses keep a consistent scale.
    frames = []
    for source in sources:
        # Center each scaled pose on the common canvas to prevent animation jitter.
        size = (max(1, round(source.get_width() * ratio)), max(1, round(source.get_height() * ratio)))
        image = pygame.transform.scale(source, size)
        canvas = pygame.Surface(canvas_size, pygame.SRCALPHA)
        canvas.blit(image, image.get_rect(center=(canvas_size[0] // 2, canvas_size[1] // 2)))
        frames.append(canvas)
    return frames
