"""
toolbar.py
==========
Panel lateral izquierdo con todos los controles de la aplicación:
navegación de páginas, zoom, herramientas de edición y guardado.
"""

import customtkinter as ctk
from tkinter import filedialog
from typing import Callable


# ── Constantes de herramientas activas ──────────────────────────────────────
TOOL_NONE      = "none"
TOOL_HIGHLIGHT = "highlight"
TOOL_IMAGE     = "image"
TOOL_TEXTBOX   = "textbox"


class Toolbar(ctk.CTkFrame):
    """
    Panel de herramientas lateral.
    Emite eventos hacia el controlador principal a través de callbacks.
    """

    def __init__(self, parent, **kwargs):
        super().__init__(parent, width=200, **kwargs)

        # Callbacks públicos
        self.on_open_pdf:    Callable | None = None
        self.on_prev_page:   Callable | None = None
        self.on_next_page:   Callable | None = None
        self.on_zoom_in:     Callable | None = None
        self.on_zoom_out:    Callable | None = None
        self.on_tool_change: Callable[[str], None] | None = None
        self.on_save_pdf:    Callable | None = None
        
        self.on_undo:        Callable | None = None
        self.on_redo:        Callable | None = None
        self.on_copy:        Callable | None = None
        self.on_paste:       Callable | None = None
        self.on_commit:      Callable | None = None

        # Estado interno
        self._active_tool = TOOL_NONE
        self._tool_buttons: dict[str, ctk.CTkButton] = {}

        self._build_ui()

    # ────────────────────────────────────────────────
    # Construcción de UI
    # ────────────────────────────────────────────────

    def _build_ui(self):
        self.grid_rowconfigure(30, weight=1)  # Espacio flexible al final
        padding = {"padx": 12, "pady": 4}

        # ── Logo / Título ────────────────────────────
        logo_frame = ctk.CTkFrame(self, fg_color="#1e1e3f", corner_radius=10)
        logo_frame.grid(row=0, column=0, padx=12, pady=(15, 5), sticky="ew")

        ctk.CTkLabel(
            logo_frame,
            text="📄 PDF Studio",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#a78bfa",
        ).pack(pady=10, padx=10)

        # ── Sección: Archivo ──────────────────────────
        self._section_label("Archivo", row=1)

        self._action_button(
            "📂 Abrir PDF", row=2, command=self._emit_open_pdf,
            fg_color="#4f46e5", hover_color="#6366f1"
        )

        # ── Sección: Página ───────────────────────────
        self._section_label("Navegación", row=3)

        nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        nav_frame.grid(row=4, column=0, **padding, sticky="ew")
        nav_frame.grid_columnconfigure((0, 1), weight=1)

        self.btn_prev = ctk.CTkButton(
            nav_frame, text="◀", width=60,
            command=lambda: self.on_prev_page and self.on_prev_page()
        )
        self.btn_prev.grid(row=0, column=0, padx=(0, 4))

        self.btn_next = ctk.CTkButton(
            nav_frame, text="▶", width=60,
            command=lambda: self.on_next_page and self.on_next_page()
        )
        self.btn_next.grid(row=0, column=1, padx=(4, 0))

        # Indicador de página
        self.page_label = ctk.CTkLabel(
            self, text="Página 0 / 0",
            font=ctk.CTkFont(size=11),
            text_color="gray60"
        )
        self.page_label.grid(row=5, column=0, **padding, sticky="ew")

        # ── Sección: Zoom ─────────────────────────────
        self._section_label("Zoom", row=6)

        zoom_frame = ctk.CTkFrame(self, fg_color="transparent")
        zoom_frame.grid(row=7, column=0, **padding, sticky="ew")
        zoom_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            zoom_frame, text="🔍+", width=60,
            command=lambda: self.on_zoom_in and self.on_zoom_in()
        ).grid(row=0, column=0, padx=(0, 4))

        ctk.CTkButton(
            zoom_frame, text="🔍−", width=60,
            command=lambda: self.on_zoom_out and self.on_zoom_out()
        ).grid(row=0, column=1, padx=(4, 0))

        self.zoom_label = ctk.CTkLabel(
            self, text="Zoom: 100%",
            font=ctk.CTkFont(size=11),
            text_color="gray60"
        )
        self.zoom_label.grid(row=8, column=0, **padding, sticky="ew")
        
        # ── Sección: Historial y Portapapeles ─────────
        self._section_label("Edición", row=9)
        
        edit_frame = ctk.CTkFrame(self, fg_color="transparent")
        edit_frame.grid(row=10, column=0, **padding, sticky="ew")
        edit_frame.grid_columnconfigure((0, 1), weight=1)
        
        self.btn_undo = ctk.CTkButton(
            edit_frame, text="↶ Desh", width=60,
            command=lambda: self.on_undo and self.on_undo(),
            fg_color="#374151", hover_color="#4b5563"
        )
        self.btn_undo.grid(row=0, column=0, padx=(0, 4), pady=(0, 4))
        
        self.btn_redo = ctk.CTkButton(
            edit_frame, text="↷ Reh", width=60,
            command=lambda: self.on_redo and self.on_redo(),
            fg_color="#374151", hover_color="#4b5563"
        )
        self.btn_redo.grid(row=0, column=1, padx=(4, 0), pady=(0, 4))
        
        self.btn_copy = ctk.CTkButton(
            edit_frame, text="📋 Copiar", width=60,
            command=lambda: self.on_copy and self.on_copy(),
            fg_color="#27272a", hover_color="#3f3f46"
        )
        self.btn_copy.grid(row=1, column=0, padx=(0, 4))
        
        self.btn_paste = ctk.CTkButton(
            edit_frame, text="📌 Pegar", width=60,
            command=lambda: self.on_paste and self.on_paste(),
            fg_color="#27272a", hover_color="#3f3f46"
        )
        self.btn_paste.grid(row=1, column=1, padx=(4, 0))

        # ── Sección: Herramientas ─────────────────────
        self._section_label("Herramientas", row=11)

        self._tool_button(
            "🖊 Subrayar", TOOL_HIGHLIGHT, row=12,
            fg_color="#d97706", hover_color="#f59e0b"
        )
        self._tool_button(
            "🖼 Insertar Imagen", TOOL_IMAGE, row=13,
            fg_color="#0891b2", hover_color="#06b6d4"
        )
        self._tool_button(
            "📝 Cuadro de Texto", TOOL_TEXTBOX, row=14,
            fg_color="#065f46", hover_color="#059669"
        )

        self.tool_status_label = ctk.CTkLabel(
            self,
            text="Sin herramienta activa",
            font=ctk.CTkFont(size=10, slant="italic"),
            text_color="gray50",
            wraplength=160,
        )
        self.tool_status_label.grid(row=15, column=0, **padding, sticky="ew")

        # ── Sección: Guardado y Exportación ───────────
        self._section_label("Finalizar", row=16)

        self.btn_save = self._action_button(
            "💾 GUARDAR COMO...", row=17, command=self._emit_save_pdf,
            fg_color="#7c3aed", hover_color="#8b5cf6"
        )

        self.btn_commit = self._action_button(
            "✅ Aplicar a PDF", row=18, 
            command=lambda: self.on_commit and self.on_commit(),
            fg_color="#059669", hover_color="#10b981"
        )

        # ── Separador inferior / espacio flexible ─────
        ctk.CTkFrame(self, height=1, fg_color="gray30").grid(
            row=19, column=0, padx=12, pady=5, sticky="ew"
        )

        ctk.CTkLabel(
            self,
            text="Las imágenes y textos pueden\nafectar el PDF temporalmente.\nHaz clic en 'Aplicar cambios'\npara integrarlos.",
            font=ctk.CTkFont(size=9),
            text_color="gray40",
            wraplength=160,
            justify="center",
        ).grid(row=20, column=0, padx=12, pady=(0, 10))

    # ────────────────────────────────────────────────
    # Helpers de creación de widgets
    # ────────────────────────────────────────────────

    def _section_label(self, text: str, row: int):
        ctk.CTkLabel(
            self,
            text=text.upper(),
            font=ctk.CTkFont(size=9, weight="bold"),
            text_color="gray50",
        ).grid(row=row, column=0, padx=12, pady=(10, 2), sticky="w")

    def _action_button(self, text: str, row: int, command, fg_color: str, hover_color: str):
        btn = ctk.CTkButton(
            self,
            text=text,
            command=command,
            fg_color=fg_color,
            hover_color=hover_color,
            font=ctk.CTkFont(size=12),
            height=36,
        )
        btn.grid(row=row, column=0, padx=12, pady=4, sticky="ew")
        return btn

    def _tool_button(self, text: str, tool_id: str, row: int, fg_color: str, hover_color: str):
        btn = ctk.CTkButton(
            self,
            text=text,
            command=lambda: self._select_tool(tool_id),
            fg_color=fg_color,
            hover_color=hover_color,
            font=ctk.CTkFont(size=12),
            height=36,
            border_width=2,
            border_color="#12122a",
        )
        btn.grid(row=row, column=0, padx=12, pady=4, sticky="ew")
        self._tool_buttons[tool_id] = btn
        return btn

    # ────────────────────────────────────────────────
    # Lógica de selección de herramienta
    # ────────────────────────────────────────────────

    def _select_tool(self, tool_id: str):
        if self._active_tool == tool_id:
            self._active_tool = TOOL_NONE
            for btn in self._tool_buttons.values():
                btn.configure(border_color="#12122a")
            self.tool_status_label.configure(text="Sin herramienta activa")
        else:
            self._active_tool = tool_id
            for tid, btn in self._tool_buttons.items():
                btn.configure(
                    border_color="#ffffff" if tid == tool_id else "#12122a"
                )
            labels = {
                TOOL_HIGHLIGHT: "Arrastra para subrayar",
                TOOL_IMAGE: "Arrastra para posicionar imagen",
                TOOL_TEXTBOX: "Haz clic en el visor",
            }
            self.tool_status_label.configure(text=labels.get(tool_id, ""))

        if self.on_tool_change:
            self.on_tool_change(self._active_tool)

    # ────────────────────────────────────────────────
    # Métodos públicos para actualizar la UI desde fuera
    # ────────────────────────────────────────────────

    def update_page_label(self, current: int, total: int):
        self.page_label.configure(text=f"Página {current} / {total}")

    def update_zoom_label(self, zoom: float):
        self.zoom_label.configure(text=f"Zoom: {int(zoom * 100)}%")

    def deactivate_tool(self):
        """Desactiva la herramienta actual desde el exterior."""
        self._select_tool(self._active_tool)  # Toggle a NONE

    # ────────────────────────────────────────────────
    # Emisores de callbacks
    # ────────────────────────────────────────────────

    def _emit_open_pdf(self):
        if self.on_open_pdf:
            self.on_open_pdf()

    def _emit_save_pdf(self):
        if self.on_save_pdf:
            self.on_save_pdf()
