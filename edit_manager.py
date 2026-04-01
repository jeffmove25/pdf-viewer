"""
edit_manager.py
===============
Gestor de estado central para la edición del PDF en capas (overlays).
Provee deshacer/rehacer (con snapshots de bytes y memoria),
sistema de portapapeles y manejo de elementos pendientes (overlays)
antes de escribirlos definitivamente al PDF.
"""

import uuid
import copy
import fitz

TYPE_IMAGE = "image"
TYPE_TEXTBOX = "textbox"
TYPE_HIGHLIGHT = "highlight" # Nueva constante

class PendingElement:
    def __init__(self, obj_type: str, rect: tuple, page_num: int, data: dict):
        self.id = str(uuid.uuid4())
        self.type = obj_type
        self.rect = list(rect)
        self.page_num = page_num
        self.data = copy.deepcopy(data)

class EditManager:
    def __init__(self):
        self.pending: list[PendingElement] = []
        self._undo_stack = []
        self._redo_stack = []

    def add_pending(self, element: PendingElement):
        self.pending.append(element)

    def commit_all(self, pdf_engine) -> bool:
        """Transfiere los elementos visuales al PDF real."""
        if not pdf_engine.document: return False
        
        for el in self.pending:
            if el.type == TYPE_IMAGE:
                pdf_engine.add_image(el.page_num, el.data.get("path"), tuple(el.rect))
            elif el.type == TYPE_TEXTBOX:
                pdf_engine.add_textbox(
                    el.page_num, el.data.get("text"), tuple(el.rect),
                    fontsize=el.data.get("fontsize", 12),
                    color=el.data.get("color", (0,0,0))
                )
            elif el.type == TYPE_HIGHLIGHT: # Caso para el subrayado
                pdf_engine.add_highlight(el.page_num, tuple(el.rect))
        
        self.pending = [] # Limpiar después de aplicar
        return True