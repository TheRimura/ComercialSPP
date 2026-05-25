import os
import barcode
from barcode import Code128
from barcode.writer import SVGWriter
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from svglib.svglib import svg2rlg

class CodigoBarras:

    def __init__(self):
        
        self._numero = None
        self._path_carpeta = None
        self._path_archivos_svg = []

    @property
    def numero(self):
        return self._numero
    
    @numero.setter
    def numero(self, value):
        self._numero = value

    @property
    def path_carpeta(self):
        return self._path_carpeta

    @property
    def path_fuente(self):
        return self._path_fuente
    
    @path_fuente.setter
    def path_fuente(self, value):
        self._path_fuente = value

    @path_carpeta.setter
    def path_carpeta(self, value):
        self._path_carpeta = value

    def archivo(self, extencion=None):
        if not extencion:
            return os.path.join(self.path_carpeta, self.numero)
        else:
            if extencion == '.svg':
                archivo = f'{self.numero}.svg'
                return os.path.join(self.path_carpeta, archivo)
            
            if extencion == '.pdf':
                archivo = f'codigos_de_barra.pdf'
                return os.path.join(self.path_carpeta, archivo)

    def generar_codigo_de_barras(self):
        if self.numero and self.path_carpeta:
            codigo = Code128(self.numero, writer=SVGWriter())
            codigo.save(self.archivo(), options={#"write_text": False,
                                                       "font": self._path_fuente,
                                                       'font_size':7,
                                                       #'compress': True,
                                                       "module_width": 0.35,
                                                        "module_height": 10,})
            self._path_archivos_svg.append(self.archivo('.svg'))

            
    def crear_pdf(self):

        nombre_pdf = self.archivo('.pdf')
        rutas_svg  = self._path_archivos_svg

        # Crear un lienzo para el PDF con tamaño carta
        c = canvas.Canvas(nombre_pdf, pagesize=letter)

        # Calcular el espacio disponible en el PDF
        ancho_pagina, alto_pagina = c._pagesize

        # Calcular el espacio disponible para cada imagen SVG
        ancho_svg = min(ancho_pagina, 180)  # El ancho máximo es 180 unidades
        alto_svg = min(alto_pagina, 60)     # El alto máximo es 60 unidades

        # Calcular el espacio para cada imagen teniendo en cuenta el margen
        margen_x = (ancho_pagina - ancho_svg * 3) / 2
        margen_y = (alto_pagina - alto_svg) / 2

        # Contador de imágenes dibujadas
        imagenes_dibujadas = 0

        # Iterar sobre las rutas de los archivos SVG
        for i, ruta_svg in enumerate(rutas_svg):
            # Convertir el archivo SVG a un objeto de ReportLab
            drawing = svg2rlg(ruta_svg)

            # Escalar el objeto SVG para que quepa en el espacio disponible
            drawing.width = ancho_svg
            drawing.height = alto_svg

            # Calcular las coordenadas de dibujo para cada imagen
            x = margen_x + (imagenes_dibujadas % 3) * ancho_svg
            y = margen_y + ((imagenes_dibujadas // 3) * (alto_svg + 10))  # Agregar un espacio vertical de 10 unidades

            # Dibujar el objeto SVG en el lienzo
            drawing.drawOn(c, x, y)

            # Incrementar el contador de imágenes dibujadas
            imagenes_dibujadas += 1

            # Si se han dibujado 3 imágenes, cambiar a una nueva fila
            if imagenes_dibujadas % 3 == 0:
                # Si ya se han dibujado 10 filas, cambiar de página
                if imagenes_dibujadas // 3 == 10:
                    c.showPage()
                else:
                    # Calcular el margen para la siguiente fila
                    margen_y = alto_pagina - alto_svg * ((imagenes_dibujadas // 3) + 1) - (alto_svg + 10)

        # Guardar el PDF
        c.save()

        for ruta_archivo in self._path_archivos_svg:
            if os.path.exists(ruta_archivo):
                # Borrar el archivo
                os.remove(ruta_archivo)