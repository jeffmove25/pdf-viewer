"""
viewer.py
=========
Componente de visualización del PDF.
Muestra la página renderizada en un Canvas con scrollbars
y gestiona los eventos de mouse para selección de áreas,
así como la interacción con overlays (elementos pendientes:
imágenes y cuadros de texto).
"""

import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk
from app.edit_manager import TYPE_IMAGE, TYPE_TEXTBOX, PendingElement


class PDFViewer(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)

        # Referencias de imagen de fondo
        self._photo_image: ImageTk.PhotoImage | None = None
        self._image_id: int | None = None

        # Referencias de imágenes de overlay
        self._overlay_images: dict[str, ImageTk.PhotoImage] = {}

        # Estado de la vista previa de overlays
        self._zoom = 1.0
        self._selected_overlay_id: str | None = None

        # Estado de interacción (mouse)
        self._interaction_mode = "none"  # "none", "drag_rect", "move_overlay", "resize_overlay"
        self._drag_start_pos: tuple[float, float] | None = None
        self._drag_start_rect: list[float] | None = None
        self._active_handle: str | None = None
        self._selection_rect_id: int | None = None

        # Callbacks públicos asignados desde main.py
        self.on_area_selected = None        # fn(pdf_x0, pdf_y0, pdf_x1, pdf_y1)
        self.on_single_click = None         # fn(pdf_x, pdf_y)
        self.on_overlay_selected = None     # fn(el_id)
        self.on_overlay_moved = None        # fn(el_id, new_pdf_rect)
        self.on_overlay_resized = None      # fn(el_id, new_pdf_rect)

        self._build_ui()
        self._bind_events()

    # ────────────────────────────────────────────────
    # Construcción de UI
    # ────────────────────────────────────────────────

    def _build_ui(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            self,
            bg="#1a1a2e",
            highlightthickness=0,
            cursor="crosshair",
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")

        self.v_scroll = ctk.CTkScrollbar(self, orientation="vertical", command=self.canvas.yview)
        self.v_scroll.grid(row=0, column=1, sticky="ns")

        self.h_scroll = ctk.CTkScrollbar(self, orientation="horizontal", command=self.canvas.xview)
        self.h_scroll.grid(row=1, column=0, sticky="ew")

        self.canvas.configure(yscrollcommand=self.v_scroll.set, xscrollcommand=self.h_scroll.set)

        self.canvas.create_text(
            400, 300,
            text="📄 Abre un archivo PDF para comenzar",
            fill="#555577", font=("Segoe UI", 16), tags="placeholder",
        )

    # ────────────────────────────────────────────────
    # Visualización de la página base
    # ────────────────────────────────────────────────

    def display_image(self, pil_image, zoom: float):
        self._zoom = zoom
        self._photo_image = ImageTk.PhotoImage(pil_image)
        
        # Eliminar sólo la página base para mantener overlays si se quiere, 
        # pero normalmente main.py re-dibuja overlays inmediatamente después
        self.canvas.delete("page", "shadow", "placeholder")
        self._image_id = None

        margin = 20
        img_w, img_h = pil_image.width, pil_image.height
        self.canvas.configure(scrollregion=(0, 0, img_w + margin * 2, img_h + margin * 2))

        self.canvas.create_rectangle(
            margin + 4, margin + 4, margin + img_w + 4, margin + img_h + 4,
            fill="#0d0d1a", outline="", tags="shadow"
        )
        self._image_id = self.canvas.create_image(
            margin, margin, anchor="nw", image=self._photo_image, tags="page"
        )
        # Bajar la imagen al fondo
        self.canvas.tag_lower("page")
        self.canvas.tag_lower("shadow")

    def get_image_offset(self) -> tuple[int, int]:
        return (20, 20)

    def clear(self):
        self.canvas.delete("all")
        self._photo_image = None
        self._image_id = None
        self._overlay_images.clear()
        self.canvas.configure(scrollregion=(0, 0, 800, 600))
        self.canvas.create_text(
            400, 300, text="📄 Abre un archivo PDF para comenzar",
            fill="#555577", font=("Segoe UI", 16), tags="placeholder",
        )

    # ────────────────────────────────────────────────
    # Overlays
    # ────────────────────────────────────────────────

    def draw_overlays(self, overlays: list[PendingElement], selected_id: str | None):
        """Dibuja todos los elementos pendientes encima del PDF."""
        self.canvas.delete("overlay")
        self.canvas.delete("handle")
        self._overlay_images.clear()
        self._selected_overlay_id = selected_id

        off_x, off_y = self.get_image_offset()
        zoom = self._zoom

        for el in overlays:
            # Coords PDF -> Coords Canvas
            cx0 = off_x + el.rect[0] * zoom
            cy0 = off_y + el.rect[1] * zoom
            cx1 = off_x + el.rect[2] * zoom
            cy1 = off_y + el.rect[3] * zoom
            cw = max(1, int(cx1 - cx0))
            ch = max(1, int(cy1 - cy0))

            tags = ("overlay", f"overlay_{el.id}")

            if el.type == TYPE_IMAGE:
                path = el.data.get("path")
                if path:
                    try:
                        img = Image.open(path)
                        # Resize rápido para canvas preview
                        img = img.resize((cw, ch), Image.LANCZOS)
                        p_img = ImageTk.PhotoImage(img)
                        self._overlay_images[el.id] = p_img
                        self.canvas.create_image(
                            cx0, cy0, anchor="nw", image=p_img, tags=tags
                        )
                    except Exception:
                        self.canvas.create_rectangle(
                            cx0, cy0, cx1, cy1,
                            fill="#333", outline="red", width=2, tags=tags
                        )
                        self.canvas.create_text(
                            cx0 + cw/2, cy0 + ch/2, text="[Error Imagen]",
                            fill="red", tags=tags
                        )
            
            elif el.type == TYPE_TEXTBOX:
                # Fondo
                self.canvas.create_rectangle(
                    cx0, cy0, cx1, cy1,
                    fill="#ffffe0", outline="#999", tags=tags
                )
                # Texto preview aproximado (el PDF engine lo dibuja exacto luego)
                text = el.data.get("text", "")
                fz = int(el.data.get("fontsize", 12) * zoom)
                r, g, b = el.data.get("color", (0,0,0))
                color_hex = f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"
                self.canvas.create_text(
                    cx0 + 4, cy0 + 4, anchor="nw",
                    text=text, font=("Helvetica", fz), fill=color_hex, tags=tags,
                    width=max(10, cw - 8)
                )

            # Dibujar rect de selección y handles si está seleccionado
            if el.id == selected_id:
                # Borde azul indicador
                self.canvas.create_rectangle(
                    cx0, cy0, cx1, cy1,
                    outline="#007bff", width=2, dash=(4,4), tags=("overlay", f"sel_{el.id}")
                )
                self._draw_handles(cx0, cy0, cx1, cy1, el.id)

    def _draw_handles(self, x0, y0, x1, y1, el_id):
        positions = {
            "nw": (x0, y0), "n": ((x0+x1)/2, y0), "ne": (x1, y0),
            "w": (x0, (y0+y1)/2), "e": (x1, (y0+y1)/2),
            "sw": (x0, y1), "s": ((x0+x1)/2, y1), "se": (x1, y1)
        }
        r = 4
        for handle_name, (hx, hy) in positions.items():
            self.canvas.create_rectangle(
                hx - r, hy - r, hx + r, hy + r,
                fill="#007bff", outline="white",
                tags=("handle", f"handle_{handle_name}", f"handle_{el_id}")
            )

    # ────────────────────────────────────────────────
    # Eventos de mouse
    # ────────────────────────────────────────────────

    def _bind_events(self):
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_press)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_release)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Button-4>", self._on_mousewheel)
        self.canvas.bind("<Button-5>", self._on_mousewheel)

    def _get_overlay_by_tag(self, tags) -> str | None:
        """Extrae el id del overlay a partir de sus tags."""
        for t in tags:
            if t.startswith("overlay_"):
                return t.replace("overlay_", "")
        return None

    def _get_handle_by_tag(self, tags) -> str | None:
        """Extrae el tipo de handle (nw, e, etc) a partir de sus tags."""
        for t in tags:
            if t.startswith("handle_") and not t.startswith("handle_sel"):
                parts = t.split("_")
                if len(parts) == 2: # handle_{name}
                    return parts[1]
        return None

    def _on_mouse_press(self, event):
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        self._drag_start_pos = (cx, cy)
        
        # Encontrar qué se clicleó (en orden de arriba hacia abajo)
        clicked_items = self.canvas.find_overlapping(cx-2, cy-2, cx+2, cy+2)
        
        handle_type = None
        overlay_id = None
        
        # Buscar handles primero, luego overlays
        for item in reversed(clicked_items):
            tags = self.canvas.gettags(item)
            if "handle" in tags:
                handle_type = self._get_handle_by_tag(tags)
                # el tag handle_{el_id} está en [2]
                for t in tags:
                    if t.startswith("handle_") and len(t.split("_")) == 3:
                        overlay_id = t.split("handle_")[1]
                break
            elif "overlay" in tags:
                overlay_id = self._get_overlay_by_tag(tags)
                break

        if handle_type and self._selected_overlay_id:
            # Iniciar resize
            self._interaction_mode = "resize_overlay"
            self._active_handle = handle_type
            # Guardamos el bbox inicial en coordenadas PDF (para cálculos precisos)
            # Como on_overlay_selected debe manejar estado, el manager lo tiene.
            # Mejor pedimos el rect del _selected_id si lo necesitamos, o lo pasamos.
            # Simificamos convirtiendo las coordenadas actuales del bounding box de "overlay_{id}" a PDF.
            bbox = self.canvas.bbox(f"overlay_{self._selected_overlay_id}")
            if bbox:
                off_x, off_y = self.get_image_offset()
                self._drag_start_rect = [
                    (bbox[0] - off_x) / self._zoom,
                    (bbox[1] - off_y) / self._zoom,
                    (bbox[2] - off_x) / self._zoom,
                    (bbox[3] - off_y) / self._zoom
                ]
            else:
                self._interaction_mode = "none"

        elif overlay_id:
            # Seleccionar overlay e iniciar move
            if overlay_id != self._selected_overlay_id:
                if self.on_overlay_selected:
                    self.on_overlay_selected(overlay_id)
            self._interaction_mode = "move_overlay"
            bbox = self.canvas.bbox(f"overlay_{overlay_id}")
            if bbox:
                off_x, off_y = self.get_image_offset()
                self._drag_start_rect = [
                    (bbox[0] - off_x) / self._zoom,
                    (bbox[1] - off_y) / self._zoom,
                    (bbox[2] - off_x) / self._zoom,
                    (bbox[3] - off_y) / self._zoom
                ]

        else:
            # Clic en fondo -> deseleccionar y normal drag
            if self._selected_overlay_id:
                if self.on_overlay_selected:
                    self.on_overlay_selected(None)  # None = deselect
            self._interaction_mode = "drag_rect"
            if self._selection_rect_id:
                self.canvas.delete(self._selection_rect_id)
                self._selection_rect_id = None

    def _on_mouse_drag(self, event):
        if not self._drag_start_pos:
            return
            
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        dx_pdf = (cx - self._drag_start_pos[0]) / self._zoom
        dy_pdf = (cy - self._drag_start_pos[1]) / self._zoom

        if self._interaction_mode == "drag_rect":
            x0, y0 = self._drag_start_pos
            if self._selection_rect_id:
                self.canvas.coords(self._selection_rect_id, x0, y0, cx, cy)
            else:
                self._selection_rect_id = self.canvas.create_rectangle(
                    x0, y0, cx, cy, outline="#00d4ff", width=2, dash=(4,4), tags="selection"
                )

        elif self._interaction_mode == "move_overlay" and self._selected_overlay_id and self._drag_start_rect:
            # Calculamos new spec
            r = self._drag_start_rect
            new_rect = (r[0]+dx_pdf, r[1]+dy_pdf, r[2]+dx_pdf, r[3]+dy_pdf)
            # No lo dibujamos visualmente frame a frame para no recargar (PyMuPDF renderizado sería costoso),
            # Podríamos disparar un re-draw local si es urgente, pero mejor esperar al release o actualizar el canvas.
            # Para feedback visual simple: movemos los tags canvas:
            dx = cx - self._drag_start_pos[0]
            dy = cy - self._drag_start_pos[1]
            self.canvas.move(f"overlay_{self._selected_overlay_id}", dx, dy)
            self.canvas.move(f"sel_{self._selected_overlay_id}", dx, dy)
            for h in ["nw", "n", "ne", "w", "e", "sw", "s", "se"]:
                self.canvas.move(f"handle_{h}", dx, dy)
            # Actualizamos start pos a current para deltas
            self._drag_start_pos = (cx, cy)
            # Actualizamos rect_start a lo actual
            self._drag_start_rect = [
                r[0]+dx_pdf, r[1]+dy_pdf, r[2]+dx_pdf, r[3]+dy_pdf
            ]

        elif self._interaction_mode == "resize_overlay" and self._selected_overlay_id and self._drag_start_rect:
            # Dejamos feedback visual estático o requerirá render.
            # Al hacerlo simple, no damos feedback de resize en vivo en overlay,
            # pero el rectángulo de selección sí puede darlo si lo deseamos.
            pass # (Feedback visual omitido por simplicidad durante el arrastre de resize)


    def _on_mouse_release(self, event):
        if not self._drag_start_pos:
            return

        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        cx0, cy0 = self._drag_start_pos

        if self._interaction_mode == "drag_rect":
            if self._selection_rect_id:
                self.canvas.delete(self._selection_rect_id)
                self._selection_rect_id = None
            
            threshold = 5
            if abs(cx - cx0) < threshold and abs(cy - cy0) < threshold:
                if self.on_single_click:
                    # Coords PDF en on_single_click se manejan en main, aquí pasamos canvas coords
                    self.on_single_click(cx0, cy0)
            else:
                self._emit_area_selected(min(cx0, cx), min(cy0, cy), max(cx0, cx), max(cy0, cy))

        elif self._interaction_mode == "move_overlay" and self._selected_overlay_id and self._drag_start_rect:
            if self.on_overlay_moved:
                self.on_overlay_moved(self._selected_overlay_id, tuple(self._drag_start_rect))

        elif self._interaction_mode == "resize_overlay" and self._selected_overlay_id and self._drag_start_rect:
            dx_pdf = (cx - self._drag_start_pos[0]) / self._zoom
            dy_pdf = (cy - self._drag_start_pos[1]) / self._zoom
            r = self._drag_start_rect
            
            x0, y0, x1, y1 = r
            h = self._active_handle
            
            if "n" in h: y0 += dy_pdf
            if "s" in h: y1 += dy_pdf
            if "w" in h: x0 += dx_pdf
            if "e" in h: x1 += dx_pdf

            # Normalizar
            new_r = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            # Prevenir tamaño < 10pt
            if new_r[2] - new_r[0] < 10 or new_r[3] - new_r[1] < 10:
                new_r = tuple(r) # cancel if too small

            if self.on_overlay_resized:
                self.on_overlay_resized(self._selected_overlay_id, new_r)

        self._drag_start_pos = None
        self._interaction_mode = "none"
        self._active_handle = None

    def _emit_area_selected(self, cx0, cy0, cx1, cy1):
        if self.on_area_selected:
            # Main can do canvas->pdf coord conversion
            self.on_area_selected(cx0, cy0, cx1, cy1)

    def _on_mousewheel(self, event):
        if event.num == 4:
            delta = -1
        elif event.num == 5:
            delta = 1
        else:
            delta = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(delta, "units")

