import platform
import subprocess
import difflib

try:
    import win32print
except Exception:
    win32print = None


class PredeterminarImpresora:
    """
    Clase robusta para establecer la impresora predeterminada.
    Hace coincidencia inteligente y busca la impresora más similar.
    """

    def __init__(self, nombre_impresora: str):
        if not nombre_impresora:
            self.ok = False
        else:
            self.ok = self._establecer_impresora_predeterminada(nombre_impresora)

    # ----------------- Normalización -----------------

    def _normalizar(self, nombre: str) -> str:
        return (
            nombre.lower()
                  .replace("_", " ")
                  .replace("-", " ")
                  .strip()
        )

    # ----------------- Listado de impresoras -----------------

    def _listar_impresoras(self):
        so = platform.system()
        try:
            if so == 'Windows' and win32print:
                flags = 2 | 4
                return sorted({p[2] for p in win32print.EnumPrinters(flags)})
            else:
                salida = subprocess.check_output(
                    ['lpstat', '-a'], stderr=subprocess.DEVNULL
                )
                nombres = [line.split()[0] for line in salida.decode().splitlines()]
                return sorted(set(nombres))
        except Exception:
            return []

    # ----------------- Búsqueda inteligente -----------------

    def _buscar_impresora_mas_parecida(self, nombre_usuario, impresoras):
        objetivo = self._normalizar(nombre_usuario)

        # 1) Coincidencia EXACTA normalizada
        for imp in impresoras:
            if self._normalizar(imp) == objetivo:
                return imp

        # 2) Coincidencia por "contiene el nombre"
        for imp in impresoras:
            if objetivo in self._normalizar(imp):
                return imp

        # 3) Coincidencia difusa: elegir la más similar
        impresoras_normalizadas = {imp: self._normalizar(imp) for imp in impresoras}
        mejor = difflib.get_close_matches(objetivo, impresoras_normalizadas.values(), n=1, cutoff=0.5)

        if mejor:
            # buscar la impresora original cuyo normalizado coincide
            for original, norm in impresoras_normalizadas.items():
                if norm == mejor[0]:
                    return original

        return None

    # ----------------- Establecer predeterminada -----------------

    def _establecer_impresora_predeterminada(self, nombre_usuario: str) -> bool:
        so = platform.system()

        try:
            impresoras = self._listar_impresoras()
            if not impresoras:
                return False

            # Encontrar la impresora más parecida
            seleccion = self._buscar_impresora_mas_parecida(nombre_usuario, impresoras)
            if not seleccion:
                print("No se encontró impresora similar:", nombre_usuario)
                return False

            print("Imp. seleccionada:", seleccion)

            # WINDOWS
            if so == "Windows" and win32print:
                win32print.SetDefaultPrinter(seleccion)
                return True

            # macOS / Linux CUPS
            if so in ("Darwin", "Linux"):
                subprocess.run(
                    ["lpoptions", "-d", seleccion],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=True
                )
                return True

            return False

        except Exception as e:
            print("Error predeterminando impresora:", e)
            return False