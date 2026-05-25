import pdfkit

class CrearPdf:
    def __init__(self) -> None:
        self._archivo_html = None
        self._archivo_pdf = None

    @property
    def archivo_html(self):
        return self._archivo_html
    
    @archivo_html.setter
    def archivo_html(self, nuevo_archivo_html):
        self._archivo_html = nuevo_archivo_html

    @property
    def archivo_pdf(self):
        return self._archivo_pdf
    
    @archivo_pdf.setter
    def archivo_pdf(self, nuevo_archivo_pdf):
        self._archivo_pdf = nuevo_archivo_pdf

    def asignar_archivo_pdf(self):
        archivo = self.archivo_html
        
        final = archivo.find('.html')
        nombre_pdf = f"{archivo[0:final]}.pdf"  
        self.archivo_pdf = nombre_pdf 

    def crear_archivo_pdf(self):
        if not self.archivo_pdf:
            self.asignar_archivo_pdf()
        
        if self.archivo_pdf and self.archivo_html:
            # Opciones adicionales para configurar wkhtmltopdf (si es necesario)
            options = {
                #'quiet': '',
                #'disable-smart-shrinking': '',
                'page-size': 'A4',
                'margin-top': '0.75in',
                'margin-right': '0.75in',
                'margin-bottom': '0.75in',
                'margin-left': '0.75in',
                'zoom': '1.0'
            }
           
            pdfkit.from_file(self.archivo_html, self.archivo_pdf, options=options)
