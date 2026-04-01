"""
dialogs.py
==========
Ventanas de diálogo modales para inserción de texto e imágenes.
Utilizan CustomTkinter para mantener coherencia visual con la app principal.
"""

import tkinter as tk
import customtkinter as ctk
from tkinter import colorchooser
from PIL import Image, ImageTk


class TextboxDialog(ctk.CTkToplevel):
    """
    Diálogo modal para que el usuario ingrese el contenido
    y opciones del cuadro de texto a insertar en el PDF.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Insertar Cuadro de Texto")
        self.geometry("420x380")
        self.resizable(False, False)
        self.grab_set()  # Modal: bloquea la ventana padre
        self.focus()

        # ── Resultado que será leído por el llamador ──
        self.result = None  # None si se cancela; dict si se confirma

        # Color de texto actual (negro por defecto)
        self._text_color = (0, 0, 0)
        self._text_color_hex = "#000000"

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

        # Centrar la ventana
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)

        # Título del diálogo
        ctk.CTkLabel(
            self, text="Cuadro de Texto", font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(20, 5), sticky="w")

        ctk.CTkLabel(self, text="Contenido del texto:").grid(
            row=1, column=0, padx=20, pady=(10, 2), sticky="w"
        )

        # Área de texto
        self.text_widget = ctk.CTkTextbox(self, height=120, width=380)
        self.text_widget.grid(row=2, column=0, padx=20, pady=2, sticky="ew")
        self.text_widget.focus()

        # Tamaño de fuente
        font_frame = ctk.CTkFrame(self, fg_color="transparent")
        font_frame.grid(row=3, column=0, padx=20, pady=(10, 0), sticky="ew")
        font_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(font_frame, text="Tamaño de fuente:").grid(
            row=0, column=0, padx=(0, 10), sticky="w"
        )
        self.fontsize_var = ctk.IntVar(value=12)
        self.fontsize_slider = ctk.CTkSlider(
            font_frame, from_=8, to=36, variable=self.fontsize_var, number_of_steps=28
        )
        self.fontsize_slider.grid(row=0, column=1, sticky="ew")
        self.fontsize_label = ctk.CTkLabel(font_frame, text="12 pt", width=50)
        self.fontsize_label.grid(row=0, column=2, padx=(5, 0))
        self.fontsize_var.trace_add(
            "write",
            lambda *_: self.fontsize_label.configure(
                text=f"{self.fontsize_var.get()} pt"
            ),
        )

        # Color del texto
        color_frame = ctk.CTkFrame(self, fg_color="transparent")
        color_frame.grid(row=4, column=0, padx=20, pady=(8, 0), sticky="ew")

        ctk.CTkLabel(color_frame, text="Color del texto:").grid(
            row=0, column=0, padx=(0, 10), sticky="w"
        )
        self.color_preview = ctk.CTkButton(
            color_frame,
            text="  Negro  ",
            fg_color=self._text_color_hex,
            hover_color=self._text_color_hex,
            text_color="white",
            width=100,
            command=self._pick_color,
        )
        self.color_preview.grid(row=0, column=1, sticky="w")

        # Botones de acción
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=5, column=0, padx=20, pady=20, sticky="ew")
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_frame, text="Cancelar", fg_color="gray40", command=self._on_cancel
        ).grid(row=0, column=0, padx=(0, 5), sticky="ew")

        ctk.CTkButton(
            btn_frame, text="✔ Insertar", command=self._on_confirm
        ).grid(row=0, column=1, padx=(5, 0), sticky="ew")

    def _pick_color(self):
        """Abre el selector de color del sistema."""
        color_data = colorchooser.askcolor(
            color=self._text_color_hex, title="Color del texto", parent=self
        )
        if color_data and color_data[0]:
            rgb_255 = color_data[0]
            self._text_color = tuple(c / 255 for c in rgb_255)
            self._text_color_hex = color_data[1]
            # Determinar si el texto del botón debe ser claro u oscuro
            luminance = 0.299 * rgb_255[0] + 0.587 * rgb_255[1] + 0.114 * rgb_255[2]
            text_col = "black" if luminance > 128 else "white"
            self.color_preview.configure(
                fg_color=self._text_color_hex,
                hover_color=self._text_color_hex,
                text_color=text_col,
                text=self._text_color_hex,
            )

    def _on_confirm(self):
        """Valida y guarda el resultado."""
        text = self.text_widget.get("1.0", "end").strip()
        if not text:
            self.text_widget.focus()
            return
        self.result = {
            "text": text,
            "fontsize": self.fontsize_var.get(),
            "color": self._text_color,
        }
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.destroy()


class ImageInsertDialog(ctk.CTkToplevel):
    """
    Diálogo modal para ajustar el tamaño de una imagen antes de insertarla.

    Muestra:
      - Preview en vivo de la imagen escalada
      - Slider de escala (10% – 300%)
      - Campos editables de Ancho y Alto en puntos PDF
      - Checkbox para mantener el aspect ratio

    Recibe:
      - image_path : ruta a la imagen seleccionada
      - initial_rect: (x0, y0, x1, y1) en puntos PDF (del arrastre del usuario)

    Retorna en self.result:
      - None si se cancela
      - tuple (x0, y0, x1, y1) con las dimensiones ajustadas
    """

    CANVAS_W = 440
    CANVAS_H = 190

    def __init__(self, parent, image_path: str, initial_rect: tuple):
        super().__init__(parent)
        self.title("Ajustar tamaño de imagen")
        self.geometry("480x560")
        self.resizable(False, False)
        self.grab_set()
        self.focus()

        self.result = None

        # Posición de inserción (esquina superior-izquierda del rect)
        self._x0 = initial_rect[0]
        self._y0 = initial_rect[1]
        init_w = max(10.0, initial_rect[2] - initial_rect[0])
        init_h = max(10.0, initial_rect[3] - initial_rect[1])

        # Guardar dimensiones base para calcular % de escala
        self._base_w = init_w
        self._base_h = init_h

        # Cargar imagen original para preview y aspect ratio
        try:
            self._pil_img = Image.open(image_path)
            orig_w, orig_h = self._pil_img.size
            self._aspect = orig_w / orig_h if orig_h else 1.0
            self._orig_info = f"Original: {orig_w} × {orig_h} px"
        except Exception:
            self._pil_img = None
            self._aspect = init_w / init_h if init_h else 1.0
            self._orig_info = "(no se pudo leer la imagen)"

        self._preview_photo = None  # Referencia para evitar GC

        # Variables mutables ligadas a los widgets
        self._lock_aspect = ctk.BooleanVar(value=True)
        self._width_var  = ctk.StringVar(value=str(round(init_w, 1)))
        self._height_var = ctk.StringVar(value=str(round(init_h, 1)))
        self._scale_var  = ctk.IntVar(value=100)

        # Flag para evitar ciclos en los callbacks de trace
        self._updating = False

        self._build_ui()
        self._setup_traces()
        self._update_preview()

        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

        # Centrar respecto al padre
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width()  - self.winfo_width())  // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    # ──────────────────────────────────────────────────
    # UI
    # ──────────────────────────────────────────────────

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)

        # Título
        ctk.CTkLabel(
            self, text="Ajustar Imagen",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, padx=20, pady=(20, 5), sticky="w")

        ctk.CTkLabel(
            self, text=self._orig_info,
            font=ctk.CTkFont(size=10), text_color="gray50"
        ).grid(row=1, column=0, padx=20, pady=(0, 8), sticky="w")

        # ── Preview canvas ────────────────────────────
        preview_bg = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=8)
        preview_bg.grid(row=2, column=0, padx=20, pady=(0, 12), sticky="ew")

        self._preview_canvas = tk.Canvas(
            preview_bg,
            width=self.CANVAS_W,
            height=self.CANVAS_H,
            bg="#1a1a2e",
            highlightthickness=0,
        )
        self._preview_canvas.pack(padx=10, pady=10)

        # ── Escala ────────────────────────────────────
        scale_frame = ctk.CTkFrame(self, fg_color="transparent")
        scale_frame.grid(row=3, column=0, padx=20, pady=4, sticky="ew")
        scale_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(scale_frame, text="Escala:", width=75, anchor="w").grid(
            row=0, column=0, sticky="w"
        )
        self._scale_slider = ctk.CTkSlider(
            scale_frame, from_=10, to=300,
            variable=self._scale_var, number_of_steps=290,
        )
        self._scale_slider.grid(row=0, column=1, sticky="ew", padx=(5, 8))
        self._scale_lbl = ctk.CTkLabel(scale_frame, text="100%", width=48)
        self._scale_lbl.grid(row=0, column=2)

        # ── Ancho / Alto ──────────────────────────────
        dims_frame = ctk.CTkFrame(self, fg_color="transparent")
        dims_frame.grid(row=4, column=0, padx=20, pady=4, sticky="ew")
        dims_frame.grid_columnconfigure((1, 3), weight=1)

        ctk.CTkLabel(dims_frame, text="Ancho (pt):", anchor="w", width=85).grid(
            row=0, column=0, sticky="w"
        )
        ctk.CTkEntry(dims_frame, textvariable=self._width_var, width=90).grid(
            row=0, column=1, padx=(4, 16), sticky="ew"
        )
        ctk.CTkLabel(dims_frame, text="Alto (pt):", anchor="w", width=75).grid(
            row=0, column=2, sticky="w"
        )
        ctk.CTkEntry(dims_frame, textvariable=self._height_var, width=90).grid(
            row=0, column=3, padx=(4, 0), sticky="ew"
        )

        # ── Aspect ratio ──────────────────────────────
        ctk.CTkCheckBox(
            self,
            text="Mantener proporción (aspect ratio)",
            variable=self._lock_aspect,
            onvalue=True, offvalue=False,
        ).grid(row=5, column=0, padx=20, pady=(8, 4), sticky="w")

        # ── Botones ───────────────────────────────────
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=6, column=0, padx=20, pady=(12, 20), sticky="ew")
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_frame, text="Cancelar",
            fg_color="gray40", command=self._on_cancel
        ).grid(row=0, column=0, padx=(0, 5), sticky="ew")

        ctk.CTkButton(
            btn_frame, text="✔ Insertar imagen",
            command=self._on_confirm
        ).grid(row=0, column=1, padx=(5, 0), sticky="ew")

    # ──────────────────────────────────────────────────
    # Trazas / eventos
    # ──────────────────────────────────────────────────

    def _setup_traces(self):
        self._scale_var.trace_add("write", self._on_scale_change)
        self._width_var.trace_add("write", self._on_width_change)
        self._height_var.trace_add("write", self._on_height_change)

    def _on_scale_change(self, *_):
        if self._updating:
            return
        self._updating = True
        try:
            pct = self._scale_var.get() / 100.0
            new_w = round(self._base_w * pct, 1)
            new_h = round(self._base_h * pct, 1)
            self._width_var.set(str(new_w))
            self._height_var.set(str(new_h))
            self._scale_lbl.configure(text=f"{self._scale_var.get()}%")
            self._update_preview()
        finally:
            self._updating = False

    def _on_width_change(self, *_):
        if self._updating:
            return
        self._updating = True
        try:
            w = float(self._width_var.get())
            if self._lock_aspect.get() and self._aspect:
                self._height_var.set(str(round(w / self._aspect, 1)))
            if self._base_w > 0:
                pct = int(round((w / self._base_w) * 100))
                self._scale_var.set(max(10, min(300, pct)))
                self._scale_lbl.configure(text=f"{pct}%")
            self._update_preview()
        except (ValueError, tk.TclError):
            pass
        finally:
            self._updating = False

    def _on_height_change(self, *_):
        if self._updating:
            return
        self._updating = True
        try:
            h = float(self._height_var.get())
            if self._lock_aspect.get() and self._aspect:
                self._width_var.set(str(round(h * self._aspect, 1)))
            self._update_preview()
        except (ValueError, tk.TclError):
            pass
        finally:
            self._updating = False

    # ──────────────────────────────────────────────────
    # Preview
    # ──────────────────────────────────────────────────

    def _update_preview(self):
        """Re-renderiza el canvas de preview con la imagen al tamaño actual."""
        if not self._pil_img:
            return
        try:
            w = max(1.0, float(self._width_var.get()))
            h = max(1.0, float(self._height_var.get()))
        except (ValueError, tk.TclError):
            return

        # Escalar preview para caber dentro del canvas
        ratio = min((self.CANVAS_W - 20) / w, (self.CANVAS_H - 30) / h)
        pw = max(1, int(w * ratio))
        ph = max(1, int(h * ratio))

        try:
            thumb = self._pil_img.copy()
            thumb.thumbnail((pw, ph), Image.LANCZOS)
            self._preview_photo = ImageTk.PhotoImage(thumb)

            cw = self.CANVAS_W
            ch = self.CANVAS_H
            cx, cy = cw // 2, (ch - 18) // 2  # Centrado con margen para texto

            self._preview_canvas.delete("all")

            # Sombra sutil
            tw, th = thumb.width, thumb.height
            self._preview_canvas.create_rectangle(
                cx - tw // 2 + 4, cy - th // 2 + 4,
                cx + tw // 2 + 4, cy + th // 2 + 4,
                fill="#080810", outline=""
            )
            # Imagen
            self._preview_canvas.create_image(
                cx, cy, image=self._preview_photo, anchor="center"
            )
            # Etiqueta de dimensiones
            self._preview_canvas.create_text(
                cx, cy + th // 2 + 14,
                text=f"{w:.0f} × {h:.0f} pt",
                fill="#a78bfa",
                font=("Segoe UI", 10),
            )
        except Exception as e:
            print(f"[ImageInsertDialog] Preview error: {e}")

    # ──────────────────────────────────────────────────
    # Confirmar / Cancelar
    # ──────────────────────────────────────────────────

    def _on_confirm(self):
        try:
            w = max(10.0, float(self._width_var.get()))
            h = max(10.0, float(self._height_var.get()))
            self.result = (self._x0, self._y0, self._x0 + w, self._y0 + h)
        except (ValueError, tk.TclError):
            self.result = None
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.destroy()
