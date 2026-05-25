import os
import re
import shutil
import zipfile
import platform
import tkinter as tk
import threading
import ctypes
if platform.system() != 'Darwin':
    import win32com.client  

from .ventanas import Ventanas


class ActualizadorDePaquetes:
    def __init__(self, nombre_paquete):
        if platform.system() == 'Darwin':
            self._nombre_paquete = None

        if platform.system() != 'Darwin':
             
            self._nombre_paquete = nombre_paquete
            self._directorio_servidor = "\\\\ccayal\\Bibliotecas\\CarnesCayal\\Modulos\\"
            self._directorio_local = "C:\\PaquetesCarnesCayal\\"
            self._master = None

            self._establecer_directorio_local()

    @property
    def nombre_paquete(self):
        return self._nombre_paquete

    @nombre_paquete.setter
    def nombre_paquete(self, value):
        self._nombre_paquete = value

    @property
    def directorio_servidor(self):
        return self._directorio_servidor

    @directorio_servidor.setter
    def directorio_servidor(self, value):
        self._directorio_servidor = value

    @property
    def directorio_local(self):
        return self._directorio_local

    @directorio_local.setter
    def directorio_local(self, value):
        self._directorio_local = value


    def _crear_acceso_directo(self, ruta_exe, nombre_exe, nombre_acceso=None, icono=None, ruta_acceso_directo=None):
        import win32com.client
        import pythoncom  # Necesario para inicializar COM en hilos

        # Inicializar COM para este hilo
        pythoncom.CoInitialize()

        try:
            if ruta_acceso_directo is None:
                ruta_acceso_directo = os.path.join(os.path.expanduser("~"), "Desktop")

            ruta_destino = os.path.join(ruta_exe, nombre_exe)

            if not os.path.isfile(ruta_destino):
                raise FileNotFoundError(f"No se encontró el ejecutable: {ruta_destino}")

            os.makedirs(ruta_acceso_directo, exist_ok=True)

            if not nombre_acceso:
                nombre_acceso = os.path.splitext(nombre_exe)[0] + ".lnk"

            ruta_completa = os.path.join(ruta_acceso_directo, nombre_acceso)

            if os.path.exists(ruta_completa):
                print("El acceso directo ya existe.")
                return

            shell = win32com.client.Dispatch("WScript.Shell")
            acceso = shell.CreateShortcut(ruta_completa)
            acceso.TargetPath = ruta_destino
            acceso.WorkingDirectory = ruta_exe

            if icono and os.path.exists(icono):
                acceso.IconLocation = icono

            acceso.save()
            print(f"Acceso directo creado en: {ruta_completa}")
        finally:
            # Finalizar COM en este hilo
            pythoncom.CoUninitialize()

    def _establecer_directorio_local(self):
        """
        Establece el directorio local donde se guardarán los paquetes.
        Si la carpeta 'PaquetesCarnesCayal' no existe en C:, la crea.
        """
        ruta_defecto = self._directorio_local
        if not os.path.exists(self._directorio_local):
            try:
                os.makedirs(ruta_defecto)
                print(f"Carpeta creada: {ruta_defecto}")
            except Exception as e:
                print(f"Error al crear la carpeta: {e}")
                return
        self._directorio_local = ruta_defecto
        print(f"Directorio local establecido en: {self._directorio_local}")
    def _crear_nombre_archivo(self):
        return f"{self._nombre_paquete}.zip"
    
    def _crear_nombre_ejecutable(self):
        return f"{self._nombre_paquete}.exe"
        
    def _buscar_y_copiar_archivo(self, nombre_archivo, carpeta_origen, carpeta_destino):
        """
        Busca un archivo en una carpeta y lo copia a otra carpeta.
        Args:
            nombre_archivo (str): Nombre del archivo a buscar.
            carpeta_origen (str): Ruta de la carpeta donde buscar el archivo.
            carpeta_destino (str): Ruta de la carpeta destino donde copiar el archivo.
        Returns:
            str: Mensaje indicando el resultado de la operación.
        """
        # Verificar si la carpeta de origen existe
        if not os.path.isdir(carpeta_origen):
            return f"La carpeta de origen '{carpeta_origen}' no existe."
        # Verificar si la carpeta de destino existe; si no, crearla
        if not os.path.isdir(carpeta_destino):
            os.makedirs(carpeta_destino)
        # Construir la ruta completa del archivo en la carpeta de origen
        ruta_archivo = os.path.join(carpeta_origen, nombre_archivo)
        # Verificar si el archivo existe en la carpeta de origen
        if os.path.isfile(ruta_archivo):
            # Construir la ruta completa del archivo en la carpeta de destino
            ruta_destino = os.path.join(carpeta_destino, nombre_archivo)
            # Copiar el archivo
            shutil.copy2(ruta_archivo, ruta_destino)
            return f"El archivo '{nombre_archivo}' fue copiado a '{carpeta_destino}'."
        else:
            return f"El archivo '{nombre_archivo}' no se encontró en la carpeta '{carpeta_origen}'."
        
    def _descomprimir_zip(self, ruta_zip, ruta_destino=None):
        """
        Descomprime un archivo .zip en la ruta especificada.

        :param ruta_zip: str, Ruta completa del archivo .zip.
        :param ruta_destino: str, Ruta del directorio de destino. Si no se especifica,
                             se descomprime en el directorio donde está el archivo .zip.
        :raises FileNotFoundError: Si el archivo .zip no existe.
        :raises zipfile.BadZipFile: Si el archivo no es un archivo .zip válido.
        """
        if not os.path.exists(ruta_zip):
            raise FileNotFoundError(f"El archivo {ruta_zip} no existe.")

        if ruta_destino is None:
            ruta_destino = os.path.dirname(ruta_zip)

        try:
            with zipfile.ZipFile(ruta_zip, 'r') as archivo_zip:
                archivo_zip.extractall(ruta_destino)
                print(f"Archivo descomprimido en: {ruta_destino}")
        except zipfile.BadZipFile:
            print("El archivo proporcionado no es un archivo .zip válido.")

    def _verificar_existencia_archivo(self, ruta, nombre_archivo):
        """
        Verifica si un archivo existe en la ruta especificada.

        :param ruta: La ruta del directorio donde buscar el archivo.
        :param nombre_archivo: El nombre del archivo a buscar (incluyendo la extensión).
        :return: True si el archivo existe, False si no.
        """
        archivo_completo = os.path.join(ruta, nombre_archivo)
        if os.path.isfile(archivo_completo):
            return True
        return False

    def _copiar_al_escritorio(self, ruta_archivo):
        # Obtener la ruta del escritorio del usuario
        escritorio = os.path.join(os.path.expanduser("~"), "Desktop")

        # Extraer el nombre del archivo
        nombre_archivo = os.path.basename(ruta_archivo)

        # Construir la ruta de destino en el escritorio
        ruta_destino = os.path.join(escritorio, nombre_archivo)

        # Copiar el archivo al escritorio
        try:
            shutil.copy(ruta_archivo, ruta_destino)
            print(f"Archivo copiado a: {ruta_destino}")
        except Exception as e:
            print(f"Error al copiar el archivo: {e}")

    def verificar_version_actualizada(self):
        if platform.system() == 'Darwin':
            return None

        ruta = self._directorio_servidor
        nombre_paquete = self._nombre_paquete

        # Extraer nombre base y versión actual del paquete
        match = re.match(r"(.+)_v(\d+)", nombre_paquete)
        if not match:
            raise ValueError("El nombre del paquete no contiene una versión válida con el formato esperado 'nombre_vN'.")

        nombre_base = match.group(1)
        version_actual = int(match.group(2))
        print(f"Versión actual: v{version_actual}")

        versiones_encontradas = []
        for archivo in os.listdir(ruta):
            match_archivo = re.match(rf"{re.escape(nombre_base)}_v(\d+)", archivo)
            if match_archivo:
                versiones_encontradas.append(int(match_archivo.group(1)))

        if not versiones_encontradas:
            print("No se encontraron versiones nuevas del mismo paquete.")
            return False

        versiones_encontradas.sort()
        version_mas_reciente = versiones_encontradas[-1]

        if version_mas_reciente > version_actual:
            print(f"Se encontró una versión más reciente: v{version_mas_reciente}")
            return version_mas_reciente

        return None
    
    def _eliminar_archivo(self, ruta_archivo):
        """
        Elimina un archivo si existe en la ruta especificada.

        :param ruta_archivo: Ruta completa del archivo a eliminar.
        """
        if os.path.exists(ruta_archivo):
            os.remove(ruta_archivo)
            print(f"Archivo eliminado: {ruta_archivo}")
        else:
            print(f"El archivo no existe: {ruta_archivo}")

    def _crear_ruta_acceso_directo(self, nombre_paquete, escritorio=False):
        if not escritorio:
            
            return os.path.join(self.directorio_local, nombre_paquete, f"{nombre_paquete}.lnk")
        
        escritorio = os.path.join(os.path.expanduser("~"), "Desktop")
        ruta = os.path.join(escritorio, f"{nombre_paquete}.lnk")
        print(ruta)
        return ruta

    def _eliminar_versiones_anteriores(self):
        """
        Elimina versiones anteriores del paquete en la misma ruta donde está almacenado.
        Borra tanto archivos .zip como directorios con el mismo nombre sin extensión,
        y también elimina el acceso directo (.lnk) del escritorio si existe.
        """
        # Extraer la versión actual del nombre del paquete
        match_actual = re.search(r'v(\d+)', self._nombre_paquete)
        if not match_actual:
            print("No se encontró un número de versión en el nombre del paquete.")
            return

        version_actual = int(match_actual.group(1))
        nombre_base = self._nombre_paquete.split('_v')[0]  # Nombre sin versión
        directorio = os.path.dirname(self._directorio_local)  # Ruta del directorio donde está el paquete

        for item in os.listdir(directorio):
            item_path = os.path.join(directorio, item)

            # Verificar si el item es un archivo .zip con el mismo nombre base
            if item.startswith(nombre_base) and item.endswith('.zip'):
                match_version = re.search(r'v(\d+)', item)
                if match_version:
                    version_item = int(match_version.group(1))
                    if version_item < version_actual:
                        try:
                            os.remove(item_path)
                            print(f"Archivo eliminado: {item_path}")
                        except Exception as e:
                            print(f"Error al eliminar {item_path}: {e}")

            # Verificar si el item es un directorio con el mismo nombre base (sin .zip)
            elif item.startswith(nombre_base) and os.path.isdir(item_path):
                match_version = re.search(r'v(\d+)', item)
                if match_version:
                    version_item = int(match_version.group(1))
                    if version_item < version_actual:
                        try:
                            shutil.rmtree(item_path)
                            print(f"Directorio eliminado: {item_path}")
                        except Exception as e:
                            print(f"Error al eliminar {item_path}: {e}")

        # Eliminar el acceso directo (.lnk) del escritorio
        escritorio = os.path.join(os.path.expanduser("~"), "Desktop")  # Carpeta del escritorio
        for item in os.listdir(escritorio):
            if item.startswith(nombre_base) and item.endswith(".lnk"):
                match_version = re.search(r'v(\d+)', item)
                if match_version:
                    version_item = int(match_version.group(1))
                    if version_item < version_actual:
                        try:
                            os.remove(os.path.join(escritorio, item))
                            print(f"Acceso directo eliminado: {item}")
                        except Exception as e:
                            print(f"Error al eliminar el acceso directo {item}: {e}")

    def _eliminar_directorio(self, ruta_base, nombre_carpeta):
        """
        Elimina un directorio y todo su contenido si existe.

        :param ruta_base: Ruta donde se encuentra la carpeta.
        :param nombre_carpeta: Nombre de la carpeta a eliminar.
        """

        ruta_completa = os.path.join(ruta_base, nombre_carpeta)

        if not os.path.exists(ruta_completa):
            print(f"No existe el directorio: {ruta_completa}")
            return

        if not os.path.isdir(ruta_completa):
            print(f"La ruta no es un directorio: {ruta_completa}")
            return

        try:
            shutil.rmtree(ruta_completa)
            print(f"Directorio eliminado: {ruta_completa}")
        except Exception as e:
            print(f"Error al eliminar el directorio: {e}")

    def actualizar_paquete(self):
        if not self._nombre_paquete:
            return False
        nueva_version = self.verificar_version_actualizada()

        if nueva_version:
            anterior_version = self._nombre_paquete

            # actualiza el nombre del paquete a la versión más reciente
            self._nombre_paquete = f"{self._nombre_paquete[0:self._nombre_paquete.find('v')+1]}{nueva_version}"

            texto = f'Actualizando paquete a la versión {self.nombre_paquete} desde la versión {anterior_version}'
            self._actualizar_barra(texto)
            
            nombre_archivo = self._crear_nombre_archivo()
            texto = f'El nombre del archivo es {nombre_archivo}'
            self._actualizar_barra(texto)

            if not self._verificar_existencia_archivo(self._directorio_servidor, nombre_archivo):
                texto = f'No se encontró el archivo {nombre_archivo}'
                self._actualizar_barra(texto)
                self._master.destroy()
                return False
            
             # eliminar anterior acceso directo
            texto = 'eliminando accesos directos anteriores'
            self._actualizar_barra(texto)

            ruta_acceso_directo_anterior = self._crear_ruta_acceso_directo(anterior_version, escritorio=True)
            self._eliminar_archivo(ruta_acceso_directo_anterior)

            ruta_acceso_directo_anterior = ruta_acceso_directo_anterior.replace('.lnk', '').strip()
            self._eliminar_archivo(ruta_acceso_directo_anterior)

            # actualiza escritorio
            self.refrescar_escritorio()

            # copia el paquete nuevo desde el servidor
            texto = f'copiando archivo desde servidor'
            self._actualizar_barra(texto)

            self._buscar_y_copiar_archivo(nombre_archivo, self.directorio_servidor, self.directorio_local)

            # descomprime el paquete copiado desde el servidor
            texto = 'descomprimiendo archivo'
            self._actualizar_barra(texto)

            ruta_local_paquete = os.path.join(self._directorio_local, nombre_archivo)
            self._descomprimir_zip(ruta_local_paquete)
            
            texto = 'archivo comprimido eliminado'
            self._actualizar_barra(texto)

            # eliminar el paquete recién copiado
            self._eliminar_archivo(ruta_local_paquete)

           
            # eliminar directorio de anterior versión
            self._eliminar_directorio(self._directorio_local, anterior_version)

            nombre_ejecutable = self._crear_nombre_ejecutable()

            texto = f'creando nuevo acceso directo a nuevo paquete {self._nombre_paquete}'
            self._actualizar_barra(texto)

            self._crear_acceso_directo(
                ruta_exe=os.path.join(self._directorio_local, self._nombre_paquete),
                nombre_exe=nombre_ejecutable,
                nombre_acceso=f"{self._nombre_paquete}.lnk",
                icono=None,
                ruta_acceso_directo=None
            )

            texto = 'eliminando versiones anteriores'
            

            self._eliminar_versiones_anteriores()
            
            self._master.destroy()

        

    def _actualizar_barra(self, texto):
        self.ventanas.insertar_input_componente('lbl_estado', texto)
        self.ventanas.incrementar_contador_barra_progreso('pgb_progreso', self._valor_pasos_barra)

    def actualizar_con_interfaz(self, master):
        self.crear_ventana(master)
        
        # Usar after() para iniciar el hilo después de que se muestra la ventana
        master.after(100, self.iniciar_hilo)  # 100 ms

        # Mostrar la ventana (loop principal)
        master.mainloop()

    def iniciar_hilo(self):
        
        # Iniciar el temporizador de 0 segundos
        timer_thread = threading.Timer(0, self.actualizar_paquete)
        timer_thread.daemon = True  # Marcar el hilo como daemon
        timer_thread.start()

    def crear_ventana(self, master):
        
        self._valor_maximo_barra = 0
        self._valor_pasos_barra = 0

        self._master = master
        self.ventanas = Ventanas(self._master)

        frames = {
            'frame_principal': ('master', None,
                                {'row': 0, 'column': 0, 'sticky': tk.NSEW}),
            'frame_componentes': ('frame_principal', None,
                                  {'row': 0, 'column': 0, 'columnspan': 2, 'pady': 2, 'padx': 2,
                                   'sticky': tk.NSEW}),
            'frame_barra': ('frame_componentes', None,
                            {'row': 0, 'column': 0, 'columnspan': 2, 'padx': 0, 'pady': 0, 'sticky': tk.SW}),
           
        }
        self.ventanas.crear_frames(frames)
        
        componentes = {
            'lbl_estado': ('frame_barra',
                                {'width': 50, 'text': "La aplicación se actualizará automáticamente.", 'anchor': 'center',
                                 'font': ('Consolas', 10, 'bold')},
                                {'row': 4, 'column': 0, 'columnspan': 2, 'pady': 0, 'padx': 0, 'sticky': tk.NSEW},
                                None),

            'pgb_progreso': ('frame_barra', 'indeterminate', 'success', None),
            
        }
        self.ventanas.crear_componentes(componentes)
        self.ventanas.configurar_ventana_ttkbootstrap('Actualizador de paquetes')
        self._determinar_valor_maximo_barra()
        #self._ventanas.incrementar_contador_barra_progreso('pgb_progreso', self._valor_pasos_barra)

        return master

    def _determinar_valor_maximo_barra(self):
        numero_total = 8

        barra = self.ventanas.componentes_forma.get('pgb_progreso', None)
        if barra is not None:
            barra.maximum = 100 # config(maximum=100)

        self._valor_maximo_barra = numero_total
        self._valor_pasos_barra = 100 / numero_total if numero_total > 0 else 0
     
    def refrescar_escritorio(self):
        # Esto notifica a Windows que debe actualizar el escritorio
        ctypes.windll.user32.PostMessageW(0xFFFF, 0x1A, 0, 0)