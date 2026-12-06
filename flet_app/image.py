from __future__ import annotations

import flet as ft

from ai_elements.image import GeneratedImage


class ImagePanel(ft.Column):
    """Flet renderer for generated/base64 images."""

    def __init__(self, image: GeneratedImage | None = None, **kwargs):
        super().__init__(spacing=8, **kwargs)
        self.image = image
        self._img = ft.Image(src=image.src if image else None, width=320, height=180, fit=ft.ImageFit.CONTAIN, border_radius=8)
        self._caption = ft.Text(image.alt if image and image.alt else "Generated image", size=11, color=ft.Colors.OUTLINE)
        self.controls = [self._img, self._caption]

    def set_image(self, image: GeneratedImage) -> None:
        self.image = image
        self._img.src = image.src
        self._caption.value = image.alt or "Generated image"
        if self.page:
            self.update()
