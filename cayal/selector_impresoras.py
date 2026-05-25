import platform
import subprocess

try:
    import win32print  # Solo en Windows
except Exception:
    win32print = None

from .ventanas import Ventanas


class SelectorImpresoras:
    """
    Selector de impresoras multiplataforma (Windows / macOS / Linux CUPS).
    Si predeterminar=True, al confirmar se define como impresora predeterminada del SO.
    """

    def __init__(self, master, utilerias, predeterminar: bool = False):
        self._master = master
        self._ventanas = Ventanas(self._master)
        self._utilerias = utilerias
        self._predeterminar = bool(predeterminar)

        self.selected_printer = None

        self._cargar_componentes_forma()
        self._cargar_eventos()
        self._rellenar_cbx_impresoras()
        self._ventanas.configurar_ventana_ttkbootstrap(titulo='Impresoras')

    # ---------------- UI ----------------

    def _cargar_componentes_forma(self):
        componentes = [
            ('cbx_impresoras', 'Impresoras:'),
            ('btn_guardar', 'Aceptar'),
            ('btn_cancelar', 'Cancelar'),
        ]
        self._ventanas.crear_formulario_simple(componentes, 'Selector Impresoras')

    def _cargar_eventos(self):
        eventos = {
            'btn_guardar': self.seleccionar_impresora,
            'btn_cancelar': self._master.destroy,
        }
        self._ventanas.cargar_eventos(eventos)

    def _rellenar_cbx_impresoras(self):
        impresoras = self._listar_impresoras()
        predeterminada = self._impresora_predeterminada()

        self._ventanas.rellenar_cbx('cbx_impresoras', impresoras or [], 'Seleccione')
        if predeterminada:
            self._ventanas.insertar_input_componente('cbx_impresoras', predeterminada)

    # ------------- Acciones -------------

    def seleccionar_impresora(self):
        self.selected_printer = self._ventanas.obtener_input_componente('cbx_impresoras')

        if not self.selected_printer:
            self._ventanas.mostrar_mensaje("Selecciona una impresora.", self._master)
            return

        if self._predeterminar:
            ok = self._establecer_impresora_predeterminada(self.selected_printer)
            if ok:
                self._ventanas.mostrar_mensaje(
                    f"Impresora predeterminada establecida: {self.selected_printer}", self._master
                )
            else:
                self._ventanas.mostrar_mensaje(
                    f"No se pudo establecer como predeterminada:\n{self.selected_printer}", self._master
                )

        self._master.destroy()

    # ----------- Backend impresoras -----------

    def _listar_impresoras(self):
        so = platform.system()
        try:
            if so == 'Windows' and win32print is not None:
                # PRINTER_ENUM_LOCAL (2) | PRINTER_ENUM_CONNECTIONS (4)
                flags = 2 | 4
                return sorted({p[2] for p in win32print.EnumPrinters(flags)})
            else:
                # macOS / Linux con CUPS
                salida = subprocess.check_output(['lpstat', '-a'], stderr=subprocess.DEVNULL)
                nombres = []
                for linea in salida.decode(errors='ignore').splitlines():
                    linea = linea.strip()
                    if not linea:
                        continue
                    nombre = linea.split()[0]
                    nombres.append(nombre)
                return sorted(set(nombres))
        except Exception:
            return []

    def _impresora_predeterminada(self):
        so = platform.system()
        try:
            if so == 'Windows' and win32print is not None:
                return win32print.GetDefaultPrinter()
            else:
                salida = subprocess.check_output(['lpstat', '-d'], stderr=subprocess.DEVNULL).decode(errors='ignore')
                partes = salida.strip().split(':', 1)
                if len(partes) == 2:
                    return partes[1].strip()
                return None
        except Exception:
            impresoras = self._listar_impresoras()
            return impresoras[0] if impresoras else None

    def _establecer_impresora_predeterminada(self, nombre_impresora: str) -> bool:
        """Establece la impresora predeterminada del sistema (Windows/macOS/Linux)."""
        so = platform.system()
        try:
            if so == "Windows" and win32print is not None:
                win32print.SetDefaultPrinter(nombre_impresora)
                return True
            elif so in ("Darwin", "Linux"):
                # CUPS
                subprocess.run(
                    ["lpoptions", "-d", nombre_impresora],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=True
                )
                return True
            else:
                return False
        except Exception:
            return False