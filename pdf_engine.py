"""
pdf_engine.py
=============
Motor de procesamiento de PDF utilizando PyMuPDF (fitz).
Encapsula toda la lógica de apertura, renderizado, anotaciones y guardado.
"""

import fitz  # PyMuPDF
from PIL import Image
import io


class PDFEngine:
    """
    Clase que gestiona todas las operaciones sobre un documento PDF.
    Actúa como capa de abstracción sobre PyMuPDF.
    """

    def __init__(self):
        self.document: fitz.Document | None = None
        self.file_path: str = ""
        self.page_count: int = 0

    # ────────────────────────────────────────────────
    # Apertura y cierre del documento
    # ────────────────────────────────────────────────

    def open_pdf(self, path: str) -> bool:
        """
        Abre un archivo PDF desde disco. Carga el contenido en memoria
        para no bloquear el archivo en Windows y permitir sobreescribirlo.

        Args:
            path: Ruta absoluta al archivo .pdf

        Returns:
            True si se abrió correctamente, False en caso de error.
        """
        try:
            if self.document:
                self.document.close()
            
            with open(path, "rb") as f:
                pdf_bytes = f.read()
            
            self.document = fitz.open("pdf", pdf_bytes)
            self.file_path = path
            self.page_count = len(self.document)
            return True
        except Exception as e:
            print(f"[PDFEngine] Error al abrir el PDF: {e}")
            return False

    def close(self):
        """Cierra el documento si está abierto."""
        if self.document:
            self.document.close()
            self.document = None

    # ────────────────────────────────────────────────
    # Renderizado de página
    # ────────────────────────────────────────────────

    def render_page(self, page_num: int, zoom: float = 1.0) -> Image.Image | None:
        """
        Renderiza una página del PDF como imagen PIL.

        Args:
            page_num: Número de página (0-indexado).
            zoom: Factor de zoom (1.0 = tamaño original, 2.0 = doble, etc.)

        Returns:
            Imagen PIL con la página renderizada, o None si hay error.
        """
        if not self.document:
            return None
        try:
            page = self.document[page_num]
            # Crear matriz de transformación con el zoom
            mat = fitz.Matrix(zoom, zoom)
            # Renderizar a pixmap (RGBA para soporte de transparencia)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            # Convertir pixmap a imagen PIL
            img_data = pix.tobytes("ppm")
            pil_image = Image.open(io.BytesIO(img_data))
            return pil_image
        except Exception as e:
            print(f"[PDFEngine] Error al renderizar página {page_num}: {e}")
            return None

    def get_page_size(self, page_num: int) -> tuple[float, float]:
        """
        Retorna el tamaño original de la página en puntos (sin zoom).

        Returns:
            Tupla (width, height) en puntos PDF.
        """
        if not self.document:
            return (0, 0)
        page = self.document[page_num]
        rect = page.rect
        return (rect.width, rect.height)

    # ────────────────────────────────────────────────
    # Anotaciones: Subrayado / Resaltado
    # ────────────────────────────────────────────────

    def add_highlight(
        self,
        page_num: int,
        rect: tuple[float, float, float, float],
        color: tuple[float, float, float] = (1, 1, 0),
    ) -> bool:
        """
        Agrega una anotación de resaltado (highlight) en un área rectangular.

        Args:
            page_num: Número de página (0-indexado).
            rect: Tupla (x0, y0, x1, y1) en coordenadas del PDF (puntos).
            color: Color RGB normalizado (0-1). Por defecto amarillo (1,1,0).

        Returns:
            True si se agregó correctamente.
        """
        if not self.document:
            return False
        try:
            page = self.document[page_num]
            pdf_rect = fitz.Rect(rect)
            # El resaltado (highlight) en PyMuPDF a veces requiere que el área
            # sea tratada como un conjunto de cuadriláteros (quads).
            # Para un simple rectángulo, convertimos el rect a quad.
            annot = page.add_highlight_annot(pdf_rect)
            # Asegurar que el color sea visible y se guarde
            annot.set_colors(stroke=color)
            annot.update()
            return True
        except Exception as e:
            print(f"[PDFEngine] Error al agregar highlight: {e}")
            return False

    # ────────────────────────────────────────────────
    # Inserción de imágenes
    # ────────────────────────────────────────────────

    def add_image(
        self,
        page_num: int,
        image_path: str,
        rect: tuple[float, float, float, float],
    ) -> bool:
        """
        Inserta una imagen en la página dentro del rectángulo especificado.

        Args:
            page_num: Número de página (0-indexado).
            image_path: Ruta a la imagen local (JPG, PNG, etc.)
            rect: Tupla (x0, y0, x1, y1) en coordenadas PDF (puntos).

        Returns:
            True si se insertó correctamente.
        """
        if not self.document:
            return False
        try:
            page = self.document[page_num]
            pdf_rect = fitz.Rect(rect)
            page.insert_image(pdf_rect, filename=image_path)
            return True
        except Exception as e:
            print(f"[PDFEngine] Error al insertar imagen: {e}")
            return False

    # ────────────────────────────────────────────────
    # Inserción de cuadros de texto
    # ────────────────────────────────────────────────

    def add_textbox(
        self,
        page_num: int,
        text: str,
        rect: tuple[float, float, float, float],
        fontsize: int = 12,
        color: tuple[float, float, float] = (0, 0, 0),
        font: str = "helv",
        bg_color: tuple[float, float, float] | None = (1, 1, 0.8),
    ) -> bool:
        """
        Inserta un cuadro de texto flotante en la página.

        Args:
            page_num: Número de página (0-indexado).
            text: Contenido del cuadro de texto.
            rect: Tupla (x0, y0, x1, y1) en coordenadas PDF.
            fontsize: Tamaño de fuente en puntos.
            color: Color del texto RGB normalizado.
            font: Nombre de fuente PyMuPDF ('helv', 'tibo', 'cour', etc.)
            bg_color: Color de fondo del cuadro, None para transparente.

        Returns:
            True si se insertó correctamente.
        """
        if not self.document:
            return False
        try:
            page = self.document[page_num]
            pdf_rect = fitz.Rect(rect)

            # Dibujar fondo del cuadro con forma
            if bg_color:
                shape = page.new_shape()
                shape.draw_rect(pdf_rect)
                shape.finish(fill=bg_color, color=(0.7, 0.7, 0.7), width=0.5)
                shape.commit()

            # Insertar el texto dentro del rectángulo
            page.insert_textbox(
                pdf_rect,
                text,
                fontsize=fontsize,
                fontname=font,
                color=color,
                align=fitz.TEXT_ALIGN_LEFT,
            )
            return True
        except Exception as e:
            print(f"[PDFEngine] Error al insertar cuadro de texto: {e}")
            return False

    # ────────────────────────────────────────────────
    # Guardado
    # ────────────────────────────────────────────────

    def save_pdf(self, output_path: str) -> tuple[bool, str]:
        """
        Guarda el documento con todos los cambios en un nuevo archivo.

        Args:
            output_path: Ruta del archivo de salida.

        Returns:
            (False, error_msg) si falla, (True, "") si fue exitoso.
        """
        if not self.document:
            return False, "No document loaded"
        try:
            # Opción incremental=False para forzar recompilación del PDF (más seguro para cambios grandes)
            # garbage=4 elimina objetos no referenciados
            self.document.save(
                output_path, 
                garbage=4, 
                deflate=True, 
                clean=True
            )
            return True, ""
        except PermissionError:
            return False, "Error de permisos: El archivo podría estar abierto en otro programa."
        except Exception as e:
            err = f"Error inesperado: {str(e)}"
            print(f"[PDFEngine] Error al guardar PDF: {e}")
            return False, err

