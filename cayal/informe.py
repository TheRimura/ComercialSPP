from bs4 import BeautifulSoup
import pandas as pd
import os
import webbrowser
import time


class Informe:
    def __init__(self):
        self._plantilla = None
        self._parametros = None
        self.tablas = []
        self._archivo = None

    @property
    def parametros(self):
        return self._parametros

    @parametros.setter
    def parametros(self, parametros):
        self._parametros = parametros

    @property
    def plantilla(self):
        return self._plantilla

    @plantilla.setter
    def plantilla(self, nueva_plantilla):
        self._plantilla = nueva_plantilla

    @property
    def archivo(self):
        return self._archivo

    @archivo.setter
    def archivo(self, nuevo_archivo):
        self._archivo = nuevo_archivo

    def agregar_tabla_html(self, html: str, titulo: str = 'tabla', encabezado=None):
        """Inserta un bloque HTML ya renderizado en el placeholder {titulo} de la plantilla."""
        self.tablas.append({
            'html': str(html),
            'titulo': titulo or 'tabla',
            'encabezado': '' if not encabezado else encabezado
        })

    def agregar_tabla(self, datos, titulo: str = '', encabezado=None):
        """Inserta datos tabulares (DataFrame/list/dict) que se renderizan con to_html()."""
        tabla = pd.DataFrame(datos)
        encabezado = '' if not encabezado else encabezado
        self.tablas.append({'tabla': tabla, 'titulo': titulo, 'encabezado': encabezado})

    def reemplazar_parametros_plantilla_html(self, parametros, plantilla_html):
        diccionario_parametros = parametros[0]
        soup = BeautifulSoup(plantilla_html, 'html.parser')

        # Reemplazo simple de {clave} en todos los nodos de texto
        for clave, valor in diccionario_parametros.items():
            referencia = f'{{{clave}}}'
            for texto in soup.find_all(string=True):
                if referencia in texto:
                    texto.replace_with(texto.replace(referencia, str(valor)))

        return str(soup)

    def reemplazar_tablas_plantilla_html(self, tablas, plantilla_html):
        """Soporta:
           - {'html': '<table>...</table>', 'titulo': 'tabla'}
           - {'tabla': DataFrame/list/dict, 'titulo': 'tabla'}
           - '...html...' directo (string) -> reemplaza {tabla}
        """
        if tablas is None or not isinstance(tablas, list):
            raise ValueError("tablas debe ser una lista de diccionarios o strings")
        if not isinstance(plantilla_html, str):
            raise ValueError("plantilla_html debe ser una cadena")
        if not tablas:
            return plantilla_html

        for reg in tablas:
            # Caso string directo: HTML crudo que reemplaza {tabla}
            if isinstance(reg, str):
                plantilla_html = plantilla_html.replace('{tabla}', reg)
                continue

            titulo = (reg.get('titulo') or 'tabla')
            nombre_tabla = f'{{{titulo}}}'
            encabezado_tabla = reg.get('encabezado', '')

            # 1) HTML crudo
            if 'html' in reg and isinstance(reg['html'], str):
                html = reg['html']
                titulo_html = '' if not encabezado_tabla else f'<caption>{encabezado_tabla}</caption>'
                plantilla_html = plantilla_html.replace(nombre_tabla, titulo_html + html)
                continue

            # 2) DataFrame / lista / dict
            tabla = reg.get('tabla', None)
            if tabla is None:
                # Nada que renderizar para este item
                continue

            # Si vino ya HTML en 'tabla' como string, trátalo como HTML crudo
            if isinstance(tabla, str):
                titulo_html = '' if not encabezado_tabla else f'<caption>{encabezado_tabla}</caption>'
                plantilla_html = plantilla_html.replace(nombre_tabla, titulo_html + tabla)
                continue

            # Convertir a DataFrame si no lo es
            if not isinstance(tabla, pd.DataFrame):
                try:
                    tabla = pd.DataFrame(tabla)
                except Exception as e:
                    raise TypeError(
                        f"Esperaba DataFrame, HTML en 'html' o str en 'tabla'. Tipo recibido: {type(tabla)}"
                    ) from e

            tabla_html = tabla.to_html(index=False, classes='table', border=0)
            titulo_html = '' if tabla.empty or not encabezado_tabla else f'<caption>{encabezado_tabla}</caption>'

            # Opcional: decorar celdas con clase 'numero'
            soup_tbl = BeautifulSoup(tabla_html, 'html.parser')
            for td in soup_tbl.select('tbody td'):
                td['class'] = (td.get('class', []) + ['numero'])
            for th in soup_tbl.select('thead th'):
                th['class'] = (th.get('class', []) + ['numero'])

            plantilla_html = plantilla_html.replace(nombre_tabla, titulo_html + str(soup_tbl))

        return plantilla_html

    def generar_informe_html(self):
        if not self.archivo or not self.plantilla:
            return
        if not self.tablas and not self.parametros:
            return

        with open(self.plantilla, 'r', encoding='utf-8') as f:
            contenido_plantilla_html = f.read()

        if self.parametros:
            contenido_plantilla_html = self.reemplazar_parametros_plantilla_html(
                self.parametros, contenido_plantilla_html
            )

        if self.tablas:
            contenido_plantilla_html = self.reemplazar_tablas_plantilla_html(
                self.tablas, contenido_plantilla_html
            )

        with open(self.archivo, 'w', encoding='utf-8') as f:
            f.write(contenido_plantilla_html)

    def abrir_html_en_navegador(self, eliminar_archivo=False):
        ruta_absoluta = os.path.abspath(self.archivo)
        if os.path.exists(ruta_absoluta):
            webbrowser.open(f'file://{ruta_absoluta}')
            if eliminar_archivo:
                self._borrar_archivo()
        else:
            print(f"❌ El archivo no existe: {ruta_absoluta}")

    def _borrar_archivo(self):
        time.sleep(5)
        ruta_absoluta = os.path.abspath(self.archivo)
        if os.path.exists(ruta_absoluta):
            try:
                os.remove(ruta_absoluta)
                print(f"✅ Archivo eliminado: {ruta_absoluta}")
            except Exception as e:
                print(f"❌ Error al eliminar el archivo: {e}")
        else:
            print(f"⚠️ El archivo no existe: {ruta_absoluta}")