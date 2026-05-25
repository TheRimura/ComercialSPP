import openpyxl
from openpyxl.styles import Font
from tkinter import filedialog
import os
import ast


class ExportarTreeviewAExcel:
    def __init__(self):
        self._nombre_archivo = None
        self._ruta_salida = None

    @property
    def nombre_archivo(self):
        return self._nombre_archivo

    @nombre_archivo.setter
    def nombre_archivo(self, valor):
        if not valor.endswith(".xlsx"):
            valor += ".xlsx"
        self._nombre_archivo = valor

    @property
    def ruta_salida(self):
        # Usar la carpeta de documentos del usuario como ruta predeterminada
        if not self._ruta_salida:
            self._ruta_salida = os.path.join(os.path.expanduser("~"), "Documents")
        return self._ruta_salida

    @ruta_salida.setter
    def ruta_salida(self, valor):
        self._ruta_salida = valor

    def exportar(self, treeview):
        """
        Exporta los datos de un Treeview de Tkinter a un archivo Excel.
        
        :param treeview: El widget Treeview que contiene los datos.
        """
        # Crear un nuevo libro de trabajo
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Reporte"

        # Obtener los encabezados del Treeview
        columnas = treeview["columns"]
        ws.append(columnas)

        # Dar estilo a los encabezados
        for col_num, col_name in enumerate(columnas, start=1):
            celda = ws.cell(row=1, column=col_num)
            celda.font = Font(bold=True)
            dic_columna = ast.literal_eval(col_name)
            encabezado = dic_columna['text']
            celda.value = encabezado

        # Agregar las filas de datos
        for item in treeview.get_children():
            valores = treeview.item(item, "values")
            ws.append(valores)

        # Ruta completa del archivo
        if not self.nombre_archivo:
            self.nombre_archivo = "reporte.xlsx"
        ruta_completa = os.path.join(self.ruta_salida, self.nombre_archivo)

        # Guardar el archivo
        try:
            wb.save(ruta_completa)
            print(f"Reporte guardado en: {ruta_completa}")
        except PermissionError:
            print(f"No se pudo guardar el archivo. Verifique que tiene permisos para escribir en: {ruta_completa}")
        except Exception as e:
            print(f"Error al guardar el archivo: {e}")

