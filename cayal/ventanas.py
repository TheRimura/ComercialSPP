import platform
import tkinter as tk
import uuid
import ttkbootstrap as ttk
import ctypes
from functools import partial

from .rutas_archivos import RutasArchivos
from PIL import Image, ImageTk
from .util import Utilerias
from datetime import datetime
import ast
from ttkbootstrap.constants import *
from .tableview_cayal import Tableview

class Ventanas:
    def __init__(self, master, componentes_forma = None) -> None:
        self._master =  master
        self.componentes_forma = componentes_forma if componentes_forma else {}
        self._info_frames = None
        self._posicion_componentes = {}
        self._entrys_forma = []
        self._combobox_forma = []
        self._treeview_forma = []
        self._rutas = RutasArchivos()
        self._utilerias = Utilerias()

    def configurar_ventana_ttkbootstrap(self, titulo=None, dimensiones=None, master=None, bloquear=True, nombre_icono = None):
        """
        Configura una ventana ttkbootstrap (root o toplevel) de forma compatible con Windows
        y con popups no bloqueantes.

        - Evita focus_force y -topmost permanente.
        - Centra de forma segura (usa place_window_center si existe).
        - Solo aplica grab_set en Toplevel y cuando bloquear=True.
        """
        import sys

        master = master or self._master

        # 1) Título y tamaño
        if titulo:
            try:
                master.title(titulo)
            except Exception:
                pass

        if dimensiones:
            try:
                master.geometry(dimensiones)
            except Exception:
                pass

        # 2) Redimensionamiento: permite cálculo de layout y luego ajusta
        try:
            master.resizable(True, True)
        except Exception:
            pass

        # 3) Centrado seguro
        try:
            master.update_idletasks()
            if hasattr(master, "place_window_center"):
                master.place_window_center()
            else:
                # Fallback de centrado relativo al monitor
                w = master.winfo_reqwidth()
                h = master.winfo_reqheight()
                sw = master.winfo_screenwidth()
                sh = master.winfo_screenheight()
                x = max(0, (sw // 2) - (w // 2))
                y = max(0, (sh // 2) - (h // 2))
                master.geometry(f"+{x}+{y}")
        except Exception:
            pass

        # Si quieres que por defecto NO se pueda maximizar, deja False, False.
        # Si quieres permitir maximizar (y botón de minimizar), puedes dejar True, True en popups.
        try:
            master.resizable(False, False)
        except Exception:
            pass

        # 4) Escape para cerrar: solo en Toplevel tiene sentido "destruir" por ESC
        # (en root cerrar toda la app puede no ser deseable)
        try:
            if isinstance(master, tk.Toplevel):
                master.bind("<Escape>", lambda event: master.destroy())
            else:
                # En root, mantener comportamiento previo si lo deseas:
                master.bind("<Escape>", lambda event: master.destroy())
        except Exception:
            pass

        # 5) Modal suave: SOLO para Toplevel y si bloquear=True
        if bloquear and isinstance(master, tk.Toplevel):
            try:
                master.grab_set()
            except tk.TclError:
                try:
                    master.winfo_toplevel().grab_release()
                    master.grab_set()
                except Exception:
                    pass

        # 6) Traer al frente con topmost temporal (evita quedarse clavado en topmost)
        try:
            master.lift()
            master.update()
            master.attributes("-topmost", True)
            master.focus_set()
            master.after(10, lambda: master.attributes("-topmost", False))
        except Exception:
            # Fallback mínimo
            try:
                master.focus_set()
            except Exception:
                pass

        # 7) Icono: pásale el master para evitar diálogos sin parent
        try:
            self.agregar_icono_ventana(master=master, nombre_icono = nombre_icono)
        except Exception:
            pass

        # 8) (Opcional) Asegurar botón minimizar en Windows para Toplevels
        # Si USAS esta función también para popups y quieres botón minimizar:
        if sys.platform == "win32" and isinstance(master, tk.Toplevel):
            try:
                import ctypes
                user32 = ctypes.windll.user32
                GWL_STYLE = -16
                WS_MINIMIZEBOX = 0x00020000
                WS_SYSMENU     = 0x00080000
                hwnd = master.winfo_id()
                style = user32.GetWindowLongW(hwnd, GWL_STYLE)
                style |= WS_SYSMENU | WS_MINIMIZEBOX
                user32.SetWindowLongW(hwnd, GWL_STYLE, style)
                user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
                                    0x0027)  # SWP_NOMOVE|SWP_NOSIZE|SWP_NOZORDER|SWP_FRAMECHANGED
            except Exception:
                pass

        return
    
    def bloquear_forma(self, frames_herramientas=None):
        for nombre_componente, componente in self.componentes_forma.items():
            tipo = nombre_componente[0:3]
            if tipo == 'tvw':
                tabla = self.componentes_forma.get(nombre_componente, None)
                if tabla:
                    tabla.configure(bootstyle='primary', selectmode="none")

            if tipo in ('tbx', 'txt', 'cbx', 'btn'):
                self.bloquear_componente(nombre_componente)

            if frames_herramientas:
                frames = []
                if isinstance(frames_herramientas, str):
                    frames = [frames_herramientas]
                else:
                    frames = frames_herramientas

                for nombre_frame in frames:
                    frame =  self.componentes_forma[nombre_frame]
                    
                    widgets = frame.winfo_children()

                    for widget in widgets:
                        try:
                            widget.config(state='disabled')
                        except:
                            pass

    def desbloquear_forma(self, frames_herramientas=None):
        for nombre_componente, componente in self.componentes_forma.items():
            tipo = nombre_componente[0:3]
            
            if tipo == 'tvw':
                tabla = self.componentes_forma.get(nombre_componente, None)
                if tabla:
                    tabla.configure(bootstyle='primary', selectmode="extended")

            if tipo in ('tbx', 'txt', 'cbx', 'btn'):
                self.desbloquear_componente(nombre_componente)

            if frames_herramientas:
                frames = []
                if isinstance(frames_herramientas, str):
                    frames = [frames_herramientas]
                else:
                    frames = frames_herramientas

                for nombre_frame in frames:
                    frame =  self.componentes_forma[nombre_frame]
                    
                    widgets = frame.winfo_children()

                    for widget in widgets:
                        try:
                            widget.config(state='normal')
                        except:
                            pass

    def crear_table_view(
        self,
        nombre,
        frame,
        columnas,
        filas,
        callbacks=None,
        callbacks_search=None,
        stripecolor=False
    ):
        # Obtener el frame real desde componentes_forma
        frame = self.componentes_forma[frame]

        # Solo necesitamos colors si se pide stripecolor
        colors = None
        if stripecolor:
            try:
                # Caso normal: _master es una ventana ttkbootstrap
                colors = self._master.style.colors
            except AttributeError:
                # Fallback: _master es un Frame (como en las pestañas)
                from ttkbootstrap import Style
                colors = Style().colors

        componente = Tableview(
            master=frame,
            coldata=columnas,
            rowdata=self._utilerias.diccionarios_a_tuplas(None),
            paginated=True,
            searchable=True,
            bootstyle=PRIMARY,
            pagesize=filas,
            stripecolor=None if not stripecolor or colors is None else (colors.light, None),
            height=filas,
            autofit=False,
            callbacks=callbacks or [],
            callbacks_search=callbacks_search or [],
        )

        self.componentes_forma[nombre] = componente
        componente.grid(row=0, column=0, pady=5, padx=5, sticky=tk.NSEW)
        
    def centrar_ventana_ttkbootstrap(self, master=None):
        if master is None:
            master = getattr(self, "_master", None) or master
        if master is None:
            return  # no hay a quién centrar

        # Si está maximizada/zoomed, no intentes centrar
        try:
            state = master.state()
            if state in ("zoomed", "iconic"):  # maximizada/minimizada
                return
        except Exception:
            pass

        try:
            # Asegura medidas correctas
            master.update_idletasks()

            # Medidas actuales o requeridas si aún no dibuja
            w = master.winfo_width()
            h = master.winfo_height()
            if w <= 1 or h <= 1:
                w = max(master.winfo_reqwidth(), 400)
                h = max(master.winfo_reqheight(), 300)

            sw = master.winfo_screenwidth()
            sh = master.winfo_screenheight()

            # Pequeña corrección por barra de título en macOS
            import platform
            titlebar_adjust = 0
            if platform.system() == "Darwin":
                titlebar_adjust = 22  # valor típico; ajusta si tu WM lo requiere

            # Si la ventana excede la pantalla, clámpsúper sencillo
            w = min(w, sw)
            h = min(h, sh - titlebar_adjust)

            x = int((sw - w) / 2)
            y = int((sh - h - titlebar_adjust) / 2)
            if y < 0:
                y = 0

            # Aplica geometría: conserva tamaño actual (no lo fuerces si ya lo fijaste en otro lado)
            # Si prefieres NO tocar el tamaño, cambia a: master.geometry(f"+{x}+{y}")
            master.geometry(f"{w}x{h}+{x}+{y}")
            master.update_idletasks()

        except Exception:
            # Fallback gentil: usa utilitario de ttkbootstrap si existe
            try:
                master.place_window_center()
            except Exception:
                pass

    def agregar_icono_ventana(self, master = None, nombre_icono = None):
        if not master:
            master = self._master
        icono = 'icono_logo.ico' if not nombre_icono else nombre_icono
        icono_forma = self._rutas.obtener_ruta_icono(icono)

        # Verifica si la ruta del icono es válida
        if self._rutas.es_ruta_valida(icono_forma):
            # Identifica el sistema operativo
            sistema_operativo = platform.system()

            if sistema_operativo == "Windows":
                # Usa iconbitmap en Windows
                master.iconbitmap(icono_forma)

            elif sistema_operativo == "Darwin":  # Darwin es el nombre de sistema en macOS
                # Usa iconphoto en macOS
                icon_image = Image.open(icono_forma)
                icon_photo = ImageTk.PhotoImage(icon_image)
                master.iconphoto(False, icon_photo)

            else:
                # Opción para otros sistemas o fallback
                print("Sistema operativo no soportado para el icono de la ventana")

    def crear_frames(self, info_frames):
        # se espera un diccionario cuya key sea el nombre del frame y un dicionario que almacena los frames
        # y el value sea una set con (frame_al_que_se_agrega, 'etiqueta_para label_frame', 'configuracion_grid')
        self._info_frames = info_frames

        def declarar_frame(nombre, frame, etiqueta, posicion):
            if etiqueta:
                componente = ttk.Labelframe(frame, text=etiqueta)
            else:
                componente = ttk.Frame(frame)

            componente.grid(**posicion)
            
            self.componentes_forma[nombre] = componente

        for nombre, (nombre_frame, etiqueta, posicion) in info_frames.items():

            if nombre not in self.componentes_forma.keys():
                if nombre_frame == 'master':
                    declarar_frame(nombre, self._master, etiqueta, posicion)
                else:
                    frame_guardado = self.componentes_forma[nombre_frame]
                    declarar_frame(nombre, frame_guardado, etiqueta, posicion)

    def crear_notebook(
        self,
        nombre_notebook,
        info_pestanas,
        nombre_frame_padre='master',
        config_notebook=None,
    ):
        """
        Crea un ttkbootstrap.Notebook y sus pestañas como frames registrados en componentes_forma.

        Parámetros
        ----------
        nombre_notebook : str
            Nombre con el que se guardará el Notebook en self.componentes_forma.

        info_pestanas : dict
            Diccionario con el siguiente formato:
                {
                    'tab_datos': ('Datos generales', None),
                    'tab_detalle': ('Detalle', None),
                    'tab_config': ('Configuración', None),
                }

            - key  : nombre del frame/pestaña (se guardará en componentes_forma)
            - value: (texto_pestana, opciones_extra)
                     por ahora `opciones_extra` no se usa, pero lo dejo para futuro
                     (por ejemplo icono, tooltip, etc.).

        nombre_frame_padre : str, opcional
            Nombre del frame padre donde se va a insertar el Notebook.
            Si es 'master', se usa self._master.

        config_notebook : dict, opcional
            Diccionario con la configuración de grid y algunas opciones del notebook.
            Ejemplo:
                {
                    'row': 0,
                    'column': 0,
                    'sticky': 'nsew',
                    'padx': 5,
                    'pady': 5,
                    'bootstyle': 'primary',
                }

            Si no se pasa, se usan valores por defecto razonables.
        """

        # ---------- 1. Frame padre ----------
        if nombre_frame_padre == 'master':
            frame_padre = self._master
        else:
            frame_padre = self.componentes_forma[nombre_frame_padre]

        # ---------- 2. Configuración por defecto ----------
        if config_notebook is None:
            config_notebook = {
                'row': 0,
                'column': 0,
                'sticky': 'nsew',
                'padx': 5,
                'pady': 5,
                'bootstyle': 'primary',
            }

        # Separar opciones de estilo de las de grid
        bootstyle = config_notebook.get('bootstyle', 'primary')
        grid_cfg = {
            k: v for k, v in config_notebook.items()
            if k not in ('bootstyle',)
        }

        # ---------- 3. Crear Notebook ----------
        notebook = ttk.Notebook(frame_padre, bootstyle=bootstyle)
        notebook.grid(**grid_cfg)

        # Registrar notebook
        self.componentes_forma[nombre_notebook] = notebook
        if hasattr(self, '_posicion_componentes'):
            self._posicion_componentes[nombre_notebook] = notebook.grid_info()

        # ---------- 4. Crear pestañas (Frames dentro del Notebook) ----------
        # info_pestanas: dict nombre_tab -> (texto_pestana, opciones_extra)
        for nombre_tab, (texto_pestana, opciones_extra) in info_pestanas.items():
            # Frame de la pestaña
            frame_tab = ttk.Frame(notebook)
            # Agregar como pestaña
            notebook.add(frame_tab, text=texto_pestana)

            # Registrar el frame de la pestaña como cualquier otro frame
            self.componentes_forma[nombre_tab] = frame_tab
            if hasattr(self, '_posicion_componentes'):
                # El frame del tab no se gridea (lo maneja el Notebook),
                # pero guardamos una referencia básica
                self._posicion_componentes[nombre_tab] = {'in_notebook': nombre_notebook}

        # Ajustar el frame padre para que el notebook crezca
        # (solo si usa grid y quieres expandirlo correctamente)
        try:
            row = grid_cfg.get('row', 0)
            column = grid_cfg.get('column', 0)
            frame_padre.grid_rowconfigure(row, weight=1)
            frame_padre.grid_columnconfigure(column, weight=1)
        except Exception:
            # Por si el padre no usa grid o no soporta estos métodos
            pass
        
        return notebook

    def agregar_pestana_notebook(self, nombre_notebook, nombre_base, texto_pestana):
        """
        Agrega una pestaña al notebook y crea automáticamente
        el frame interno correspondiente (frm_...).

        nombre_notebook : str
            Notebook existente en componentes_forma.
        
        nombre_base : str
            Nombre base para crear los nombres tab_ y frm_.
        
        texto_pestana : str
            Texto que aparecerá en la pestaña.
        """

        # Verificar notebook
        if nombre_notebook not in self.componentes_forma:
            raise KeyError(f"No existe el notebook '{nombre_notebook}'")

        notebook = self.componentes_forma[nombre_notebook]

        # Crear nombres
        nombre_tab = f"tab_{nombre_base}"
        nombre_frame = f"frm_{nombre_base}"

        # Crear frame que corresponde a la pestaña visual
        frame_tab = ttk.Frame(notebook)
        notebook.add(frame_tab, text=texto_pestana)

        # Registrar frame de pestaña
        self.componentes_forma[nombre_tab] = frame_tab
        if hasattr(self, '_posicion_componentes'):
            self._posicion_componentes[nombre_tab] = {'in_notebook': nombre_notebook}

        # Crear frame interno donde irá el contenido
        frame_contenido = ttk.Frame(frame_tab)
        frame_contenido.grid(row=0, column=0, sticky=tk.NSEW, padx=5, pady=5)

        # Registrar frame interno
        self.componentes_forma[nombre_frame] = frame_contenido
        if hasattr(self, '_posicion_componentes'):
            self._posicion_componentes[nombre_frame] = {
                'row': 0,
                'column': 0,
                'sticky': tk.NSEW,
                'padx': 5,
                'pady': 5,
                'in_notebook': nombre_notebook,
                'tab': nombre_tab,
            }

        return frame_contenido
    
    def cerrar_notebook(self, nombre_notebook):
        """
        Destruye completamente un Notebook junto con todas sus pestañas
        y elimina sus registros de componentes_forma.
        """
        if nombre_notebook not in self.componentes_forma:
            return False

        notebook = self.componentes_forma[nombre_notebook]

        # Destruir el widget
        notebook.destroy()

        # Limpiar registros
        del self.componentes_forma[nombre_notebook]

        # Limpiar registros de frames asociados (tab_* y frm_*)
        if hasattr(self, '_posicion_componentes'):
            eliminar = []
            for key, value in self._posicion_componentes.items():
                if isinstance(value, dict) and value.get('in_notebook') == nombre_notebook:
                    eliminar.append(key)

            for key in eliminar:
                self._posicion_componentes.pop(key, None)
                self.componentes_forma.pop(key, None)

        return True
    
    def eliminar_pestana_por_frame(self, notebook, frame_contenido):
        """
        Elimina del Notebook la pestaña que contiene a frame_contenido.

        notebook        : widget ttk.Notebook
        frame_contenido : frame interno donde está el contenido (frm_...)
                        cuyo padre es la "página" real del notebook.
        """

        if notebook is None or frame_contenido is None:
            return False

        # page_frame es el frame que el notebook tiene registrado como pestaña
        page_frame = frame_contenido.master   # ej. .!notebook.!frame2

        # Quitar la pestaña del notebook
        try:
            notebook.forget(page_frame)
        except Exception:
            # Si por alguna razón ya no está como tab, seguimos
            pass

        # Destruir contenido y página
        try:
            frame_contenido.destroy()
        except Exception:
            pass

        try:
            page_frame.destroy()
        except Exception:
            pass

        # Opcional: limpiar componentes_forma si lo estás usando
        if hasattr(self, "componentes_forma"):
            keys_a_borrar = []
            for nombre, widget in self.componentes_forma.items():
                if widget is frame_contenido or widget is page_frame:
                    keys_a_borrar.append(nombre)

            for k in keys_a_borrar:
                del self.componentes_forma[k]

        return True
    
    def agregar_callback_table_view_al_actualizar(self, _table_view, funcion):
        table_view = self.componentes_forma.get(_table_view,None)
        if not table_view:
            return
        table_view.add_callback(funcion)

    def agregar_callback_table_view_al_buscar(self, _table_view, funcion):
        table_view = self.componentes_forma.get(_table_view,None)
        if not table_view:
            return
        table_view.add_callback_search(funcion)

    def obtener_criterio_busqueda_table_view(self, _tabla_view):
        table_view = self.componentes_forma.get(_tabla_view, None)
        if not table_view:
            return
        return getattr(table_view, "searchcriteria", None)  # Evita error si el atributo no existe
    
    def crear_componentes(self, info_componentes):
        # se espera un diccionario donde la key sea el nombre del componente
        # el value es un set con los siguientes valores (frame, tipo, estilo, etiqueta=None, hotkey=None)
        # se espera que el nombre contenga el tipo con la convencion de 3 letras para identificar los componentes
        posicion_especial = False   
        for i, (nombre, (nombre_frame, configuracion, etiqueta, hotkey)) in enumerate(info_componentes.items()):
            tipo = nombre[0:3]
            
            frame = self.componentes_forma[nombre_frame]

            if tipo in ('ent', 'tbx'):
                if isinstance(configuracion, dict):
                    componente = ttk.Entry(frame)
                    posicion_especial = True
                else:
                    componente = ttk.Entry(frame, width=configuracion)  
                self._entrys_forma.append(componente)
                

            if tipo in ('cbx', 'cbo'):
                componente = ttk.Combobox(frame, state='readonly')
                self._combobox_forma.append(componente)

                if configuracion:
                    posicion_especial = True
            
            if tipo == 'spb':
                
                if isinstance(configuracion, dict):
                    componente = ttk.Spinbox(frame, from_=0, to=23, width=5, bootstyle="success")
                    posicion_especial = True
                else:
                    componente = ttk.Spinbox(frame, width=configuracion)

                self._entrys_forma.append(componente)

            if tipo == 'btn':
                componente = ttk.Button(frame, text=etiqueta, style=configuracion)
                componente.grid(row=0, column=i, pady=5, padx=5, sticky=tk.W)   
                
                if hotkey:
                    lbl_hotkey = ttk.Label(frame, text=hotkey, anchor='center')
                    lbl_hotkey.grid(row=1, column=i, pady=5, padx=5, sticky=tk.W)  

            if tipo == 'txt':
                componente = ttk.Text(frame, width=47, height=2)
                self._entrys_forma.append(componente)   

            if tipo == 'chk':
                variable = ttk.IntVar()
                nombre_variable = f'chk_var_{nombre[4::]}'
                self.componentes_forma[nombre_variable] = variable  
                componente = ttk.Checkbutton(frame,
                                            bootstyle='success, round-toggle',
                                            text=etiqueta,
                                            variable=variable)

                componente.grid(row=0, column=i, pady=5, padx=5, sticky=tk.W)

            if tipo == 'tck':
                variable = ttk.IntVar()
                nombre_variable = f'tck_var_{nombre[4::]}'
                self.componentes_forma[nombre_variable] = variable  
                componente = ttk.Checkbutton(frame,
                                            bootstyle="outline-toolbutton",
                                            text=etiqueta,
                                            variable=variable)

                if configuracion:
                    posicion_especial = True
                else:
                    componente.grid(row=0, column=i, pady=5, padx=5, sticky=tk.W)
               
            if tipo == 'lbl':
                if configuracion is not None:
                    componente = ttk.Label(frame, **configuracion)
                else:
                    componente = ttk.Label(frame, text=etiqueta)

                if isinstance(etiqueta, dict):    
                    componente.grid(**etiqueta)
                else:
                    componente.grid(row=i, column=0, pady=5, padx=5, sticky=tk.NSEW)    

            if tipo == 'tvw':
                height = etiqueta

                if isinstance(etiqueta, str) or not etiqueta:
                    height = 4

                bootstyle = 'PRIMARY' if not hotkey else hotkey 
                componente = ttk.Treeview(master=frame,
                                          bootstyle = bootstyle,
                                          columns=configuracion,
                                          show='headings',
                                          height=height)

                self.rellenar_treeview(componente, configuracion, valor_barra_desplazamiento=height)
                componente.grid(row=0, column=0, pady=5, padx=5, sticky=tk.NSEW)    
                self._treeview_forma.append(componente) 

            if tipo == 'tbv':  # Integración de Tableview
                colors = self._master.style.colors
                componente = Tableview(
                    master=frame,
                    coldata=configuracion,
                    rowdata= self._utilerias.diccionarios_a_tuplas(etiqueta),
                    paginated=True,
                    searchable=True,
                    bootstyle=PRIMARY,
                    pagesize = 20,
                    stripecolor=None,#(colors.light, None),
                    height=20,
                    autofit=False,
                    callbacks=hotkey

                )


                componente.grid(row=0, column=0, pady=5, padx=5, sticky=tk.NSEW)

            
            if tipo == 'den':               
                componente = ttk.DateEntry(frame, dateformat='%Y-%m-%d')

            if tipo == 'mtr':
                bootstyle = 'default' if not configuracion else configuracion
                componente = ttk.Meter( master= frame,
                                        metersize=118 if not hotkey else hotkey,
                                        padding=5,
                                        amountused=25,
                                        metertype="semi",
                                        stripethickness=10,
                                        subtext=etiqueta,
                                        interactive=False,
                                        bootstyle= bootstyle
                                        )
                componente.grid(row=0, column=i, pady=2, padx=2, sticky=tk.W)

            if tipo == 'pgb':
                bootstyle = 'danger' if not etiqueta else etiqueta
                mode = configuracion if configuracion else 'determinate' 
                maximum_value = hotkey if hotkey else 100
                componente = ttk.Floodgauge(master=frame,
                                            bootstyle=bootstyle,
                                            font=('consolas', 11),
                                            mask="Completado... {}%",
                                            length=370,
                                            orient='horizontal',
                                            value=0,
                                            maximum = maximum_value,
                                            mode=mode)
                componente.grid(row=0, column=0, pady=5, padx=5, sticky=tk.NSEW)

            if tipo == 'cvs':
                componente = tk.Canvas(frame, width=290, height=450)
                componente.grid(row=0, column=0, sticky='nsew')
                frame.grid_rowconfigure(0, weight=1)
                frame.grid_columnconfigure(0, weight=1)

            if tipo not in ('pgb', 'tvw', 'tbv', 'lbl', 'btn', 'chk', 'cvs', 'mtr' ): 
                if posicion_especial and configuracion is not None:
                    componente.grid(**configuracion)    
                    
                    if tipo in ('tbx', 'ent'):
                        columna_configurada = configuracion['column']
                        columna_configurada -= 1    
                        configuracion['column'] = columna_configurada   
                        lbls = ttk.Label(frame,  text=etiqueta)
                        lbls.grid(**configuracion)                

                else:
                    if not etiqueta:
                        etiqueta = ''

                    lbls = ttk.Label(frame,  text=etiqueta)
                    lbls.grid(row=i, column=0, padx=5, pady=5, sticky=tk.W)
                    componente.grid(row=i, column=1, pady=5, padx=5, sticky=tk.W)
                    

            if tipo in ('tbx', 'cbx', 'chk') and hotkey:
                info = componente.grid_info()
                row = info['row']
                column = info['column']
                
                lbl_hotkey = ttk.Label(frame, text=hotkey, anchor='center')
                lbl_hotkey.grid(row=row+1, column=column, pady=5, padx=5, sticky=tk.W)  

            self._posicion_componentes[nombre] = componente.grid_info()
            self.componentes_forma[nombre] = componente

        # agregar evento que permite el dezplamiento entre los entrys de la forma
        self._agregar_tabulacion_entrys()
        self._agregar_filtrado_combobox()
        #self._agregar_limpieza_treeview()

    def incrementar_contador_barra_progreso(self, nombre_barra, valor):
        componente = self.componentes_forma.get(nombre_barra, None)
        valor_actual = componente['value']
        valor += valor_actual

        if componente:
            componente['value'] = valor

    def limpiar_seleccion_treeview(self, _treeview, event=None):

        if isinstance(_treeview, str):
            treeview = self.componentes_forma.get(_treeview, None)
        else:        
            treeview = _treeview

        treeview.selection_remove(treeview.selection())

    def actualizar_etiqueta_meter(self, nombre_meter, valor_etiqueta):
        meter = self.componentes_forma.get(nombre_meter,None)
        if meter:
            meter.configure(subtext=valor_etiqueta)

    def _agregar_limpieza_treeview(self):
        for treeview in self._treeview_forma:
            treeview.bind("<FocusOut>", lambda event: self.limpiar_seleccion_treeview(treeview, event)) 
    
    def _agregar_tabulacion_entrys(self):
        for entry in self._entrys_forma:
            entry.bind("<Down>", lambda event, entry = entry: self._tabular_entry(entry, 1))
            entry.bind("<Up>", lambda event, entry= entry: self._tabular_entry(entry, -1))  
    
    def _agregar_filtrado_combobox(self):
        for combobox in self._combobox_forma:
            combobox.bind("<KeyPress>", lambda event, cb=combobox: self.filtrar_combobox(cb, event))
    
    def _tabular_entry(self, entry, direction): 
        # Realiza una tabulación al siguiente Entry (direction=1) o al Entry anterior (direction=-1)

        current_index = self._entrys_forma.index(entry)
        next_index = (current_index + direction) % len(self._entrys_forma)
        self._entrys_forma[next_index].focus_set()

    def ajustar_label_en_frame(self, nombre_label, nombre_frame):

        label = self.componentes_forma.get(nombre_label, None)
        frame = self.componentes_forma.get(nombre_frame, None)

        if not label or not frame:
            return
        
        """ Ajusta la etiqueta para que ocupe todo el frame usando grid. """
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        label.grid(row=0, column=0, sticky="nsew")

    def ajustar_componente_en_frame(self, nombre_widget, nombre_frame, expandir=False):
        widget = self.componentes_forma.get(nombre_widget)
        frame = self.componentes_forma.get(nombre_frame)

        if not widget or not frame:
            return

        # Obtener información de posicionamiento si ya está en el grid
        grid_info = widget.grid_info()
        row = int(grid_info.get("row", 0))
        column = int(grid_info.get("column", 0))

        # Configura la fila y columna actuales para que se expandan
        frame.grid_rowconfigure(row, weight=1)
        frame.grid_columnconfigure(column, weight=1)

        # Expansión solo horizontal (este-oeste), sin tocar lo vertical (norte-sur)
        if expandir:
            widget.grid(row=row, column=column, sticky="nsew")
        else:
            widget.grid(row=row, column=column, sticky="ew")

    def crear_columnas_tabla(self, lista_columnas):
        #[{'nombre':'miner', 'ancho':24, 'orientacion':'izquierda', 'oculta':False}]

        if lista_columnas:
            columnas = []
            for columna in lista_columnas:
                text = columna['nombre']
                width = columna['ancho']
                column_anchor = columna['orientacion']
                hide = columna['oculta']
                
                _column_anchor = tk.W if column_anchor == 'izquierda' else tk.E
                _hide = 0 if hide == False else 1

                valores_columna = {"text": text, "stretch": False, 'width': width, 'column_anchor': _column_anchor,
                    'heading_anchor': tk.W, 'hide': _hide}

                columnas.append(valores_columna)
            return columnas
        
    def filtrar_campos_treeview(self, _treeview, texto_busqueda, columnas, aplicar_formato=None):
        treeview = _treeview

        if isinstance(_treeview, str):
            treeview = self.componentes_forma.get(_treeview, None)
            if not treeview:
                return

        if not texto_busqueda:
            return

        # Asegurarse de que texto_busqueda es una lista de términos
        if isinstance(texto_busqueda, str):
            texto_busqueda = [texto_busqueda]
        
        # Obtiene todas las columnas del treeview
        columnas_tupla = treeview['columns']

        # Obtener todas las filas del treeview
        todas_filas = treeview.get_children()
        todas_filas = set(todas_filas)

        # Aquí se guardarán todas las filas que coincidan con alguno de los términos buscados
        total_filas_coincidentes = []

        for idx, columna in enumerate(columnas_tupla):
            dic_columna = ast.literal_eval(columna)
            nombre_columna = dic_columna['text']

            if nombre_columna in columnas:
                # Filtrar las filas que coincidan con algún término de búsqueda en la columna específica
                filas_coincidentes = [
                    fila for fila in todas_filas if any(
                        termino.lower() in str(treeview.item(fila)['values'][idx]).lower()
                        for termino in texto_busqueda
                    )
                ]
                # Agregar la lista de filas_coincidentes a la lista total_filas_coincidentes
                total_filas_coincidentes.extend(filas_coincidentes)

        # Transformar en un conjunto las filas que coinciden con el filtro
        total_filas_coincidentes = set(total_filas_coincidentes)

        # Eliminar las filas que no coinciden con el filtro
        filas_a_eliminar = todas_filas - total_filas_coincidentes

        for fila in filas_a_eliminar:
            treeview.delete(fila)

        # Aplica formato si se especifica
        if aplicar_formato == 1:
            self.aplicar_formato_filas_tabla(treeview)

    def filtrar_table_view(self, _table_view, columna, valor):
        table_view = self.componentes_forma.get(_table_view, None)
        if not table_view:
            return
        table_view.filter_column_to_value(cid=columna, value=valor)

    def mostrar_solo_filas_table_view(self, _table_view, indices):
        """
        Muestra solo las filas cuyos índices globales se pasen en 'indices'.
        """
        try:
            tv = self.componentes_forma.get(_table_view)
            if tv is None:
                print(f"⚠️ mostrar_solo_filas_table_view: no existe el componente '{_table_view}'")
                return
            if not hasattr(tv, "filter_by_row_indices"):
                print(f"⚠️ El componente '{_table_view}' no implementa filter_by_row_indices")
                return
            tv.filter_by_row_indices(indices)
        except Exception as e:
            print(f"❌ Error en mostrar_solo_filas_table_view: {e}")

    def mostrar_todas_filas_table_view(self, _table_view):
        """
        Limpia filtros y muestra todas las filas.
        """
        try:
            tv = self.componentes_forma.get(_table_view)
            if tv is None:
                print(f"⚠️ mostrar_todas_filas_table_view: no existe el componente '{_table_view}'")
                return
            if not hasattr(tv, "clear_filters"):
                print(f"⚠️ El componente '{_table_view}' no implementa clear_filters")
                return
            tv.clear_filters()
        except Exception as e:
            print(f"❌ Error en mostrar_todas_filas_table_view: {e}")

    def filtrar_table_view_por_indices(self, _table_view, indices):
        """
        Alias por compatibilidad con tu código previo.
        """
        self.mostrar_solo_filas_table_view(_table_view, indices)

    def habilitar_ordenamiento_table_view(self, nombre_tableview, columnas=None):
        """
        Activa el click en encabezado para ordenar.
        columnas: lista de cids a habilitar; None = todas.
        """
        tv = self.componentes_forma.get(nombre_tableview)
        if not tv:
            print(f"⚠️ No se encontró Tableview '{nombre_tableview}'")
            return
        tv.bind_header_sorting(columnas)

    def ordenar_table_view(self, nombre_tableview, cid, ascendente=True):
        """
        Ordena programáticamente por una columna (cid).
        """
        tv = self.componentes_forma.get(nombre_tableview)
        if not tv:
            print(f"⚠️ No se encontró Tableview '{nombre_tableview}'")
            return
        tv.sort_column(cid, order="asc" if ascendente else "desc")

    def registrar_orden_personalizado(self, nombre_tableview, cid, funcion_key):
        """
        Registra una función key para ordenar esa columna.
        funcion_key(raw_value) -> comparable
        """
        tv = self.componentes_forma.get(nombre_tableview)
        if not tv:
            print(f"⚠️ No se encontró Tableview '{nombre_tableview}'")
            return
        tv.set_custom_sort_key(cid, funcion_key)

    def resetear_encabezados_orden(self, nombre_tableview):
        """
        Limpia flechas/estado de orden en encabezados.
        """
        tv = self.componentes_forma.get(nombre_tableview)
        if not tv:
            print(f"⚠️ No se encontró Tableview '{nombre_tableview}'")
            return
        tv.reset_sort_headers()

    def actualizar_etiqueta_externa_tabla_view(self, _table_view, text):

        table_view = self.componentes_forma.get(_table_view, None)
        if not table_view:
            return
        table_view.update_external_label(text)

    def filtrar_treeview(self, _treeview, texto_busqueda, columnas, aplicar_formato = None):
        treeview = _treeview
        
        if isinstance(_treeview, str):
            treeview = self.componentes_forma.get(_treeview, None)
            if not treeview:
                return
             
        # para evitar duplicidades transforma columnas en un conjunto
        columnas = set(columnas)

        if texto_busqueda:
            # obtener todas las filas del treeview
            todas_filas = treeview.get_children()
            todas_filas = set(todas_filas)

            total_filas_coincidentes = []
            for columna in columnas:
                # filtrar las filas que coincidan con el texto de búsqueda en la columna específica
                filas_coincidentes = [
                    fila for fila in todas_filas if texto_busqueda.lower() in str(treeview.item(fila)['values'][columna]).lower()

                ]
                # agregar la lista de filas_coincidentes a la lista total_filas_coincidentes
                total_filas_coincidentes.extend(filas_coincidentes)

            # transforma en un conjunto las filas que coinciden con el filtro
            total_filas_coincidentes = set(total_filas_coincidentes)

            # elimina las filas que si existen ambos conjuntos para despues solo obtener con las que se van a eliminar
            filas_a_eliminar = todas_filas - total_filas_coincidentes

            # elimina cada fila obtenida de la operacion anterior
            for fila in filas_a_eliminar:
                treeview.delete(fila)

            # aplica formato si aplica en el llamado a la funcion
            if aplicar_formato == 1:
                self.aplicar_formato_filas_tabla(treeview)

    def rellenar_table_view(self, _table_view, columnas, consulta, actualizar = False):
        table_view = self.componentes_forma.get(_table_view, None)
        if not table_view:
            print('table_view_no_encontrado')
            return
       
        filas = self._utilerias.diccionarios_a_tuplas(consulta)
        table_view.build_table_data(columnas, filas)
        print('tabla rellenada')

    def rellenar_treeview(self, _treeview, columnas, consulta=None, valor_barra_desplazamiento = None, variar_color_filas = None):

        treeview = _treeview    
        if isinstance(treeview, str):
            treeview = self.componentes_forma[_treeview]    
        # Limpiar cualquier contenido previo del treeview
        treeview.delete(*treeview.get_children())   
        columnas_ocultas=[] 
        # Configurar los encabezados de las columnas
        for index, columna in enumerate(columnas):
            column_name = columna['text']
            treeview.heading(index, text=column_name, anchor=columna['heading_anchor'])
            treeview.column(index, width=columna['width'], stretch=columna['stretch'], anchor=columna['column_anchor']) 
            #Alimenta la lista que contendra las columnas a mostrar
            if columna['hide'] == 0:
                columnas_ocultas.append(index)

        #Oculta las columnas que no aparezcan en la lista
        treeview.configure(displaycolumns = columnas_ocultas)

        if consulta:

            # Insertar filas de datos
            for idx, fila in enumerate(consulta):
                values = list(fila.values())
                self.variar_colores_de_filas_treeview(treeview, values, variar_color_filas, idx)

            #Inserta una barra de desplazamiento si la cantidad de filas que acepta el treeview supera el limite definido
            if valor_barra_desplazamiento and len(consulta) > valor_barra_desplazamiento:

                self.agregar_barra_desplazamiento_horizontal_treeview(treeview)

    def aplicar_formato_filas_tabla(self, _treeview):

        treeview = _treeview
        if isinstance(_treeview, str):
            treeview = self.componentes_forma.get(_treeview, None)
        
        if treeview:
            
            num_rows = len(treeview.get_children())

            for index, row_id in enumerate(treeview.get_children()):
                if index % 2 == 0:
                    treeview.item(row_id, tags='evenrow')
                else:
                    treeview.item(row_id, tags='oddrow')

    def variar_colores_de_filas_treeview(self, treeview, valores_fila, variar_color_filas, index):
        treeview.tag_configure('white', background='white')
        treeview.tag_configure('lightblue', background='lightblue')
        treeview.tag_configure('lightgreen', background='')
        treeview.tag_configure('orange', background='orange')   
        if not variar_color_filas:
            treeview.insert('', 'end', values=valores_fila,  tags='white')
        else:
            if variar_color_filas == 0:
                if index % 2 == 0:
                    treeview.insert('', 'end', values=valores_fila,  tags='white')
                else:
                    treeview.insert('', 'end', values=valores_fila,  tags='lightblue')

            elif variar_color_filas == 1:
                if index % 2 == 0:  # Solo aplica el color azul a filas pares
                    treeview.insert('', 'end', values=valores_fila,  tags='lightblue')
                else:
                    treeview.insert('', 'end', values=valores_fila,  tags='white')  # Otra opción para filas impares    
            elif variar_color_filas == 2:
                treeview.insert('', 'end', values=valores_fila,  tags='lightgreen')

            elif variar_color_filas == 3:
                treeview.insert('', 'end', values=valores_fila,  tags='orange')

    def colorear_fila_table_view(self, _table_view, identificador, valor_identificador, color):
        table_view = self.componentes_forma.get(_table_view, None)
        if not table_view:
            return

        colores = {
            'green': ("green", "white"),
            'red': ("red", "white"),
            'orange': ("orange", "white"),
            'blue': ("blue", "white"),
            'white': ("white", "black"),
            'lightblue':("lightblue", "black"),
            'lightgreen':("lightgreen", "black"),
            'purple': ("purple", "white"),
            'lightpink':("lightpink", "black"),


        }
        _color = colores.get(color, None)
        if not _color:
            return

        _filas = []
        row_iid = table_view.get_row_iid(identificador, valor_identificador)
        _filas.append(row_iid)

        table_view.colorize_rows_by_id(_filas, _color)

    def colorear_filas_table_view(self, _table_view, filas, color):
        table_view = self.componentes_forma.get(_table_view, None)
        if not table_view:
            return

        if not isinstance(filas, list):
            _filas = [filas]
        else:
            _filas = filas
        
        n_filas = []
        for fila in _filas:
            if not isinstance(fila, int):
                identificador = fila
                idx = table_view.get_row_index(identificador)
                if idx != -1:
                    n_filas.append(idx)
            else:
                n_filas.append(fila)
        
        _filas = n_filas
        colores = {
            'green': ("green", "white"),
            'red': ("red", "white"),
            'orange': ("orange", "white"),
            'blue': ("blue", "white"),
            'lightblue':("lightblue", "black"),
            'lightgreen':("lightgreen", "black"),
            'purple': ("purple", "white"),
            'lightpink':("lightpink", "black"),
            'black': ("black", "white"),
        }
        _color = colores.get(color, None)


        if not _color:
            return
        
        table_view.view.selection_remove(table_view.view.selection())
        
        table_view.colorize_rows(_filas, _color)

    def colorear_fila_seleccionada_treeview(self, _treeview, fila, color=None): 
        if isinstance(_treeview, str):
            treeview = self.componentes_forma[_treeview]

        seleccion = treeview.selection()
        if seleccion:
             treeview.selection_remove(fila)    
        fuente='white'

        if color == 'warning':
            codigo_color = '#F0AD4E'
        elif color == 'success':
            codigo_color = '#02B875'
        elif color == 'info':
            codigo_color = '#17A2B8'
        elif color == 'danger':
            codigo_color = '#D9534F'
        elif color == 'light':
            codigo_color = 'black'
        else:
            codigo_color = 'white'
            fuente = 'black'    
        tag_id = str(uuid.uuid4())
        treeview.tag_configure(tag_id, background=codigo_color, foreground=fuente)
        treeview.item(fila, tags=(tag_id,)) 
    
    def agregar_barra_desplazamiento_horizontal_treeview(self, treeview):

        #obten el master del treeview
        master_treeview = self.obtener_master_ventana(componente=treeview)
        # obtener la ultima columna
        final_column = len(treeview["columns"])+1
        # Crear una barra de desplazamiento vertical
        scrollbar = ttk.Scrollbar(master=master_treeview)
        scrollbar.grid(row=0, column=final_column, sticky=tk.NS)
        #configura la barra con respecto al treeview
        treeview.config(yscrollcommand=scrollbar.set)
        #configura el treeview respecto a la barra
        scrollbar.config(command=treeview.yview)  
          
    def agregar_hotkeys_forma(self, eventos):   
        """
        ejemplo de uso
            self.agregar_hotkeys_forma({
            "Ctrl+C": self.hola_mundo
        })
        """ 
        def execute_function(event, eventos):
            if event.state & 0x0004:  # Combinación con Ctrl
                key_combo = f"Ctrl+{event.keysym.upper()}"
            else:
                key_combo = event.keysym.upper()    
            if key_combo in eventos:
                eventos[key_combo]()    
        self._master.bind("<Key>", lambda event: execute_function(event, eventos))  
    
    def enfocar_componente(self, nombre_componente):
        tipo = nombre_componente[:3]
        componente = self.componentes_forma.get(nombre_componente)

        if not componente:
            return

        def _focus_first_row(tree):
            tree.focus_set()
            filas = tree.get_children("")
            if filas:
                primera = filas[0]
                tree.focus(primera)
                tree.selection_set(primera)
                tree.see(primera)  # asegúrate de que sea visible

        if tipo in ("tvw", "tbv"):
            # Para ttkbootstrap.Tableview, el Treeview real suele estar en .view
            tree = getattr(componente, "view", componente)
            _focus_first_row(tree)
        else:
            componente.focus_set()
                                       
    def ordenar_filas_treeview_por_campo(self, nombre_treeview, nombre_campo):
        filas = self.obtener_filas_treeview(nombre_treeview)

        valores_filas = [self.procesar_fila_treeview(nombre_treeview, fila) for fila in filas]
        
        valores_campo = [fila[nombre_campo] for fila in valores_filas]
        
        valores_campo.sort()
        
        filas_ordenadas = []
        
        for valor_campo in valores_campo:
            for fila in valores_filas:
                if fila[nombre_campo] == valor_campo:
                    filas_ordenadas.append(fila)
        
        return filas_ordenadas
    
    def cargar_eventos(self, eventos):  
        for nombre, componente in self.componentes_forma.items():
            tipo = nombre[0:3]  

            if nombre in eventos.keys():    
                funcion = eventos[nombre]
                if not isinstance(funcion, tuple):  
                    if tipo in ('btn'):
                        componente.config(command=funcion)  
                    if 'cbx' in tipo:
                        componente.bind('<<ComboboxSelected>>', funcion)    
                    if 'tbx' in tipo:
                        componente.bind('<Return>', funcion)

                    if 'chk' in tipo:
                        nombre_variable = f'chk_var_{nombre[4::]}'
                        variable = self.componentes_forma.get(nombre_variable, None)    
                        if variable:
                            #lambda *args: funcion(),
                            variable.trace_add("write", funcion)

                    if 'tck' in tipo:
                        
                        nombre_variable = f'tck_var_{nombre[4::]}'
                        variable = self.componentes_forma.get(nombre_variable, None)    
                        if variable:
                            #lambda *args: funcion(),
                            variable.trace_add("write", funcion)

                    if 'den' in tipo:
                        componente.bind("<<DateEntrySelected>>", funcion) 
                else:   
                    if tipo == 'tvw': 
                        if funcion[1] == 'seleccion':
                            componente.bind("<<TreeviewSelect>>", funcion[0])
                               
                        if funcion[1] == 'doble_click':
                            componente.bind("<Double-1>", funcion[0])

                        if funcion[1] == 'suprimir':
                            componente.bind('<KeyPress-Delete>', funcion[0])

                        if funcion[1] == 'enter':
                            componente.bind("<Return>", funcion[0])

                        if funcion[1] == 'enfocar':
                            componente.bind("<FocusIn>", funcion[0])

                        if funcion[1] == 'desenfocar':
                            componente.bind("<FocusOut>", funcion[0])

                    if tipo == 'tbv':

                        if funcion[1] == 'seleccion':
                            componente.view.bind("<<TreeviewSelect>>", funcion[0])

                        if funcion[1] == 'doble_click':
                            componente.view.bind("<Double-1>", funcion[0])

                        if funcion[1] == 'suprimir':
                            componente.view.bind('<KeyPress-Delete>', funcion[0])

                        if funcion[1] == 'enter':
                            componente.view.bind("<Return>", funcion[0])

                        if funcion[1] == 'enfocar':
                            componente.view.bind("<FocusIn>", funcion[0])

                        if funcion[1] == 'desenfocar':
                            componente.view.bind("<FocusOut>", funcion[0])

    def crear_popup_ttkbootstrap(self,
                             master=None,
                             titulo=None,
                             ocultar_master=False,
                             ejecutar_al_cierre=None,
                             preguntar=None,
                             nombre_icono = None
                             ):
        """
        Popup minimalista y estable:
        - Oculta/recupera la ventana master (con contador simple).
        - Icono opcional via self.agregar_icono_ventana(popup).
        - Cierre con Escape.
        - Pregunta opcional antes de cerrar.
        - Callback opcional al cerrar.
        """
        import tkinter as tk
        from tkinter import messagebox
        import ttkbootstrap as ttk

        titulo = titulo or "Ventana"

        # ---------- raíz ----------
        root = master or getattr(self, "_master", None) or tk._default_root
        if root is None:
            root = ttk.Window()  # fallback
            root.withdraw()

        # ---------- contador de ocultamiento ----------
        if not hasattr(self, "_popup_hide_count"):
            self._popup_hide_count = 0

        # ---------- crear popup ----------
        popup = ttk.Toplevel(root)
        popup.withdraw()
        popup.title(titulo)
        popup.resizable(False, False)

        # Icono (si tienes el helper)
        try:
            self.agregar_icono_ventana(master=master, nombre_icono = nombre_icono)
        except Exception:
            pass

        # ---------- ocultar master si aplica ----------
        oculto_este_master = False
        if ocultar_master:
            try:
                if self._popup_hide_count == 0:
                    root.withdraw()
                self._popup_hide_count += 1
                oculto_este_master = True
            except Exception:
                pass

        # ---------- cierre ----------
        def _restaurar_master_si_corresponde():
            if oculto_este_master:
                try:
                    self._popup_hide_count = max(0, self._popup_hide_count - 1)
                    if self._popup_hide_count == 0:
                        root.deiconify()
                        try:
                            root.lift()
                            root.focus_set()
                        except Exception:
                            pass
                except Exception:
                    pass

        def cerrar():
            # Confirmación opcional
            if preguntar:
                try:
                    if not messagebox.askyesno("Confirmar", preguntar, parent=popup):
                        return
                except Exception:
                    pass

            # Callback opcional
            if ejecutar_al_cierre:
                try:
                    ejecutar_al_cierre()
                except Exception as e:
                    try:
                        messagebox.showerror("Error", f"Ocurrió un error al cerrar:\n{e}", parent=popup)
                    except Exception:
                        pass

            _restaurar_master_si_corresponde()
            try:
                popup.destroy()
            except Exception:
                pass

        popup.protocol("WM_DELETE_WINDOW", lambda: cerrar())
        popup.bind("<Escape>", lambda e: cerrar())

        # ---------- centrar y mostrar ----------
        try:
            popup.update_idletasks()
            sw, sh = popup.winfo_screenwidth(), popup.winfo_screenheight()
            w, h = popup.winfo_reqwidth(), popup.winfo_reqheight()
            x, y = max(0, (sw - w) // 2), max(0, (sh - h) // 2)
            popup.geometry(f"+{x}+{y}")
        except Exception:
            pass

        popup.deiconify()
        try:
            popup.lift()
            popup.focus_set()
        except Exception:
            pass

        return popup
        
    def rellenar_cbx(self, nombre_cbx, valores, sin_seleccione=None):
        cbx = self.componentes_forma.get(nombre_cbx)
        if cbx is None:
            return  # opcional: o lanza/printa advertencia

        # Guardar estado y selección actuales para restaurar si aplica
        estado_prev = cbx.cget('state')
        seleccion_previa = cbx.get()

        # Normalizar valores sin mutar el original
        if not valores:
            opciones = []
        else:
            # Copia, convierte a str y de-duplica preservando orden
            vistos = set()
            opciones = []
            for v in list(valores):
                s = "" if v is None else str(v)
                if s not in vistos:
                    vistos.add(s)
                    opciones.append(s)

        # Insertar "Seleccione" al inicio cuando NO se pide omitirlo
        if not sin_seleccione:
            if "Seleccione" in opciones:
                # muévelo al inicio si ya existía
                opciones = ["Seleccione"] + [o for o in opciones if o != "Seleccione"]
            else:
                opciones = ["Seleccione"] + opciones

        try:
            # Habilitar temporalmente para cargar sin bloquear
            cbx.configure(state='normal')

            # Cargar opciones
            cbx['values'] = tuple(opciones)

            # Elegir qué mostrar:
            if not opciones:
                cbx.set('')
            else:
                # 1) Si la selección previa sigue siendo válida, consérvala
                if seleccion_previa and seleccion_previa in opciones:
                    cbx.set(seleccion_previa)
                else:
                    # 2) Si no, toma el primer elemento (que puede ser 'Seleccione')
                    cbx.set(opciones[0])

        finally:
            # Restaurar el estado anterior (readonly o el que tuviera)
            cbx.configure(state=estado_prev)
  
    def crear_popup_ttkbootstrap_sin_bloqueo(self,
                                        master=None,
                                        titulo=None,
                                        ocultar_master=False,
                                        ejecutar_al_cierre=None,
                                        preguntar=None,
                                        nombre_icono=None):
        """
        Popup NO modal (sin bloqueo):
        - NO usa grab_set() ni wait_window()
        - Puede ocultar/restaurar master con contador (igual que tu base)
        - Icono opcional
        - Cierre con Escape
        - Pregunta opcional antes de cerrar
        - Callback opcional al cerrar
        """
        import tkinter as tk
        from tkinter import messagebox
        import ttkbootstrap as ttk

        titulo = titulo or "Ventana"

        # ---------- raíz ----------
        root = master or getattr(self, "_master", None) or tk._default_root
        if root is None:
            root = ttk.Window()  # fallback
            root.withdraw()

        # ---------- contador de ocultamiento ----------
        if not hasattr(self, "_popup_hide_count"):
            self._popup_hide_count = 0

        # ---------- crear popup ----------
        popup = ttk.Toplevel(root)
        popup.withdraw()
        popup.title(titulo)
        popup.resizable(False, False)

        # (opcional) comportamiento "toolwindow" (no siempre funciona en Linux igual)
        # popup.transient(root)  # <- deja la ventana asociada al root sin hacerla modal

        # Icono (si tienes el helper)
        try:
            # OJO: tu helper parece aplicar icono al master; si quieres al popup, ajusta tu helper.
            # Intento pasando el popup por si tu helper lo soporta.
            self.agregar_icono_ventana(master=popup, nombre_icono=nombre_icono)
        except Exception:
            try:
                self.agregar_icono_ventana(master=master, nombre_icono=nombre_icono)
            except Exception:
                pass

        # ---------- ocultar master si aplica ----------
        oculto_este_master = False
        if ocultar_master:
            try:
                if self._popup_hide_count == 0:
                    root.withdraw()
                self._popup_hide_count += 1
                oculto_este_master = True
            except Exception:
                pass

        # ---------- restaurar master ----------
        def _restaurar_master_si_corresponde():
            if oculto_este_master:
                try:
                    self._popup_hide_count = max(0, self._popup_hide_count - 1)
                    if self._popup_hide_count == 0:
                        root.deiconify()
                        try:
                            root.lift()
                            root.focus_set()
                        except Exception:
                            pass
                except Exception:
                    pass

        # ---------- cierre ----------
        def cerrar():
            # Confirmación opcional
            if preguntar:
                try:
                    if not messagebox.askyesno("Confirmar", preguntar, parent=popup):
                        return
                except Exception:
                    pass

            # Callback opcional
            if ejecutar_al_cierre:
                try:
                    ejecutar_al_cierre()
                except Exception as e:
                    try:
                        messagebox.showerror("Error", f"Ocurrió un error al cerrar:\n{e}", parent=popup)
                    except Exception:
                        pass

            _restaurar_master_si_corresponde()
            try:
                popup.destroy()
            except Exception:
                pass

        popup.protocol("WM_DELETE_WINDOW", cerrar)
        popup.bind("<Escape>", lambda e: cerrar())

        # ---------- centrar y mostrar ----------
        try:
            popup.update_idletasks()
            sw, sh = popup.winfo_screenwidth(), popup.winfo_screenheight()
            w, h = popup.winfo_reqwidth(), popup.winfo_reqheight()
            x, y = max(0, (sw - w) // 2), max(0, (sh - h) // 2)
            popup.geometry(f"+{x}+{y}")
        except Exception:
            pass

        popup.deiconify()

        # No bloqueante: solo elevamos (sin grab)
        try:
            popup.lift()
            popup.focus_set()
        except Exception:
            pass

        # Extra: si el usuario cierra el root, cerramos también el popup sin explotar
        try:
            popup.bind("<Destroy>", lambda e: _restaurar_master_si_corresponde())
        except Exception:
            pass

        return popup
    

    def crear_popup_ttkbootstrap_modeless(
        self,
        master=None,
        titulo=None,
        ocultar_master=False,          # por defecto NO ocultar
        ejecutar_al_cierre=None,
        preguntar=None,
        nombre_icono=None,
        topmost=False
):
        """
        Popup realmente NO MODAL:
        - NUNCA grab_set
        - Fuerza grab_release
        - Fuerza root.attributes('-disabled', False) si existe
        - No iconifica/withdraw por defecto
        """
        import tkinter as tk
        from tkinter import messagebox
        import ttkbootstrap as ttk

        titulo = titulo or "Ventana"

        root = master or getattr(self, "_master", None) or tk._default_root
        if root is None:
            root = ttk.Window()
            root.withdraw()

        popup = ttk.Toplevel(root)
        popup.withdraw()
        popup.title(titulo)
        popup.resizable(False, False)

        # Icono
        try:
            self.agregar_icono_ventana(master=popup, nombre_icono=nombre_icono)
        except Exception:
            pass

        # NO ocultar master por defecto (si lo pides, se hace, pero no es recomendado si quieres multitarea)
        oculto_este_master = False
        if ocultar_master:
            try:
                root.withdraw()
                oculto_este_master = True
            except Exception:
                pass

        def _restaurar_master():
            if oculto_este_master:
                try:
                    root.deiconify()
                    root.lift()
                    root.focus_set()
                except Exception:
                    pass

        def _desmodalizar():
            """Quita cualquier bloqueo global."""
            # 1) Si algún código dejó el root deshabilitado (Windows)
            try:
                root.attributes("-disabled", False)
            except Exception:
                pass

            # 2) Suelta grab si existe (esto es lo que típicamente bloquea el panel)
            try:
                popup.grab_release()
            except Exception:
                pass

            # 3) Por si alguien hizo grab en otra ventana, intenta liberar el grab actual del root
            try:
                g = root.grab_current()
                if g is not None:
                    g.grab_release()
            except Exception:
                pass

        def cerrar():
            if preguntar:
                try:
                    if not messagebox.askyesno("Confirmar", preguntar, parent=popup):
                        return
                except Exception:
                    pass

            if ejecutar_al_cierre:
                try:
                    ejecutar_al_cierre()
                except Exception as e:
                    try:
                        messagebox.showerror("Error", f"Ocurrió un error al cerrar:\n{e}", parent=popup)
                    except Exception:
                        pass

            _desmodalizar()
            _restaurar_master()
            try:
                popup.destroy()
            except Exception:
                pass

        popup.protocol("WM_DELETE_WINDOW", cerrar)
        popup.bind("<Escape>", lambda e: cerrar())

        # Centrar
        try:
            popup.update_idletasks()
            sw, sh = popup.winfo_screenwidth(), popup.winfo_screenheight()
            w, h = popup.winfo_reqwidth(), popup.winfo_reqheight()
            x, y = max(0, (sw - w) // 2), max(0, (sh - h) // 2)
            popup.geometry(f"+{x}+{y}")
        except Exception:
            pass

        popup.deiconify()

        if topmost:
            try:
                popup.attributes("-topmost", True)
            except Exception:
                pass

        # 🔥 clave: desmodalizar al mostrar
        _desmodalizar()

        try:
            popup.lift()
            popup.focus_set()
        except Exception:
            pass

        # si se destruye por cualquier vía, intenta restaurar/desmodalizar
        try:
            popup.bind("<Destroy>", lambda e: (_desmodalizar(), _restaurar_master()))
        except Exception:
            pass

        return popup


    def crear_popup_ttkbootstrap_async(self,
                                  titulo=None,
                                  master=None,
                                  ocultar_master=False,
                                  ejecutar_al_cierre=None,
                                  preguntar=None,
                                  nombre_icono=None,
                                  cascade=True,
                                  cascade_step=26):
        """
        Popup NO modal (async):
        - NO usa grab_set() ni wait_window()
        - Permite múltiples popups: cascade opcional para evitar superposición
        - Fuerza focus/raise al interactuar (FocusIn y click)
        - Topmost “flash” breve para asegurar que Windows enfoque correctamente
        - Icono opcional
        - Escape para cerrar
        - Pregunta opcional antes de cerrar
        - Callback opcional al cerrar
        """
        import tkinter as tk
        from tkinter import messagebox
        import ttkbootstrap as ttk

        titulo = titulo or "Ventana"

        # ---------- root ----------
        root = master or getattr(self, "_master", None) or tk._default_root
        if root is None:
            root = ttk.Window()
            root.withdraw()

        # ---------- contador de ocultamiento ----------
        if not hasattr(self, "_popup_hide_count"):
            self._popup_hide_count = 0

        # ---------- contador cascade ----------
        if not hasattr(self, "_popup_cascade_i"):
            self._popup_cascade_i = 0

        # ---------- crear popup ----------
        popup = ttk.Toplevel(root)
        popup.withdraw()
        popup.title(titulo)
        popup.resizable(False, False)

        # Importante: NO lo hagas modal; transient ayuda, pero con múltiples ventanas puede estorbar.
        # Aun así, en Windows normalmente conviene transient para orden Z relativo al root.
        # Si te diera problemas, comenta esta línea.
        try:
            popup.transient(root)
        except Exception:
            pass

        # Icono (si tienes helper)
        try:
            self.agregar_icono_ventana(master=popup, nombre_icono=nombre_icono)
        except Exception:
            pass

        # ---------- ocultar master si aplica ----------
        oculto_este_master = False
        if ocultar_master:
            try:
                if self._popup_hide_count == 0:
                    root.withdraw()
                self._popup_hide_count += 1
                oculto_este_master = True
            except Exception:
                pass

        def _restaurar_master_si_corresponde():
            if oculto_este_master:
                try:
                    self._popup_hide_count = max(0, self._popup_hide_count - 1)
                    if self._popup_hide_count == 0:
                        root.deiconify()
                        try:
                            root.lift()
                            root.focus_set()
                        except Exception:
                            pass
                except Exception:
                    pass

        # ---------- cierre ----------
        def cerrar():
            # Confirmación opcional
            if preguntar:
                try:
                    if not messagebox.askyesno("Confirmar", preguntar, parent=popup):
                        return
                except Exception:
                    pass

            if ejecutar_al_cierre:
                try:
                    ejecutar_al_cierre()
                except Exception as e:
                    try:
                        messagebox.showerror("Error", f"Ocurrió un error al cerrar:\n{e}", parent=popup)
                    except Exception:
                        pass

            _restaurar_master_si_corresponde()
            try:
                popup.destroy()
            except Exception:
                pass

        popup.protocol("WM_DELETE_WINDOW", cerrar)
        popup.bind("<Escape>", lambda e: cerrar())

        # ---------- centrar + cascade ----------
        try:
            popup.update_idletasks()
            sw, sh = popup.winfo_screenwidth(), popup.winfo_screenheight()
            w, h = popup.winfo_reqwidth(), popup.winfo_reqheight()

            x = max(0, (sw - w) // 2)
            y = max(0, (sh - h) // 2)

            if cascade:
                # cascada por ventana
                i = int(self._popup_cascade_i or 0)
                dx = (i * cascade_step) % max(1, (sw - w - 40))
                dy = (i * cascade_step) % max(1, (sh - h - 80))
                x = max(0, min(sw - w - 10, x + dx))
                y = max(0, min(sh - h - 60, y + dy))
                self._popup_cascade_i = i + 1

            popup.geometry(f"+{x}+{y}")
        except Exception:
            pass

        popup.deiconify()

        # ---------- foco/raise robusto ----------
        def _bring_to_front():
            # 1) Nunca dejes el root deshabilitado (por si alguna lib lo tocó)
            try:
                root.attributes("-disabled", False)
            except Exception:
                pass

            # 2) Subir y enfocar
            try:
                popup.lift()
            except Exception:
                pass

            # 3) “Flash” topmost breve para que Windows de verdad enfoque
            try:
                popup.attributes("-topmost", True)
                popup.after(80, lambda: popup.attributes("-topmost", False))
            except Exception:
                pass

            try:
                popup.focus_force()
            except Exception:
                try:
                    popup.focus_set()
                except Exception:
                    pass

        # Cuando reciba foco o le hagan click: trae al frente
        popup.bind("<FocusIn>", lambda e: _bring_to_front())
        popup.bind("<Button-1>", lambda e: _bring_to_front())
        popup.bind("<ButtonPress>", lambda e: _bring_to_front())

        # Al mostrarse, también
        try:
            popup.after(0, _bring_to_front)
        except Exception:
            pass

        # Seguridad: si se destruye, restaura master si aplica
        try:
            popup.bind("<Destroy>", lambda e: _restaurar_master_si_corresponde())
        except Exception:
            pass

        return popup
            
    def posicionar_frame(self, nombre_frame, posicion=None):
        info_frame = self._info_frames[nombre_frame]
        posicion = info_frame[2] if not posicion else posicion
        frame = self.componentes_forma[nombre_frame]
        frame.grid(**posicion)  
    
    def ocultar_componente(self, nombre_componente):
        componente = self.componentes_forma.get(nombre_componente, None)
        if componente:
            componente.grid_forget()
            self._master.update_idletasks() 
    
    def ocultar_frame(self, nombre_frame):
        frame = self.componentes_forma.get(nombre_frame, None)
        if frame:
            frame = self.componentes_forma[nombre_frame]
            frame.grid_forget() 
    
    def obtener_input_componente(self, nombre_componente):  
        componente = self.componentes_forma.get(nombre_componente, None)    
        if componente:
            tipo = nombre_componente[0:3]   
            if tipo in ('tbx', 'spb', 'ent', 'cbo', 'cbx'):
                return componente.get()

            if tipo == 'txt':
                return componente.get("1.0", tk.END)

            if tipo == 'lbl':
                return componente.cget('text')  
            if tipo == 'den':
                fecha_str = componente.entry.get()
                if not fecha_str:
                    return
                try:
                    return datetime.strptime(fecha_str, '%Y-%m-%d').date()
                except:
                    return

            if  tipo == 'chk':
                nombre_variable = f'chk_var_{nombre_componente[4::]}'
                variable = self.componentes_forma.get(nombre_variable, None)    
                if variable:
                    return variable.get()   
    
    def obtener_master_ventana(self, nombre_componente=None, componente = None):
        widget = self.componentes_forma.get(nombre_componente,None) if not componente else componente
        if not widget:
            return  
        parent = widget.winfo_parent()
        master = widget._nametowidget(parent)   
        return master   
    
    def insertar_input_componente(self, nombre_componente, input, con_saltos_de_linea=False):
        componente = self.componentes_forma.get(nombre_componente, None)
        tipo = nombre_componente[0:3]
        if not componente:
            return

        if tipo in ('tbx', 'ent'):
            self.desbloquear_componente(nombre_componente)
            input = '' if input is None else input
            componente.delete(0, tk.END)
            componente.insert(0, input)

        if tipo in ('cbo', 'cbx'):
            # --- Mejora robusta para Combobox ---
            # Guardar estado previo y habilitar temporalmente
            estado_prev = componente.cget('state')
            self.desbloquear_componente(nombre_componente)  # debería poner state='normal'

            valores = componente['values'] or ()
            # Normaliza input a str y strip
            s_in = '' if input is None else str(input).strip()

            # Construye un mapa para coincidencia tolerante (lower + strip)
            norm = lambda s: ('' if s is None else str(s).strip()).lower()
            mapa_normalizado = {norm(v): v for v in valores}

            # 1) match exacto
            valor_final = None
            if s_in in valores:
                valor_final = s_in
            else:
                # 2) match tolerante (lower/strip)
                v_norm = norm(s_in)
                if v_norm in mapa_normalizado:
                    valor_final = mapa_normalizado[v_norm]
                else:
                    # 3) fallback: 'Seleccione' si existe
                    if 'Seleccione' in valores:
                        valor_final = 'Seleccione'
                    else:
                        # 4) primer valor disponible o vacío
                        valor_final = valores[0] if len(valores) > 0 else ''

            componente.set(valor_final)

            # Restaurar estado previo (readonly/disabled/etc.)
            componente.configure(state=estado_prev if estado_prev else 'readonly')

        if tipo == 'txt':
            self.desbloquear_componente(nombre_componente)
            input = '' if not input else input
            if not con_saltos_de_linea:
                input = input.replace('\n', '').strip()
            componente.delete("1.0", tk.END)
            componente.insert("1.0", input)

        if tipo == 'lbl':
            componente.config(text=input)

        if tipo == 'den':
            input = str(input)
            componente.entry.delete(0, tk.END)
            componente.entry.insert(0, input)

        if tipo == 'mtr':
            amount_total = input[0]
            amount_used = input[1]
            if amount_total == 0:
                if amount_used == 0:
                    amount_total, amount_used = 1, 0
                else:
                    amount_total = amount_used
            componente.configure(amountused=amount_used, amounttotal=amount_total)
    
    def limpiar_filas_treeview(self,nombre_treeview):
        treeview = self.componentes_forma.get(nombre_treeview, None)    
        if treeview:
        # Elimina todas las filas del TreeView
            for item in treeview.get_children():
                treeview.delete(item)   

    def limpiar_seleccion_table_view(self, _nombre_table_view):
        table_view = self.componentes_forma.get(_nombre_table_view, None)
        if not table_view:
            return
        table_view.reset_row_filters()

    def actualizar_filas_tabla_view(self, _nombre_table_view, consulta):
        table_view = self.componentes_forma.get(_nombre_table_view, None)
        if not table_view:
            return
        
        table_view.clear_rows()
        # Limpia las filas actuales

        filas = self._utilerias.diccionarios_a_tuplas(consulta)

        for fila in filas:
            table_view.insert_row(fila)
        
    def obtener_filas_table_view(self, _table_view, visibles = False, filtradas = False, seleccionadas = False):
        table_view = self.componentes_forma.get(_table_view, None)
        if not table_view:
            return

        return table_view.get_rows(visible=visibles, filtered=filtradas, selected=seleccionadas)

    def paginar_table_view(self, _table_view):
        table_view = self.componentes_forma.get(_table_view, None)
        if not table_view:
            return
        
        table_view.goto_next_page()
            
    def procesar_filas_table_view(self, _table_view, visibles = False, filtradas = False, seleccionadas = False):
        table_view = self.componentes_forma.get(_table_view, None)
        if not table_view:
            return

        # Obtener las filas según los filtros
        filas = table_view.get_rows(visible=visibles, filtered=filtradas, selected=seleccionadas)

        if not filas:
            return

        # Obtener los nombres de las columnas
        columnas = table_view.get_columns()
        nombres_columnas = [col.headertext for col in columnas]

        # Procesar las filas para obtener diccionarios
        filas_procesadas = []

        for fila in filas:
            valores_fila = fila.values  # Obtener los valores de la fila

            # Crear un diccionario combinando nombres de columnas con valores de la fila
            fila_procesada = {nombres_columnas[i]: valor for i, valor in enumerate(valores_fila)}

            filas_procesadas.append(fila_procesada)

        # Retornar las filas procesadas
        return filas_procesadas
     
    def limpiar_filtros_table_view(self, _table_view, criteria=True):
        table_view = self.componentes_forma.get(_table_view, None)
        if not table_view:
            return
        
        if criteria:
            table_view.reset_table()
        else:
             table_view.tablerows_filtered.clear()

    def limpiar_componentes(self, lista_componentes):   
        _lista_componentes = lista_componentes  
        if not isinstance(lista_componentes, list):
            _lista_componentes = [lista_componentes]    
        for nombre_componente in _lista_componentes:
            # Verificar si el componente existe en el diccionario
            componente = self.componentes_forma.get(nombre_componente)
            if componente is None:
                continue  # O puedes usar 'pass' para simplemente continuar sin hacer nada  
            tipo = nombre_componente[0:3]   
            if tipo in ('tbx', 'ent'):
                componente.delete(0, tk.END)
            elif tipo == 'den':
                componente.entry.delete(0, tk.END)

            elif tipo in ('cbo', 'cbx'):
                componente.set('Seleccione')    
            elif tipo == 'txt':
                componente.delete("1.0", tk.END)    
            elif tipo == 'lbl':
                componente.config(text='')  
            elif tipo == 'tvw':
                self.limpiar_filas_treeview(nombre_componente)  
            elif tipo == 'tbv':
                componente.delete_rows()
            elif tipo == 'chk':
                self.cambiar_estado_checkbutton(nombre_componente, 'deseleccionado')

    def obtener_resolucion_frame(self, frame):

        if isinstance(frame, str):
           frame = self.componentes_forma[frame]

        frame.update_idletasks()  # Asegura que el frame esté completamente renderizado
        ancho = frame.winfo_width()
        alto = frame.winfo_height()
        
        return ancho, alto
    
    def situar_ventana_arriba(self, frame, width: int = None, height: int = None):
        """
        Centra la ventana horizontalmente y la coloca
        en la parte superior de la pantalla.

        Compatible con:
        - Tk
        - Toplevel
        - Frame
        """

        if isinstance(frame, str):
            frame = self.componentes_forma[frame]

        # Si recibe un Frame obtener la ventana raíz
        ventana = frame.winfo_toplevel()

        ventana.update_idletasks()

        screen_width = ventana.winfo_screenwidth()
        screen_height = ventana.winfo_screenheight()

        # Tomar dimensiones reales de la ventana
        w = width or ventana.winfo_width()
        h = height or ventana.winfo_height()

        # Fallback si aún no renderiza correctamente
        if w <= 1:
            w = ventana.winfo_reqwidth()

        if h <= 1:
            h = ventana.winfo_reqheight()

        x = int((screen_width - w) / 2)
        y = 0

        ventana.geometry(f"{w}x{h}+{x}+{y}")

        try:
            ventana.lift()
            ventana.focus_force()
        except Exception:
            pass
    def ajustar_columnas_a_resolucion(self, columnas, ancho_objetivo=1366):
        # Calcular el ancho total de columnas visibles
        ancho_actual = sum(col['width'] for col in columnas if col.get('hide',0) == 0)

        if ancho_actual == 0:
            return columnas  # Evitar división por cero
        
        ancho_objetivo, alto_objetivo = self.obtener_resolucion_pantalla()
        
        # Calcular el factor de escala
        factor = ancho_objetivo / ancho_actual

        # Crear nueva lista con anchos ajustados
        columnas_ajustadas = []
        for col in columnas:
            nueva_col = col.copy()
            if col.get('hide',0) == 0:
                nueva_col['width'] = int(col['width'] * factor)
            columnas_ajustadas.append(nueva_col)
        
        return columnas_ajustadas

    def obtener_resolucion_pantalla(self):
        """Devuelve el ancho y alto de la pantalla principal."""
        root = tk.Tk()
        root.withdraw()
        ancho = root.winfo_screenwidth()
        alto = root.winfo_screenheight()
        root.destroy()
        return ancho, alto

    def validar_resolucion(self, min_ancho=1024, min_alto=768):
        ancho_pantalla = self._master .winfo_screenwidth()
        alto_pantalla = self._master.winfo_screenheight()

        print(f"Resolución detectada: {ancho_pantalla}x{alto_pantalla}")

        if ancho_pantalla >= min_ancho and alto_pantalla >= min_alto:
            return True
        else:
            return False

    def crear_barra_herramientas(self, parametros, nombre_frame, vertical=False):

        iconos_barra_herramientas = []
        labels_hotkey = []
        labels_etiqueta = []
        barra_herramientas = parametros
        frame_herramientas = nombre_frame

        if isinstance(nombre_frame, str):
            frame_herramientas = self.componentes_forma.get(nombre_frame, None)

        if not frame_herramientas:
            return

        for herramienta in barra_herramientas:
            nombre_icono = herramienta['nombre_icono']
            # Cargar el icono de la herramienta
            ruta_icono = self._rutas.obtener_ruta_icono(nombre_icono)
            icono = ImageTk.PhotoImage(file=ruta_icono)
            iconos_barra_herramientas.append(icono)

            # Usamos enumerate para tener el índice (i) automáticamente
        for i, herramienta in enumerate(barra_herramientas):
            # Obtener los valores de cada herramienta
            nombre_boton = herramienta['nombre']
            etiqueta = herramienta['etiqueta']
            icono = iconos_barra_herramientas[i]
            comando = herramienta['comando']
            hotkey = herramienta['hotkey'] if 'hotkey' in herramienta.keys() else ''

            # --- Lógica de Posicionamiento (Grid) ---
            if vertical:
                # Si es vertical: Todo en columna 0, las filas aumentan de 3 en 3 por cada herramienta
                # Estructura: Botón arriba, Etiqueta medio, Hotkey abajo
                row_btn, col_btn = i * 3, 0
                row_lbl, col_lbl = i * 3 + 1, 0
                row_hk, col_hk = i * 3 + 2, 0

                # Opcional: Añadir padding vertical extra entre grupos de herramientas
                pady_grupo = 10 if i > 0 else 5
            else:
                # Si es horizontal: Filas fijas (0, 1, 2), las columnas aumentan de 1 en 1
                row_btn, col_btn = 0, i
                row_lbl, col_lbl = 1, i
                row_hk, col_hk = 2, i
                pady_grupo = 5

            # Crear el botón de la herramienta
            boton_herramienta = ttk.Button(master=frame_herramientas, bootstyle='light', width=10,
                                           image=icono, name=nombre_boton, command=comando)
            # Aplicamos el grid calculado
            boton_herramienta.grid(row=row_btn, column=col_btn, padx=5, pady=(pady_grupo, 0))

            # Crear la etiqueta para la etiqueta de la herramienta
            etiqueta_boton = ttk.Label(master=frame_herramientas, text=etiqueta, font=('Consolas', 7, 'bold'))
            etiqueta_boton.grid(row=row_lbl, column=col_lbl, pady=0, padx=0)
            labels_etiqueta.append(etiqueta_boton)

            # Crear la etiqueta para la hotkey
            etiqueta_hotkey = ttk.Label(master=frame_herramientas, text=hotkey, font=('Consolas', 7, 'bold'))
            etiqueta_hotkey.grid(row=row_hk, column=col_hk, pady=(0, 5), padx=0)
            labels_hotkey.append(etiqueta_hotkey)

        self.refrescar_tamano_forma()

        return iconos_barra_herramientas, labels_hotkey, labels_etiqueta
    
    def refrescar_tamano_forma(self):
        """
        Recalcula el tamaño de la ventana principal después de agregar/quitar elementos.
        Funciona aunque self._master sea un Frame: se toma su toplevel.
        Evita fallar si la ventana ya fue destruida.
        Además: centra la ventana en la pantalla.
        """
        if self._master is None:
            return

        # Asegurarnos de trabajar sobre la ventana (Tk / Toplevel), no sobre un Frame
        master = self._master.winfo_toplevel()

        try:
            # Actualiza layout pendiente
            master.update_idletasks()

            # Tamaño requerido por el contenido
            width = master.winfo_reqwidth()
            height = master.winfo_reqheight()

            # --- Centrado ---
            # Dimensiones de pantalla
            screen_w = master.winfo_screenwidth()
            screen_h = master.winfo_screenheight()

            # Calcula top-left para centrar
            x = max(0, (screen_w - width) // 2)
            y = max(0, (screen_h - height) // 2)

            # Ajusta tamaño y centra
            master.geometry(f"{width}x{height}+{x}+{y}")

            # Opcional: asegurar que el WM procese el geometry
            master.update_idletasks()

        except tk.TclError as e:
            # Suele ocurrir si la ventana ya fue destruida o no hay loop activo
            print(f"⚠️ No se pudo refrescar tamaño (TclError): {e}")
        except AttributeError as e:
            # Por si algo raro no tiene geometry / winfo_*
            print(f"⚠️ No se pudo refrescar tamaño (AttributeError): {e}")

    def mostrar_componente(self, nombre_componente):
        componente = self.componentes_forma[nombre_componente]
        configuracion = self._posicion_componentes[nombre_componente]

        componente.grid(row=configuracion['row'],
                    column=configuracion['column'],
                    padx=configuracion['padx'],
                    pady=configuracion['pady'],
                    sticky=configuracion['sticky'])

    def agregar_validacion_tbx(self, nombre_tbx, tipo_validacion):
        """
        Aplica validación en vivo (por tecla) a un Entry.
        - nombre_tbx: widget o nombre en self.componentes_forma
        - tipo_validacion: 'nombre', 'telefono', 'cantidad', 'rfc', 'cif', 'codigo_postal', 'codigo_barras'
        """
        tbx = nombre_tbx
        if isinstance(nombre_tbx, str):
            tbx = self.componentes_forma.get(nombre_tbx, None)
        if not tbx:
            return

        # Adaptador que SI usa el valor propuesto (%P)
        def _vc_adapter(proposed, entry=tbx, tipo=tipo_validacion):
            return self.validar_entry(entry, tipo, proposed)

        vcmd = (self._master.register(_vc_adapter), '%P')

        # Validación por tecla = determinista, evita “focos” impredecibles
        tbx.config(validate='key', validatecommand=vcmd)
    
    def validar_entry(self, entry, tipo_validacion, proposed=None):
        """
        entry: widget (no se usa para leer texto, sólo referencia si la necesitas)
        tipo_validacion: str
        proposed: SIEMPRE el valor propuesto (%P)
        """
        texto = '' if proposed is None else proposed

        # Permitir borrar todo
        if texto == '':
            return True

        u = self._utilerias
        if tipo_validacion == 'nombre':
            return u.es_nombre_de_persona(texto)
        elif tipo_validacion == 'telefono':
            return u.es_numero_de_telefono(texto)
        elif tipo_validacion == 'cantidad':
            return u.es_cantidad(texto)
        elif tipo_validacion == 'rfc':
            return u.es_rfc(texto)
        elif tipo_validacion == 'cif':
            return u.es_cif(texto)
        elif tipo_validacion == 'codigo_postal':
            return u.es_codigo_postal(texto)
        elif tipo_validacion == 'codigo_barras':
            return u.es_codigo_barras(texto)
        else:
            return True

    def bloquear_componente(self, nombre_componente):
        componente = self.componentes_forma.get(nombre_componente, None)
        if not componente:
            return
        
        tipo = nombre_componente[0:3]

        if tipo in ('tbx', 'txt'):
            componente.config(foreground='black')
            componente.config(state='disable')  
        
        if tipo == 'tvw':
            componente.config(state='disabled')

        if tipo in ('cbx', 'btn', 'chk'):
            componente.config(state='disabled') 
        
        if tipo == 'den':
            componente.entry.config(state='disable')

    def desbloquear_componente(self, nombre_componente):
        componente = self.componentes_forma.get(nombre_componente, None)
        if not componente:
            return
        componente.config(state='normal')   
    
    def cambiar_estado_checkbutton(self, nombre_check_button, estado=None):
        nombre_variable = f'chk_var_{nombre_check_button[4::]}'
        variable = self.componentes_forma.get(nombre_variable, None)    
        if variable:
            if not estado:
                if variable.get() == 1:  # Si está seleccionado
                    variable.set(0)  # Desseleccionarlo
                else:
                    variable.set(1)  # Seleccionarlo

            if estado:
                if estado == 'seleccionado':
                    variable.set(1) 
                if estado == 'deseleccionado':
                    variable.set(0) 
    
    def obtener_filas_treeview(self, nombre_treview):
        treeview = self.componentes_forma.get(nombre_treview, None)

        if not treeview:

            return False    
        return treeview.get_children()  
    
    def remover_fila_treeview(self, nombre_treeview, fila):
        treeview = self.componentes_forma.get(nombre_treeview, None)

        if not treeview:

            return False    
        treeview.delete(fila)   
    
    def remover_fila_table_view(self, nombre_table_view, dic_valores_fila, identificador):
        table_view = self.componentes_forma.get(nombre_table_view, None)
        
        if not table_view:
            return False  
        
        valor_identificador = dic_valores_fila[identificador]
        iid_row = table_view.get_row_iid(identificador, valor_identificador)

        table_view.delete_row(iid=iid_row)
    
    def obtener_valores_fila_treeview(self, nombre_treeview, fila):
        treeview = self.componentes_forma.get(nombre_treeview, None)

        if not treeview:
            print('treeview no encontrado funcion obtener_valores_fila_treeview')
            return False    
        
        return tuple(valor for valor in treeview.item(fila)['values']) 
    
    def obtener_seleccion_filas_treeview(self, nombre_treeview):    
    
        treeview = self.componentes_forma.get(nombre_treeview, None)    
    
        if not treeview:
            print('treeview no encontrado')
            return

        return treeview.selection()
        
    def seleccionar_fila_treeview(self, nombre_treeview, fila):
        """
        Selecciona una fila en un ttk.Treeview.
        - nombre_treeview: nombre del componente en self.componentes_forma
        - fila: índice 1-based (1=primera) o directamente el item_id (str) del treeview
        Retorna True si se seleccionó; False en caso contrario.
        """
        treeview = self.componentes_forma.get(nombre_treeview)
        if treeview is None:
            return False

        children = treeview.get_children()
        if not children:
            return False

        # Si pasan un item_id directamente
        if isinstance(fila, str):
            if fila not in children:
                return False
            item_id = fila
        else:
            # Normalizar a entero 1-based
            try:
                idx = int(fila)
            except (TypeError, ValueError):
                return False
            if idx < 1 or idx > len(children):
                return False
            item_id = children[idx - 1]

        # Limpiar selección previa y seleccionar la nueva
        try:
            sel_actual = treeview.selection()
            if sel_actual:
                treeview.selection_remove(sel_actual)
            treeview.selection_set(item_id)
            treeview.focus(item_id)
            treeview.see(item_id)   # asegura que sea visible
            return True
        except Exception:
            return False   
    
    def copiar_fila_de_un_treeview_a_otro(self, treeview_origen, treeview_destino, fila, al_principio=None):
                    
        valores_fila = self.obtener_valores_fila_treeview(treeview_origen, fila)
        self.insertar_fila_treeview(treeview_destino, valores_fila, al_principio)

    def procesar_fila_treeview(self, nombre_treeview, fila):
        treeview = self.componentes_forma.get(nombre_treeview, None)
    
        if not treeview:
            print('treeview no encontrado funcion procesar_fila_treeview')
    
        if treeview:
            
            valores_fila = self.obtener_valores_fila_treeview(nombre_treeview, fila)
            columnas_tupla = treeview['columns']
    
            if len(valores_fila) != len(columnas_tupla):
                print("Las columnas y los valores no tienen la mimsma cantidad de valores.")
                print(valores_fila)
                print([ast.literal_eval(columna)['text'] for columna in columnas_tupla])
                return
    
            valores_fila_dic = {}
            for idx, columna in enumerate(columnas_tupla):
                dic_columna = ast.literal_eval(columna)
                texto = dic_columna['text']
                valores_fila_dic[texto] = valores_fila[idx]
    
            return valores_fila_dic
        
    def actualizar_fila_table_view_diccionario(self, nombre_tableview, identificador, dic_valores_fila):
        tableview = self.componentes_forma.get(nombre_tableview, None)
        if tableview:
            columnas = tableview.get_columns()
            columnas_tupla = tuple([col.headertext for col in columnas])
            valores_fila = []

            idx_identificador = 0
            for idx, columna in enumerate(columnas_tupla):
                if columna == identificador:
                    idx_identificador = idx
                if columna in dic_valores_fila.keys():
                    valores_fila.append(dic_valores_fila[columna])
                    
            tableview.update_viewdata_row(idx_identificador, valores_fila)

    def actualizar_fila_treeview_diccionario(self, nombre_treeview, fila, dic_valores_fila):
        treeview = self.componentes_forma.get(nombre_treeview, None)
        if treeview:
            columnas_tupla = treeview['columns']
            valores_fila = []
            for idx, columna in enumerate(columnas_tupla):
                dic_columna = ast.literal_eval(columna)
                texto = dic_columna['text']
                if texto in dic_valores_fila.keys():
                    valores_fila.append(dic_valores_fila[texto])

            self.actualizar_fila_treeview(nombre_treeview, fila, valores_fila)

    def numero_filas_seleccionadas_treeview(self, nombre_treeview):
        treeview = self.componentes_forma.get(nombre_treeview, None)
        if treeview:
            return len(treeview.selection())    
    
    def validar_seleccion_una_fila_treeview(self, nombre_treeview):

        filas = self.numero_filas_seleccionadas_treeview(nombre_treeview)
        if not filas:
            return False    
        if 1 < filas > 1:
            self.mostrar_mensaje('Debe seleccionar un registro de la tabla')
            return False

        return True 
    
    def validar_seleccion_una_fila_table_view(self, nombre_table_view):

        filas = self.obtener_filas_table_view(nombre_table_view, seleccionadas=True)
        if not filas:
            return False    
        if 1 < len(filas) > 1:
            self.mostrar_mensaje('Debe seleccionar un registro de la tabla')
            return False

        return True 

    def numero_filas_treeview(self, nombre_treeview):
        treeview = self.componentes_forma.get(nombre_treeview, None)
        return len(treeview.get_children()) 
    
    def actualizar_fila_treeview(self, _treeview, fila, datos_fila):
        if isinstance(_treeview, str):
            componente = self.componentes_forma.get(_treeview, None)
        else:
            componente = _treeview

        if componente:
            componente.item(fila, values=datos_fila)

    def insertar_fila_treeview(self, treeview, datos_fila, al_principio=None): 
        if isinstance(treeview, str):
            componente = self.componentes_forma.get(treeview, None)
        else:
            componente = treeview

        if componente and not al_principio:
            componente.insert('', 'end', values=datos_fila)

        if componente and al_principio:
            componente.insert('', 0, values=datos_fila)

    def mostrar_mensaje(self, mensaje, master=None, tipo=None):
        if not master:
            master = self._master
        if not tipo or tipo == 'error':
                
            ttk.dialogs.Messagebox.show_error(message=mensaje,
                                                    parent= master)
        if tipo == 'info':
            ttk.dialogs.Messagebox.show_info(message=mensaje,
                                                    parent= master)

        #master.grab_set()
    
    def mostrar_mensaje_pregunta(self, mensaje, master=None):
        if not master:
            master = self._master

        resultado = ttk.dialogs.Messagebox.yesno(message=mensaje,
                                             parent=master)

        if resultado == 'No':
            return False

        return True 
    
    def crear_progressbar(self, nombre='pgb_barra', bootstyle='danger', configuracion='determinate', valor_maximo=100):
        barra = ttk.Floodgauge(
            master=self._master,
            bootstyle=bootstyle,
            font=('Consolas', 11),
            mask="Completado... 0%",
            length=420,
            orient='horizontal',
            value=0,
            maximum=valor_maximo,
            mode=configuracion
        )
        barra.mode_personalizado = configuracion
        barra.valor_maximo_real = valor_maximo

        barra.grid(row=0, column=0, pady=(5, 0), padx=5, sticky=tk.NSEW)
        self.componentes_forma[nombre] = barra

        etiqueta = ttk.Label(
            master=self._master,
            text="",
            font=('Consolas', 10),
            anchor='w',
            justify='left'
        )
        etiqueta.grid(row=1, column=0, pady=(0, 5), padx=5, sticky=tk.EW)

        self.componentes_forma['lbl_barra'] = etiqueta

        try:
            self._master.grid_columnconfigure(0, weight=1)
        except Exception:
            pass

        return barra
    
    def actualizar_progreso_barra(self, nombre, valor):
        barra = self._obtener_barra(nombre)
        if not barra:
            return
        if barra.mode_personalizado == "indeterminate":
            barra.start()
        else:
            barra.configure(value=valor)

    def reiniciar_progreso_barra(self, nombre):
        barra = self._obtener_barra(nombre)
        if not barra:
            return
        barra.configure(value=0)
        barra.stop()

    def _obtener_barra(self, nombre):
        if isinstance(nombre, str):
            return self.componentes_forma.get(nombre)
        return nombre if isinstance(nombre, ttk.Floodgauge) else None
    
    def procesar_con_barra(self, nombre_barra, total_elementos, funcion_procesamiento, fin_callback=None):
        if total_elementos <= 0:
            if fin_callback:
                fin_callback()
            return

        def procesar(indice):
            if indice >= total_elementos:
                if fin_callback:
                    fin_callback()
                return

            # Actualiza progreso
            self.actualizar_progreso_barra(nombre_barra, ((indice + 1) * 100 / total_elementos))

            # `continuar` se pasa automáticamente a la función de procesamiento
            def continuar():
                self._master.after(0, lambda: procesar(indice + 1))

            funcion_procesamiento(indice, continuar)

        procesar(0)
    
    def crear_formulario_simple(self, lista_tuplas_componentes, titulo = None, titulo_frame_tabla = None):  
        
        fila_frame_tabla = len(lista_tuplas_componentes) + 1
        fila_frame_botones = fila_frame_tabla + 1   
        frames = {
            'frame_principal': ('master', None,
                                {'row': 0, 'column': 0, 'sticky': tk.NSEW}),

            'frame_componentes': ('frame_principal', titulo,
                                  {'row': 0, 'column': 0,   'pady': 2, 'padx': 2,
                                    'sticky': tk.W}), 

             'frame_tabla': ('frame_principal', titulo_frame_tabla,
                             {'row': fila_frame_tabla, 'column': 0, 'columnspan': 2, 'pady': 2, 'padx': 2,
                              'sticky': tk.NSEW}),

            'frame_botones': ('frame_principal', None,
                              {'row': fila_frame_botones, 'column': 0, 'padx': 0, 'pady': 5, 'sticky': tk.W}),
            }   
        self.crear_frames(frames)

        componentes = {}
        for i, (nombre, etiqueta) in enumerate(lista_tuplas_componentes):

            tipo = nombre[0:3]  
            if tipo in ('cbx', 'tbx'):
                componentes[nombre] = ('frame_componentes', None, etiqueta, None)   
            if tipo == 'den':
                componentes[nombre] = ('frame_componentes', None, etiqueta, None)   
            if tipo == 'txt':
                componentes[nombre] = ('frame_componentes', None, etiqueta, None)   
            if tipo == 'tvw':
                componentes[nombre] = ('frame_tabla', etiqueta, 5, None)
            
            if tipo == 'tbv':
                componentes[nombre] = ('frame_tabla', etiqueta, 5, None)
            
            if tipo == 'chk':
                componentes[nombre] = ('frame_componentes', {'row': i, 'column': 1, 'pady': 2, 'padx': 2, 'sticky': tk.W}, etiqueta, None)

            if tipo == 'btn':
                componentes[nombre] = ('frame_botones', 'primary', etiqueta, None)

        componentes['btn_cancelar'] = ('frame_botones', 'danger', 'Cancelar', None)


        self.crear_componentes(componentes)
        self.configurar_ventana_ttkbootstrap()

    def filtrar_combobox(self, combobox, event):
        letra = event.char.lower()

        opciones_originales = combobox['values']
        if not opciones_originales:
            return

        for index, elemento in enumerate(opciones_originales):
            if elemento.lower().startswith(letra):
                combobox.set(elemento)
                break

    def ajustar_ancho_componente(self, nombre_componente, valor_width):
        tipo = nombre_componente[0:3]
        componente = self.componentes_forma.get(nombre_componente, None)
        if componente:
            if tipo in ('tbx', 'cbx', 'txt'):
                componente.config(width=valor_width)

    def ajustar_alto_componente(self, nombre_componente, valor_height):
        tipo = nombre_componente[0:3]
        componente = self.componentes_forma.get(nombre_componente, None)
        if componente:
            if tipo in ('tbx', 'tvw', 'txt'):
                componente.config(height=valor_height)

    def validar_cantidad_tbx(self, tbx_cantidad):
        cantidad = self.obtener_input_componente(tbx_cantidad)
        if not cantidad:
            self.mostrar_mensaje('Debe introducir una cantidad.')
            return

        if not self._utilerias.es_cantidad(cantidad):
            self.mostrar_mensaje('Debe introducir una cantidad válida.')
            return

        cantidad_decimal = self._utilerias.redondear_valor_cantidad_a_decimal(cantidad)

        if cantidad_decimal <= 0:
            self.mostrar_mensaje('La cantidad no puede menor o igual a cero.')
            return
        
        return cantidad_decimal
    
    def obtener_valor_tbx_tableview(self, nombre_table_view):
        tabla = self.componentes_forma.get(nombre_table_view,None)
        if not tabla:
            return
        
        return tabla.searchcriteria
    
    def insertar_valor_tbx_tableview(self, nombre_table_view, valor): 
        tabla = self.componentes_forma.get(nombre_table_view,None)
        if not tabla:
            return
        
        tabla.searchcriteria = str(valor)

    def enfocar_tbx_table_view(self, nombre_table_view):
        tabla = self.componentes_forma.get(nombre_table_view,None)
        if not tabla:
            return

        tabla.focus_search_term()

    def insertar_imagen_canvas(
            self,
            canvas: str,
            ruta_imagen: str,
            x=0,
            y=0,
            anchor="center"
    ):
        """
        Inserta una imagen escalada proporcionalmente
        dentro del Canvas sin distorsionarla.
        """
        if isinstance(canvas,str):
            canvas = self.componentes_forma.get(canvas, None)
        
        if not canvas:
            return

        canvas.update_idletasks()

        ancho_canvas = canvas.winfo_width()
        alto_canvas = canvas.winfo_height()

        if ancho_canvas <= 1 or alto_canvas <= 1:
            return None, None

        imagen = Image.open(ruta_imagen)

        ancho_img, alto_img = imagen.size

        # Calcular escala proporcional
        escala = min(
            ancho_canvas / ancho_img,
            alto_canvas / alto_img
        )

        nuevo_ancho = int(ancho_img * escala)
        nuevo_alto = int(alto_img * escala)

        imagen = imagen.resize(
            (nuevo_ancho, nuevo_alto),
            Image.LANCZOS
        )

        photo = ImageTk.PhotoImage(imagen)

        # Limpiar imágenes anteriores
        canvas.delete("all")

        # Centrar automáticamente
        image_id = canvas.create_image(
            ancho_canvas // 2,
            alto_canvas // 2,
            image=photo,
            anchor=anchor
        )

        # Mantener referencia viva
        canvas.image = photo

        return image_id, photo
    
    def insertar_texto_label_frame(self, label_frame, text):

        frame = self.componentes_forma.get(label_frame,None)
        if frame:
            frame.config(text=text, bootstyle='dark')
    
    def obtener_texto_label_frame(self, label_frame):

        frame = self.componentes_forma.get(label_frame, None)

        if frame:
            return frame.cget('text')

        return ''

     