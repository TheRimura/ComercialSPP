import win32api
import win32print
from rutas_archivos import RutasArchivos

class ImprimirPdf:

    def __init__(self) -> None:
        rutas = RutasArchivos()
        self._archivo_html = None
        self._archivo_pdf = None
        self._ghostprint = rutas.obtener_ruta_ghostprint('gswin64.exe')
        self._gsprint = rutas.obtener_ruta_gsprint('gsprint.exe')
        self._impresora_predeterminada = win32print.GetDefaultPrinter()
        self._impresora = None

    @property
    def impresora(self):
        return self._impresora
    
    @impresora.setter
    def impresora(self, nueva_impresora):
        self._impresora = nueva_impresora

    @property
    def archivo_html(self):
        return self._archivo_html
    
    @archivo_html.setter
    def archivo_html(self, nuevo_archivo):
        self._archivo_html = nuevo_archivo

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

    def imprimir(self, impresora = None):
        if not self.archivo_pdf:
            self.asignar_archivo_pdf()

        if not self.impresora:
            self.impresora = self._impresora_predeterminada
            
        win32api.ShellExecute(
            0,
            'open',
            self._gsprint,
            f'-ghostscript "{self._ghostprint}" -printer "{self._impresora}" {self.archivo_pdf}',
            '.', 
            0
        )
        
    def obtener_lista_impresoras(self):
        return [printer[2] for printer in win32print.EnumPrinters(2) ]