import os
from pathlib import Path

class RutasArchivos:
    def __init__(self):
        self.CARPETA_BASE = Path(__file__).parent # Directorio del paquete
        self.CARPETA_PLANTILLAS = os.path.join(self.CARPETA_BASE, 'plantillas')
        self.CARPETA_INFORMES = os.path.join(self.CARPETA_BASE, 'informes')
        self.CARPETA_ICONOS = os.path.join(self.CARPETA_BASE, 'iconos')
        self.CARPETA_ANUNCIOS = os.path.join(self.CARPETA_BASE, 'anuncios')
        self.CARPETA_ETIQUETAS = os.path.join(self.CARPETA_BASE, 'etiquetas')
        self.CARPETA_EXTRAS = os.path.join(self.CARPETA_BASE, 'extras')
        self.CARPETA_FUENTES = os.path.join(self.CARPETA_BASE, 'fuentes')
        self.CARPETA_GHOSTPRINT = os.path.join(self.CARPETA_BASE, 'GHOSTPRINT', 'bin')
        self.CARPETA_GSPRINT = os.path.join(self.CARPETA_BASE, 'GSPRINT', 'gsview')

    def obtener_ruta_ghostprint(self, nombre_archivo):
        self.crear_carpetas(self.CARPETA_GHOSTPRINT)
        return os.path.join(self.CARPETA_GHOSTPRINT, nombre_archivo)
    
    def obtener_ruta_gsprint(self, nombre_archivo):
        self.crear_carpetas(self.CARPETA_GSPRINT)
        return os.path.join(self.CARPETA_GSPRINT, nombre_archivo)

    def obtener_ruta_extras(self, nombre_archivo):
        self.crear_carpetas(self.CARPETA_EXTRAS)
        return os.path.join(self.CARPETA_EXTRAS, nombre_archivo)
    
    def obtener_ruta_fuentes(self, nombre_archivo):
        self.crear_carpetas(self.CARPETA_FUENTES)
        return os.path.join(self.CARPETA_FUENTES, nombre_archivo)

    def obtener_ruta_etiquetas(self, nombre_archivo):
        self.crear_carpetas(self.CARPETA_ETIQUETAS)
        return os.path.join(self.CARPETA_ETIQUETAS, nombre_archivo)

    def obtener_ruta_informe(self, nombre_archivo):
        self.crear_carpetas(self.CARPETA_INFORMES)
        return os.path.join(self.CARPETA_INFORMES, nombre_archivo)

    def obtener_ruta_plantillas(self, nombre_archivo):
        self.crear_carpetas(self.CARPETA_PLANTILLAS)
        return os.path.join(self.CARPETA_PLANTILLAS, nombre_archivo)

    def obtener_ruta_icono(self, nombre_archivo):
        self.crear_carpetas(self.CARPETA_ICONOS)
        return os.path.join(self.CARPETA_ICONOS, nombre_archivo)

    def obtener_ruta_anuncio(self, nombre_archivo):
        self.crear_carpetas(self.CARPETA_ANUNCIOS)
        return os.path.join(self.CARPETA_ANUNCIOS, nombre_archivo)

    def crear_carpetas(self, nombre_carpeta):
        if not os.path.exists(nombre_carpeta):
            os.makedirs(nombre_carpeta)

    def es_ruta_valida(self, ruta):
        return os.path.exists(ruta)
