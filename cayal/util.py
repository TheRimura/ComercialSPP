from .rutas_archivos import RutasArchivos
import decimal
import locale
import tkinter as tk
from .impuestos import Impuestos
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN, getcontext

import re
from tkinter.font import Font
from datetime import datetime, timedelta
from decimal import InvalidOperation
import socket
import platform  
import tempfile
import os


class Utilerias:

    def __init__(self):
        self._rutas = RutasArchivos()
        self._impuestos = Impuestos()

    def obtener_hostname(self):
        try:
            hostname = socket.gethostname()
            return hostname
        except Exception as e:
            return f"Error al obtener el hostname: {e}"

    def calcular_monto_sin_iva(self, monto):
        """
        Calcula el monto sin IVA a partir del monto dado.
        El IVA considerado es del 16%.
        
        Args:
            monto (float, int, Decimal): El monto total con IVA.
        
        Returns:
            Decimal: El monto sin el 16% de IVA.
        """
        if not isinstance(monto, (float, int, Decimal)):
            raise ValueError("El monto debe ser un número (float, int o decimal)")
        
        monto_decimal = Decimal(monto)
        iva_rate = Decimal('0.16')
        monto_sin_iva = monto_decimal / (1 + iva_rate)
        
        return monto_sin_iva
    
    from decimal import Decimal, ROUND_HALF_UP


    def calcular_monto_sin_impuesto(
        self,
        precio_con_impuesto,
        tipo_impuesto,
        iva=Decimal('0.16'),
        ieps=Decimal('0.08'),
        ieps_6=Decimal('0.06'),
        cuota_500=Decimal('0'),
        cuota_1000=Decimal('0'),
        cuota_galon=Decimal('0'),
        cantidad=Decimal('1')
    ):
        precio = Decimal(str(precio_con_impuesto))
        iva = Decimal(str(iva))
        ieps = Decimal(str(ieps))
        ieps_6 = Decimal(str(ieps_6))
        cuota_500 = Decimal(str(cuota_500))
        cuota_1000 = Decimal(str(cuota_1000))
        cuota_galon = Decimal(str(cuota_galon))
        cantidad = Decimal(str(cantidad))

        if tipo_impuesto == 10:  # Sin impuestos
            base = precio

        elif tipo_impuesto == 5:  # Solo IVA
            base = precio / (Decimal('1') + iva)

        elif tipo_impuesto == 15:  # Solo IEPS 8%
            base = precio / (Decimal('1') + ieps)

        elif tipo_impuesto == 16:  # IVA 16% + IEPS 8%
            base = precio / ((Decimal('1') + ieps) * (Decimal('1') + iva))

        elif tipo_impuesto == 22:  # IVA 16% + IEPS 6%
            base = precio / ((Decimal('1') + ieps_6) * (Decimal('1') + iva))

        elif tipo_impuesto == 18:  # IVA + cuota 500
            base_sin_iva = precio / (Decimal('1') + iva)
            base = base_sin_iva - (cuota_500 * cantidad)

        elif tipo_impuesto == 19:  # IVA + cuota 1000
            base_sin_iva = precio / (Decimal('1') + iva)
            base = base_sin_iva - (cuota_1000 * cantidad)

        elif tipo_impuesto == 20:  # IVA + cuota galón
            base_sin_iva = precio / (Decimal('1') + iva)
            base = base_sin_iva - (cuota_galon * cantidad)

        else:
            return precio.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        return base.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def convertir_numero_a_moneda(self, valor):
        valor_decimal = self.redondear_valor_cantidad_a_decimal(valor)
        return self.convertir_decimal_a_moneda(valor_decimal)

    def convertir_moneda_a_decimal(self, valor):
        # Eliminar símbolos de moneda y separadores de miles
        valor_sin_comas = valor.replace('$', '').replace(',', '')
        # Convertir a tipo decimal con 2 decimales de precisión
        return decimal.Decimal(valor_sin_comas).quantize(decimal.Decimal('.01'))

    def convertir_decimal_a_moneda(self, valor):
        # Determina el sistema operativo
        if platform.system() == 'Windows':
            locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')  # Ajusta esto según el locale que necesites en Windows
        else:  # Para macOS y otros sistemas Unix-like
            try:
                locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')  # Cambia según tus necesidades
            except locale.Error:
                print("Locale not supported. Using default.")

        # Formatea el valor como moneda
        return locale.currency(valor, grouping=True)

    def es_cantidad(self, text) -> bool:
        text = str(text)

        if text.find('.') != -1:
            if text.replace(".", "", 1).isdigit():
                return True
        elif text.isdigit():
            return True
        else:
            return False

    def es_codigo_barras(self, cadena):

        if not cadena:
            return

        if not cadena.isdigit():
            return False  # Verifica que la cadena sea completamente numérica.
        
        if len(cadena) < 6:  # Se puede ajustar el número mínimo de caracteres.
            return False  # Verifica que tenga al menos 12 dígitos.
        
        return True  # Si pasa las validaciones, es un código de barras válido.

    def validar_unidad(self, decimal: float, unidad: str) -> bool:
        """
        Valida si un número decimal es aplicable según la unidad del producto.
        
        - Si la unidad es "PIEZA", el número debe ser entero (sin residuo).
        - Si la unidad es "PESO", cualquier número decimal es válido.
        
        Args:
            decimal (float): El número a validar.
            unidad (str): La unidad del producto ("PIEZA" o "PESO").
        
        Returns:
            bool: True si es válido, False si no.
        """
        if unidad.upper() != "KILO":
            # Unidades PIEZA deben ser números enteros
            return decimal % 1 == 0
        
        elif unidad.upper() == "KILO":
            # Unidades PESO permiten cualquier decimal
            return True
        else:
            # Si la unidad no es reconocida, no es válida
            return False

    
    def es_flotante(self, text) -> bool:
        text = str(text)
        return True if text.find('.') != -1 else False


    def obtener_master(self, widget):
        parent = widget.winfo_parent()
        master = widget._nametowidget(parent)
        return master
    
    def calcular_totales_partida(self, precio, cantidad, tipo_impuesto_id, clave_unidad, clave_sat):
        self._impuestos.precio = precio
        self._impuestos.cantidad = cantidad
        self._impuestos.clave_unidad = clave_unidad
        self._impuestos.clave_sat = clave_sat

        valores_partida = self._impuestos.calcular_valores_partida(tipo_impuesto_id)

        nueva_partida = {
            'cantidad': valores_partida['cantidad'],
            'precio': valores_partida['precio'],
            'subtotal': valores_partida['subtotal'],
            'iva': valores_partida['iva'],
            'ieps': valores_partida['ieps'],
            'impuestos': valores_partida['impuestos'],
            'total': valores_partida['total'],
            'retenciones': valores_partida['retenciones'],
            'clave_unidad': valores_partida['clave_unidad'],
            'clave_sat': valores_partida['clave_sat'],
        }
        return nueva_partida
    
    def calcular_precio_con_impuesto_producto(self, info_producto):
        sale_price = info_producto.get('SalePrice', 0.0)
        unit_price = info_producto.get('UnitPrice', 0.0)
        
        precio = sale_price if sale_price != 0 else unit_price

        self._impuestos.precio = precio
        self._impuestos.cantidad = 1
        tipo_impuesto_id = info_producto.get('TaxTypeID', 10)

        if tipo_impuesto_id == 10:
            info_producto['SalePriceWithTaxes'] = self.redondear_valor_cantidad_a_decimal(precio)

        else:
            valores = self._impuestos.calcular_valores_partida(tipo_impuesto_id)
            info_producto['SalePriceWithTaxes'] = valores['total']

        return info_producto
        
    def obtener_directorio_documentos(self, temporal=False):
        """
        Devuelve la ruta al directorio de documentos del usuario.
        Si temporal=True y el sistema es Windows, devuelve la carpeta temporal (%TEMP%).
        """
        # Si se solicita la carpeta temporal del sistema
        if temporal:
            return tempfile.gettempdir()

        sistema = platform.system()

        if sistema == "Windows":
            # Ejemplo: C:\Users\TuUsuario\Documents
            documentos = os.path.join(os.path.expanduser("~"), "Documents")

        elif sistema == "Darwin":
            # macOS → /Users/TuUsuario/Documents
            documentos = os.path.join(os.path.expanduser("~"), "Documents")

        else:
            # Linux u otros sistemas → /home/usuario/Documentos o Documents
            posibles = [
                os.path.join(os.path.expanduser("~"), "Documents"),
                os.path.join(os.path.expanduser("~"), "Documentos")
            ]
            documentos = next((ruta for ruta in posibles if os.path.exists(ruta)), posibles[0])

        return documentos


    def calcular_total_documento_cfdi(self, partidas):
        """
        Total de ticket: calcula por línea y redondea cada componente a 2 d.p. (HALF_UP).
        Reglas:
        - TaxTypeID 10: exento -> total_línea = round(subtotal, 2).
        - TaxTypeID 15: IEPS 8% (sin IVA) -> ieps = subtotal*0.08; total_línea = round(subtotal,2)+round(ieps,2).
        - TaxTypeID 16: IEPS 8% + IVA 16% sobre (subtotal+ieps).
        - TaxTypeID 5 : solo IVA 16% sobre subtotal.
        - TaxTypeID 18/19/20: IEPS cuota por unidad; **iva base = subtotal + ieps_cuota (sin redondear)**,
            luego se redondean IEPS e IVA a 2 d.p. para el total de la línea.

        Devuelve dict con totales y suma final en 'total_doc'.
        """
        from decimal import Decimal, ROUND_HALF_UP, getcontext
        getcontext().prec = 28

        def q2(x):  # redondeo mostrable a 2 d.p.
            return (Decimal(x)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        IVA = Decimal('0.16')
        IEPS_8 = Decimal('0.08')
        IEPS_CUOTA = {18: Decimal('0.8225'), 19: Decimal('1.65'), 20: Decimal('6.23')}

        suma_lineas = Decimal('0')
        suma_sub2   = Decimal('0')
        suma_iva2   = Decimal('0')
        suma_ieps2  = Decimal('0')
        suma_ret2   = Decimal('0')

        for p in partidas:
            qty   = Decimal(str(p.get('cantidad', p.get('Qty', 0))))
            price = Decimal(str(p.get('precio',   p.get('SalePrice', 0))))
            ttid  = int(p.get('TaxTypeID', 0))

            subtotal = qty * price              # alta precisión
            subtotal2 = q2(subtotal)            # mostrado (por línea)
            iva2 = Decimal('0.00')
            ieps2 = Decimal('0.00')
            ret2 = q2(Decimal(str(p.get('retenciones', 0))))

            if ttid == 10:
                # Exento
                pass

            elif ttid == 15:
                # IEPS 8% sin IVA
                ieps = subtotal * IEPS_8
                ieps2 = q2(ieps)

            elif ttid == 16:
                # IEPS 8% + IVA 16% sobre (subtotal + IEPS)
                ieps = subtotal * IEPS_8
                iva  = (subtotal + ieps) * IVA
                ieps2 = q2(ieps)
                iva2  = q2(iva)

            elif ttid == 5:
                # Solo IVA 16% sobre subtotal
                iva = subtotal * IVA
                iva2 = q2(iva)

            elif ttid in (18, 19, 20):
                # IEPS cuota + IVA sobre (subtotal + ieps_cuota)
                cuota = IEPS_CUOTA[ttid]
                ieps_cuota = cuota * qty               # sin recortar para la base
                iva = (subtotal + ieps_cuota) * IVA    # IVA con base precisa
                # Mostrado por línea (2 d.p.)
                ieps2 = q2(ieps_cuota)
                iva2  = q2(iva)

            # Total por línea (todos a 2 d.p.)
            total_linea = subtotal2 + ieps2 + iva2 - ret2

            # Acumular mostrables
            suma_lineas += total_linea
            suma_sub2   += subtotal2
            suma_iva2   += iva2
            suma_ieps2  += ieps2
            suma_ret2   += ret2

        return {
            'subtotal_doc_2d': suma_sub2,
            'iva_doc_2d': suma_iva2,
            'ieps_doc_2d': suma_ieps2,
            'ret_doc_2d': suma_ret2,
            'total_doc': suma_lineas.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
        }

    def truncar_valor_decimal(valor, ndigits=2):
        return Decimal(valor).quantize(Decimal('1.' + '0'*ndigits), rounding=ROUND_DOWN)

    def formatear_valor_cantidad(self, valor):
        valor = 0 if valor == '' else valor
        numero = str(valor)

        numero = float(numero)
        parte_decimal = numero % 1
        numero_en_cadena = str(numero)

        if parte_decimal == 0.0:
            return (str(int(numero)))
        else:
            ubicacion_punto = numero_en_cadena.find('.')
            extencion_cadena = len(numero_en_cadena)

            parte_decimal_cadena = numero_en_cadena[ubicacion_punto:extencion_cadena]

            if len(parte_decimal_cadena) == 2 and parte_decimal_cadena in ['.1','.2','.3','.4','.5','.6','.7','.9']:
                numero_en_cadena = f'{numero_en_cadena[0:ubicacion_punto]}{parte_decimal_cadena}0'
                return (numero_en_cadena)
            else:
                return (numero_en_cadena)

    def es_cero(self, numero):
        try:
            numero = float(numero)
            return numero == 0
        except ValueError:
            return False
        
    def recalcular_valores_tabla_productos(self, partidas):

        # inicializa los valores de los acumulados que seran los valores  de las etiquetas
        acumulados = {}
        acumulado_subtotal = 0
        acumulado_iva = 0
        acumulado_ieps = 0
        acumulado_impuestos = 0
        acumulado_total = 0

        # recibe las partidas que deben ser diccionarios y  busca las columnas correspondientes para realizar los calculos
        for producto in partidas:

            unit_price = Decimal(producto['UnitPrice']) if 'UnitPrice' in producto else Decimal(0)
            precio =  Decimal(producto['Precio']) if 'Precio' in producto else Decimal(0)

            _precio = unit_price + precio

            cost = Decimal(producto['CostPrice']) if 'CostPrice' in producto else Decimal(0)
            costo = Decimal(producto['Costo']) if 'Costo' in producto else Decimal(0)
            _costo = cost + costo

            tipo_impuesto_id = int(producto['TaxTypeID'])
            cantidad = float(producto['Quantity']) if 'Quantity' in producto else float(producto['Cantidad'])

            valor_monetario = _precio if costo == 0 else _costo

            clave_sat = producto['ClaveProdServ']
            clave_unidad = producto['ClaveUnidad']

            #calcula los valores con base en la precio o costo, la cantidad  y el tipo de impuesto
            valores_partida = self.calcular_totales_partida(valor_monetario, cantidad, tipo_impuesto_id, clave_unidad, clave_sat)
            
            subtotal_ = valores_partida['subtotal']
            iva_ = valores_partida['iva']
            ieps_ = valores_partida['ieps']
            impuestos_ = valores_partida['impuestos']
            total_ = valores_partida['total']
            precio_ = valores_partida['precio']
            
            producto['Subtotal'] = subtotal_
            producto['iva'] = iva_
            producto['ieps'] = ieps_
            producto['Impuestos'] = impuestos_
            producto['Total'] = total_
            producto['UnitPrice'] = precio_
            producto['Quantity'] = self.redondear_valor_cantidad_a_decimal(cantidad)
            
            acumulado_subtotal += subtotal_
            acumulado_iva += iva_
            acumulado_ieps += ieps_
            acumulado_impuestos += impuestos_
            acumulado_total += total_

        #actualiza los valores del diccionario acumulados para que teoricamente se afecten segun corresponda si se requiere
        acumulados['subtotal'] = acumulado_subtotal
        acumulados['iva'] = acumulado_iva
        acumulados['ieps'] = acumulado_ieps
        acumulados['impuestos'] = acumulado_impuestos
        acumulados['total'] = acumulado_total
        
        #retorna la tabla de partidas y los valores acumulados para la actualizacion de componentes
        return partidas, acumulados
    
    def convertir_fecha_str_a_datetime(self, fecha_str, formatos_validos=None, valor_por_defecto=None):
        """
        Convierte una cadena de texto que representa una fecha a un objeto datetime.date.
        
        Parámetros:
            fecha_str (str): La fecha en formato de cadena.
            formatos_validos (list): Lista de formatos esperados para la fecha. Si no se especifica, se usa una lista predeterminada.
            valor_por_defecto (datetime.date): Valor por defecto a devolver si la conversión falla.

        Retorna:
            datetime.date: Fecha convertida.

        Lanza:
            ValueError: Si la fecha no coincide con ninguno de los formatos y no se proporciona un valor por defecto.
        """
        if formatos_validos is None:
            formatos_validos = ['%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%d', '%m/%d/%Y', '%d-%m-%y', '%d/%m/%y']  # Orden corregido

        for formato in formatos_validos:
            try:
                fecha = datetime.strptime(fecha_str, formato).date()
                
                # Ajustar el año si se usó un formato con %y
                if formato in ('%d-%m-%y', '%d/%m/%y') and fecha.year < 2000:
                    fecha = fecha.replace(year=fecha.year + 2000)  # Convertir 21 a 2021, 25 a 2025, etc.
                
                return fecha
            except ValueError:
                pass  # Intentar con el siguiente formato

        # Si ningún formato funciona y no hay un valor por defecto, lanzar una excepción
        if valor_por_defecto is not None:
            return valor_por_defecto

        raise ValueError(
            f"La fecha '{fecha_str}' no coincide con ninguno de los formatos esperados: {formatos_validos}"
        )


    def crear_partidas_desde_treeview(self, treeview):

        #esta funcion recibe una tupla con cadenas donde cada cadena es un diccionario y retorna una tupla diccionarios
        def crear_tupla_de_diccionarios(tupla):
            diccionarios = []
            
            for cadena in tupla:
                # Eliminamos las comillas exteriores de la cadena
                cadena_sin_comillas = cadena[1:-1]
                
                # Dividimos la cadena en pares clave-valor
                pares = cadena_sin_comillas.split(", ")
                
                # Creamos un diccionario a partir de los pares clave-valor
                diccionario = {}
                
                for par in pares:
                    clave, valor = par.split(": ")
                    diccionario[clave.strip("'")] = valor.strip("'")
                diccionarios.append(diccionario)

            return tuple(diccionarios)

        partidas = []

        columnas_en_cadenas = treeview['columns']
        columnas = crear_tupla_de_diccionarios(columnas_en_cadenas)
        items = treeview.get_children()

        for item in items:
            datos = {}
            valores = treeview.item(item, 'values')
            
            for i in range(len(columnas)):
                columna = columnas[i]['text'] # Obtenenos el nombre de la columna correspondiente
                valor = valores[i]  # Obtenemos el valor correspondiente
                datos[columna] = valor
            partidas.append(datos)

        return partidas
    
    def agregar_impuestos_productos(self, consulta_productos):
        consulta_procesada = []
        for producto in consulta_productos:
            producto_procesado = self.crear_partida(producto)
            consulta_procesada.append(producto_procesado)
        return consulta_procesada

    def validar_resultados_consulta_sql(self, consulta_sql, nombre_de_consulta):
                
        if not consulta_sql:
            print(message=f'La consulta {nombre_de_consulta} no devolvió ningun resultado.')
            
        return False if not consulta_sql else True
    
    def buscar_campo_en_consulta(self, consulta, nombre_columna_numero, numero_de_fila, columna):
        valor = ''

        for fila in consulta:
            if fila[nombre_columna_numero] == numero_de_fila:
                valor = fila[columna]
                break
        return valor
    
    def actualizar_campo_en_consulta(self,consulta, numero_de_fila, nombre_columna_numero, columna_actualizar, valor_a_actualizar):
        for fila in consulta:
            if fila[nombre_columna_numero] == numero_de_fila:
                fila[columna_actualizar] = valor_a_actualizar
                break
    
    def eliminar_fila_consulta(self, consulta, nombre_columna_numero, numero_de_fila):
        
        for index, fila in enumerate(consulta):

            if fila[nombre_columna_numero] == numero_de_fila:
                consulta.pop(index)
                break

    
    def limitar_caracteres(self,texto, max_caracteres):
        if len(texto) > max_caracteres:
            texto = texto[:max_caracteres] + "..."
        return texto

    def obtener_numero_filas_treeview(self,treeview):
        filas = treeview.get_children()
        numero_filas = len(filas)
        return numero_filas
    
    def convertir_valor_a_decimal_truncado(self, number):
        decimal_number = Decimal(str(number))
        return decimal_number.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    
    def convertir_valor_a_decimal(self, valor):
        """
        Convierte el valor recibido a Decimal sin redondear.
        """
        if valor is None:
            return Decimal('0')
        return Decimal(str(valor))
    
    def redondear_valor_decimal(self, valor, ndigits=2):
        return Decimal(valor).quantize(Decimal('1.' + '0'*ndigits), rounding=ROUND_HALF_UP)

    def redondear_valor_cantidad_a_decimal(self, valor):
        
        if not isinstance(valor, str):
            valor = str(valor)
             # Eliminar ceros innecesarios
            if '.' in valor:
                valor = valor.rstrip('0').rstrip('.')
        
        valor = self.formatear_valor_cantidad(valor)
        valor = self.convertir_valor_a_decimal_truncado(valor)
        
        return valor

    def comparar_diccionarios(self, dic1, dic2):
        
        if len(dic1) != len(dic2):  # Comprobar si tienen la misma cantidad de claves
            return False
        
        for clave in dic1:
            if clave not in dic2 or dic1[clave] != dic2[clave]:  # Comprobar si las claves y valores son iguales
                return False
        
        return True

    def validar_correo_electronico(self, correo):
        # Expresión regular para validar el formato del correo electrónico
        patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

        # Validar el formato del correo electrónico utilizando la expresión regular
        if re.match(patron, correo):
            return True
        else:
            return False


    def resolver_icono(self,nombre: str | None) -> str:
        """
        Recibe el nombre del icono (guardado en BD) y devuelve el emoji correspondiente.
        Si no encuentra coincidencia, devuelve un icono genérico.
        """

        iconos = {
            "pedidos": "📦",
            "ventas": "💰",
            "compras": "🛒",
            "cmi": "📈",
            "kpis": "📊",
            "reportes": "📑",
            "clientes": "👥",
            "inventario": "🏷️",
            "produccion": "🏭",
            "logistica": "🚚",
            "gastos": "🧾",
            "cobros": "💳",
            "finanzas": "💵",
            "manual": "⌨️"
        }

        if not nombre:
            return "📊"

        s = str(nombre).strip().lower()

        # valores corruptos típicos de unicode mal guardado
        if s in {"??", "?", "�", ""}:
            return "📊"

        s = s.replace(" ", "_")

        return iconos.get(s, "📊")

    def normalizar_cadena_correos(self, cadena_correos):
        """
        Devuelve una cadena limpia 'a@x.com,b@y.com' o '' si no hay correos válidos.
        """
        if not cadena_correos:
            return ''

        cadena_procesada = self.procesar_cadena_correos(str(cadena_correos))
        if not cadena_procesada:
            return ''

        # Validación final: todos válidos
        for correo in cadena_procesada.split(','):
            if not self.validar_correo_electronico(correo):
                return ''

        return cadena_procesada

    def validar_cadena_correos(self, cadena_correos):

        cadena_procesada = self.procesar_cadena_correos(cadena_correos)
        lista_correos = cadena_procesada.split(',')

        for correo in lista_correos:
            if not self.validar_correo_electronico(correo):
                return False

        return True

    def procesar_cadena_correos(self, cadena_correos):
        # Reemplazar punto y coma por coma y dividir
        cadena_correos = cadena_correos.replace(';', ',').rstrip(',') 
        lista_correos = cadena_correos.split(',')

        nueva_lista_correos = []

        for correo in lista_correos:
            correo = self.eliminar_espacios_en_blanco(correo).strip()
            if correo and self.validar_correo_electronico(correo):
                nueva_lista_correos.append(correo.lower())

        # Eliminar duplicados preservando orden
        lista_sin_correos_repetidos = list(dict.fromkeys(nueva_lista_correos))

        # Unir sin agregar coma final
        nueva_cadena_correos = ",".join(lista_sin_correos_repetidos)
        return nueva_cadena_correos
    
    def eliminar_espacios_en_blanco(self, cadena):
        cadena_sin_espacios = re.sub(r"\s+", "", cadena)
        return cadena_sin_espacios

    def es_nombre_de_persona(self,cadena):
        # Expresión regular para verificar si la cadena contiene solo letras, espacios y apóstrofos sin números
        patron = r"^[a-zA-Z\s']+$"  # Acepta letras mayúsculas y minúsculas, espacios en blanco y apóstrofos
        
        # Verificar si la cadena cumple con el patrón
        if re.match(patron, cadena):
            palabras = cadena.split()  # Dividir la cadena en palabras separadas por espacios
            if len(palabras) >= 3:
                # Verificar que ninguna palabra contenga números
                for palabra in palabras:
                    if not re.match(r"^[a-zA-Z']+$", palabra):
                        return False

                return True
        else:
            return False


    def es_numero_de_telefono(self, cadena):

        # Definimos el patrón de expresión regular para la validación
        patron = r'^\d{3}-?\d{2}-?\d{2}-?\d{3}$'
        
        # Utilizamos re.match para verificar si la cadena cumple con el patrón
        if re.match(patron, cadena):
            return True
        else:
            return False
        
    def formatear_numero_telefono(self, cadena):
        # Eliminamos todos los guiones de la cadena original
        cadena_sin_guiones = cadena.replace("-", "")

        # Formateamos la cadena con el formato deseado (XXX-XX-XX-XXX)
        cadena_formateada = "-".join([
            cadena_sin_guiones[:3],
            cadena_sin_guiones[3:5],
            cadena_sin_guiones[5:7],
            cadena_sin_guiones[7:]
        ])

        return cadena_formateada
    
    def formatear_texto(self, texto):
        # Permitir solo un espacio entre palabras y eliminar espacios en blanco adicionales
        texto = re.sub(r'\s{2,}', ' ', texto.strip())

        # Convertir en mayúsculas
        texto = texto.upper()

        # Eliminar caracteres no deseados, excepto espacios, utilizando una expresión regular
        texto = re.sub(r'[^A-Z0-9,()\u0027áéíóúÁÉÍÓÚ#-@ ]', '', texto)

        # Trunca el texto para evitar temas relacionados a mala insercion en la base de datos
        texto_truncado = self.limitar_caracteres(texto, 250)
        
        return texto_truncado
    
    def es_rfc(self,rfc):
        if not rfc:
            return False
        # Patrón para RFC de persona física
        patron_rfc_persona_fisica = r'^[A-Z]{4}\d{6}[A-Z0-9]{3}$'

        # Patrón para RFC de persona moral
        patron_rfc_persona_moral = r'^[A-Z]{3}\d{6}[A-Z0-9]{3}$'

        # Verificar si cumple con el patrón de RFC de persona física o persona moral
        if re.match(patron_rfc_persona_fisica, rfc) or re.match(patron_rfc_persona_moral, rfc):
            return True

        return False
    
    def es_cif(self,cif):
        if not cif:
            return False
        
        patron = r'^\d+$'
        return True if re.match(patron,cif) else False
    
    def es_codigo_postal(self, zip_code):
        if not isinstance(zip_code, str) or not zip_code.isdigit():
            return False  # No es una cadena de dígitos
            
        zip_code_int = int(zip_code)
        if len(zip_code) != 5 or zip_code_int < 1000 or zip_code_int > 99998:
            return False  # No tiene 5 dígitos o está fuera del rango
            
        return True  # Es un código postal válido
    
    def tipo_rfc(self,rfc):
        # Verificar si es un RFC genérico
        if rfc == "XAXX010101000":
            return 0

        # Verificar si es un RFC de persona física
        elif len(rfc) == 13 and rfc[0:4].isalpha() and rfc[4:10].isdigit():
            return 1

        # Verificar si es un RFC de persona moral
        elif len(rfc) == 12 and rfc[0:3].isalpha() and rfc[3:9].isdigit():
            return 2

        # En caso de no cumplir con ninguna condición
        return -1  # Opcional: podrías lanzar una excepción o retornar otro valor para casos no válidos
    
    
    def adjustar_texto_a_etiqueta(self, label, text):
        # Obtener el tamaño actual de la etiqueta

        label_width = label.winfo_reqwidth()
        label_height = label.winfo_reqheight()

        # Inicializar el tamaño máximo de fuente
        max_font_size = 1

        # Bucle para encontrar el tamaño de fuente más grande que cabe en la etiqueta
        while True:
            font = Font(family="Consolas", size=max_font_size, weight="bold")
            text_width = font.measure(text)
            text_height = font.metrics("linespace")

            # Si el texto es más pequeño que la etiqueta, aumentar el tamaño de la fuente
            if text_width <= label_width and text_height <= label_height:
                max_font_size += 1
            else:
                break

        # Establecer el tamaño de la fuente en la etiqueta
        label.config(text=text, font=("Consolas", max_font_size, 'bold'))
    

        
    def sumar_valores_columna_treeview(self, treeview, columnas):
        total_suma = 0

        for fila in treeview.get_children():
            valor_fila = 0
            for columna in columnas:
                valor_celda = treeview.item(fila, 'values')[columna]
                try:
                    if valor_celda.find('$') != -1:
                        valor = self.convertir_moneda_a_decimal(valor_celda)
                    else:
                        valor = self.redondear_valor_cantidad_a_decimal(valor_celda)
                    valor_fila += valor
                except ValueError:
                    # Manejar el caso en que el valor no sea un número
                    pass
            
            total_suma += valor_fila

        return total_suma

    def insertar_totales_treeview(self, treeview, columnas_con_sumatorias):
        # columnas_con_sumatorias = {idx_columna:tipo_operacion} --> {0:'suma_moneda'}
        columnas_treeviw = treeview['columns']
        valores_fila_treeview = []
        for i in range(len(columnas_treeviw)):
            valores_fila_treeview.append('')

        for idx, tipo_operacion in columnas_con_sumatorias.items():
            if tipo_operacion == 'suma' or 'suma_moneda':
                total_columna = self.sumar_valores_columna_treeview(treeview, [idx])

                if tipo_operacion == 'suma_moneda':
                    total_columna = self.convertir_decimal_a_moneda(total_columna)
        
            valores_fila_treeview[idx] = total_columna

        treeview.insert("", tk.END, values= valores_fila_treeview)

        """
        ultima_fila = treeview.get_children()[-1]
        self.colorear_fila_seleccionada_treeview(treeview, ultima_fila, 'danger')
        """
    def convertir_hora_str(self, hora_str):
        return datetime.strptime(hora_str, "%H:%M").time()

    def hora_actual(self):
        ahora = datetime.now()
        hora_actual_str = f'{ahora.hour:02}:{ahora.minute:02}'
        return datetime.strptime(hora_actual_str, "%H:%M").time()
    
    def calcular_diferencia_minutos(self, hora1, hora2):
    # Convertir objetos time a objetos datetime en una fecha ficticia
        fecha_ficticia = datetime(2000, 1, 1)  # Fecha arbitraria
        t1 = datetime.combine(fecha_ficticia, hora1)
        t2 = datetime.combine(fecha_ficticia, hora2)

        # Calcular la diferencia
        diferencia = (t1 - t2).total_seconds() / 60  # Mantener el signo
        return diferencia

    def minutos_faltantes_hora(self, hora):
        hora_texto = f'{hora}:00'
        
        # Obtener la hora actual
        hora_actual = datetime.now().time()
        
        # Definir la hora objetivo 
        hora_objetivo = datetime.strptime(hora_texto, "%H:%M").time()
        
        # Crear objetos de tiempo para la hora actual y la hora objetivo
        tiempo_actual = timedelta(hours=hora_actual.hour, minutes=hora_actual.minute, seconds=hora_actual.second)
        tiempo_objetivo = timedelta(hours=hora_objetivo.hour, minutes=hora_objetivo.minute, seconds=hora_objetivo.second)
        
        # Calcular la diferencia en minutos
        diferencia_en_minutos = int((tiempo_objetivo - tiempo_actual).total_seconds() / 60)
        
        return diferencia_en_minutos

    def horario_cierre_cayal(self):
        hoy = datetime.today()
        dia = hoy.weekday() # 0 lunes, 6 domingo 
        
        # condiciona la ejecucion de este script a  la horas mas cercanas al cierre del negocio
        return True if dia == 6 and self.minutos_faltantes_hora(14) <= 5 or dia != 6 and self.minutos_faltantes_hora(21) <= 5 else False
    
    def capitalizar_cada_palabra(self, cadena):

        preposiciones_espanol = ["a", "ante", "bajo", "cabe", "con", "contra", "de", "desde", "durante", "en", "entre", "hacia",
                                "hasta", "mediante", "para", "por", "según", "sin", "sobre","tras", "su"]


        palabras = cadena.split()  # Dividir la cadena en palabras
        palabras_capitalizadas = [palabra.capitalize() for palabra in palabras if palabra not in preposiciones_espanol]
        # Capitalizar cada palabra y agregarla a una lista

        # Unir las palabras capitalizadas en una cadena nuevamente
        cadena_capitalizada = ' '.join(palabras_capitalizadas)
        
        return cadena_capitalizada
    
    def es_numero_entero(self, valor):
        try:
            # Si el valor es un número decimal, convertirlo a Decimal
            if isinstance(valor, Decimal):
                return valor == valor.to_integral_value()

            # Convertir a Decimal para manejar números decimales y cadenas
            num = Decimal(valor)
            # Verificar si el número es entero
            return num == num.to_integral_value()
        except (ValueError, InvalidOperation):
            # Si no se puede convertir a número, no es un entero
            return False
        
    def redondear_numero_a_entero(self, numero):
        numero_cadena = str(numero)
        numero_decimal = self.convertir_valor_a_decimal(numero_cadena)
        return round(numero_decimal)


    def diccionarios_a_tuplas(self, lista_diccionarios):
        """
        Convierte una lista de diccionarios en una lista de tuplas, donde cada tupla
        contiene los valores de los diccionarios en el orden en que aparecen.

        :param lista_diccionarios: Lista de diccionarios a convertir.
        :return: Lista de tuplas con los valores de los diccionarios.
        """
        if not isinstance(lista_diccionarios, list):
            return ()
        return [tuple(diccionario.values()) for diccionario in lista_diccionarios]


    def abreviatura_unidad_producto(self, unidad):
        equivalencias = {
            'PIEZA': 'Pz',
            'KILO': 'Kg',
            'LITRO': 'Lt',
            'PAQUETE':'Pq'
        }
        
        return equivalencias.get(unidad, unidad)
    
    def equivalencias_productos_especiales(self, product_id):

        productos_especiales = {
            1162: ('Rj', 15),  #Huevo media reja
            1165: ('Cj', 360), #Huevo caja
            1166: ('Rj', 30), #Huevo reja
            200 : ('Cj', 25),
            246 : ('Cj', 25),
            247 : ('Cj', 25),
            248 : ('Cj', 25),
            249 : ('Cj', 25),
            476 : ('Cj', 25),
            500 : ('Cj', 25),
            501 : ('Cj', 25),
            502 : ('Cj', 25),
            503 : ('Cj', 25),
            504 : ('Cj', 25),
            505 : ('Cj', 25),
            506 : ('Cj', 25),
            507 : ('Cj', 25),
            508 : ('Cj', 25),
            851 : ('Cj', 25),
            1180 : ('Cj', 10),
            1266 : ('Cj', 25),
            1267 : ('Cj', 25),
            1313 : ('Cj', 15),
            3002 : ('Cj', 25),
            3003 : ('Cj', 25),
            4047 : ('Cj', 25),
            4356 : ('Cj', 25),
            4686 : ('Cj', 25),
            5617 : ('Cj', 25),
            5628 : ('Cj', 25),
            5652 : ('Cj', 25),
            4232 : ('Cj', 25),
            4356 : ('Cj', 25),
            1053:  ('Cb', 18)


        }

        return productos_especiales.get(product_id, False)
    
    def crear_partida(self, info_producto, cantidad=None, tipo = None):
        precio = info_producto.get('SalePrice',0) if not tipo else info_producto.get('CostPrice',0)
        precio = info_producto.get('UnitPrice', 0) if not tipo and precio == 0 else precio

        cantidad = info_producto.get('Quantity', 1) if not cantidad else cantidad

        tipo_impuesto_id = info_producto.get('TaxTypeID',10)
        clave_unidad = info_producto.get('ClaveUnidad','H87')
        clave_sat = info_producto.get('ClaveProdServ')

        valores_calculados = self.calcular_totales_partida(precio, cantidad, tipo_impuesto_id, clave_unidad, clave_sat)
        
        info_producto.update(valores_calculados)
        equivalencia = info_producto.get('Equivalencia', 0)
        equivalencia = self.convertir_valor_a_decimal(equivalencia)
        
        info_producto['cantidad_piezas'] = cantidad / equivalencia if equivalencia > 0 else cantidad
        info_producto['CayalPiece'] = (
            info_producto['CayalPiece']
            if info_producto.get('CayalPiece', 0) > 0
            else (cantidad / equivalencia if equivalencia > 0 else cantidad)
        )    
        return info_producto
    
    def ofuscar_texto(self, texto: str, clave: str = "key") -> str:
        """Ofusca un texto usando XOR con una clave."""
        return "".join(chr(ord(c) ^ ord(clave[i % len(clave)])) for i, c in enumerate(texto))

    def desofuscar_texto(self, texto_ofuscado: str, clave: str = "key") -> str:
        """Desofusca el texto (XOR es reversible con la misma clave)."""
        return "".join(chr(ord(c) ^ ord(clave[i % len(clave)])) for i, c in enumerate(texto_ofuscado))
    
    from decimal import Decimal, ROUND_DOWN

    def cantidad_con_letra(self, numero):
        """
        Convierte un número (Decimal, str, int o float) a letra en español
        con el formato: '... PESOS xx/100 M.N.' similar a FNCANTIDADCONLETRA.
        """
        # Normaliza a 2 decimales como en DECIMAL(18,2)
        num = Decimal(str(numero)).quantize(Decimal('0.01'))
        # Parte entera y fracción (00-99)
        lnEntero = int(num.to_integral_value(rounding=ROUND_DOWN))
        lnFraccion = int((num - Decimal(lnEntero)) * 100)

        lcRetorno = ''
        lnTerna = 1  # 1: unidades, 2: miles, 3: millones, 4: mil millones...

        # Tablas "hardcodeadas" como en el T-SQL (en mayúsculas)
        def unidades_txt(u):
            return (
                '' if u == 0 else
                'UN ' if u == 1 else
                'DOS ' if u == 2 else
                'TRES ' if u == 3 else
                'CUATRO ' if u == 4 else
                'CINCO ' if u == 5 else
                'SEIS ' if u == 6 else
                'SIETE ' if u == 7 else
                'OCHO ' if u == 8 else
                'NUEVE '
            )

        def decenas_txt(d, u, cadena_actual):
            if d == 0:
                return cadena_actual
            if d == 1:
                return (
                    'DIEZ ' if u == 0 else
                    'ONCE ' if u == 1 else
                    'DOCE ' if u == 2 else
                    'TRECE ' if u == 3 else
                    'CATORCE ' if u == 4 else
                    'QUINCE ' if u == 5 else
                    'DIECISEIS ' if u == 6 else
                    'DIECISIETE ' if u == 7 else
                    'DIECIOCHO ' if u == 8 else
                    'DIECINUEVE '
                )
            if d == 2:
                return 'VEINTE ' if u == 0 else 'VEINTI' + cadena_actual
            if d == 3:
                return 'TREINTA ' if u == 0 else 'TREINTA Y ' + cadena_actual
            if d == 4:
                return 'CUARENTA' if u == 0 else 'CUARENTA Y ' + cadena_actual
            if d == 5:
                return 'CINCUENTA ' if u == 0 else 'CINCUENTA Y ' + cadena_actual
            if d == 6:
                return 'SESENTA ' if u == 0 else 'SESENTA Y ' + cadena_actual
            if d == 7:
                return 'SETENTA ' if u == 0 else 'SETENTA Y ' + cadena_actual
            if d == 8:
                return 'OCHENTA ' if u == 0 else 'OCHENTA Y ' + cadena_actual
            if d == 9:
                return 'NOVENTA ' if u == 0 else 'NOVENTA Y ' + cadena_actual
            return cadena_actual

        def centenas_txt(c, d, u, cadena_actual):
            if c == 0:
                return cadena_actual
            if c == 1 and (d > 0 or u > 0):
                return 'CIENTO ' + cadena_actual
            if c == 1 and d == 0 and u == 0:
                return 'CIEN ' + cadena_actual
            if c == 2:
                return 'DOSCIENTOS ' + cadena_actual
            if c == 3:
                return 'TRESCIENTOS ' + cadena_actual
            if c == 4:
                return 'CUATROCIENTOS ' + cadena_actual
            if c == 5:
                return 'QUINIENTOS ' + cadena_actual
            if c == 6:
                return 'SEISCIENTOS ' + cadena_actual
            if c == 7:
                return 'SETECIENTOS ' + cadena_actual
            if c == 8:
                return 'OCHOCIENTOS ' + cadena_actual
            if c == 9:
                return 'NOVECIENTOS ' + cadena_actual
            return cadena_actual

        def terna_txt(terna_idx, cadena_actual):
            if terna_idx == 1:
                return cadena_actual
            if terna_idx == 2:
                return cadena_actual + 'MIL '
            if terna_idx == 3:
                return cadena_actual + 'MILLONES '
            if terna_idx == 4:
                return cadena_actual + 'MIL '
            return ''

        # Procesa ternas (cientos-decenas-unidades) como en el WHILE del SQL
        while lnEntero > 0:
            lcCadena = ''

            lnUnidades = lnEntero % 10
            lnEntero //= 10
            lnDecenas = lnEntero % 10
            lnEntero //= 10
            lnCentenas = lnEntero % 10
            lnEntero //= 10

            # Unidades
            lcCadena = unidades_txt(lnUnidades)

            # Decenas (usa la cadena de unidades como base)
            lcCadena = decenas_txt(lnDecenas, lnUnidades, lcCadena)

            # Centenas
            lcCadena = centenas_txt(lnCentenas, lnDecenas, lnUnidades, lcCadena)

            # Sufijo por terna (unidades, miles, millones, mil millones...)
            lcCadena = terna_txt(lnTerna, lcCadena)

            # Acumula de izquierda a derecha
            lcRetorno = lcCadena + lcRetorno
            lnTerna += 1

        if lnTerna == 1:  # significa que el while no corrió (número 0)
            lcRetorno = 'CERO'

        # Fracción a dos dígitos, con ceros a la izquierda
        sFraccion = f"{lnFraccion:02d}"
        return f"{lcRetorno.strip()} PESOS {sFraccion}/100 M.N."

    def validar_codigo_barras(self, codigo_barras):
        if codigo_barras[0] == '2' and len(codigo_barras) > 12:
            # Extraer clave del producto
            clave = codigo_barras[1:7]
            
            # Procesar la cantidad
            p1 = codigo_barras[7:10]
            p1 = float(p1) / 10
            p1 = str(p1)
            
            p2 = codigo_barras[10:13]
            
            # Asegurarse de que el formato de cantidad es correcto
            if p1 == '0' or '.' not in p1:
                p2 = '0{0}'.format(p2)
            
            if '.' not in p1:
                cantidad = '{0}.{1}'.format(p1, p2)
            else:
                cantidad = '{0}{1}'.format(p1, p2)
            
            # Limitar la cantidad a tres decimales
            punto = cantidad.index('.')
            cantidad = cantidad[:punto + 4]
            
            # Convertir la cantidad a float
            cantidad = float(cantidad)

            return {'clave':clave, 'cantidad':cantidad}
        
        return {'clave':codigo_barras, 'cantidad':1}
    

    def determinar_color_fila_respecto_entrega_pedido(self, valores_fila, ahora, valores_tiempo=None, panel_produccion = None):

        """
        Determina el código de color para un pedido, según su estado, prioridad y tiempo de entrega.

        Parámetros:
            valores_fila (dict): Datos del pedido.
            ahora (datetime): Momento actual.
            valores_tiempo (dict|None): Diccionario con valores de referencia de tiempo.
                                        Ejemplo: {"min_rojo": 15, "min_naranja": 30}

        Devuelve:
            int: Código de color según la lógica definida.
        """

        # Valores por defecto si no se pasa valores_tiempo
        min_rojo = 15
        min_naranja = 30
        if valores_tiempo:
            min_rojo = valores_tiempo.get("min_rojo", min_rojo)
            min_naranja = valores_tiempo.get("min_naranja", min_naranja)

        # Obtener valores del pedido
        priority_id = valores_fila.get('PriorityID', 1)
        cancelled = valores_fila.get('Cancelled', 0)
        fecha_entrega_str = valores_fila.get('FechaEntrega', None)
        hora_entrega_str = valores_fila.get('HoraEntrega', None)
        status_id = valores_fila.get('StatusID', 0)
        order_delivery_type_id = valores_fila.get('OrderDeliveryTypeID', 1)
        payment_confirmed_id = valores_fila.get('PaymentConfirmedID', 1)

        
        if status_id == 10:
            return 3
        
        # Casos sin fecha/hora o sin status válido
        if status_id == 0 or not fecha_entrega_str or not hora_entrega_str:
            return 1  # Verde por defecto
        
        if cancelled == 1:
            return 3  # Rojo (cancelado)
        # Estados especiales que saltan la validación de tiempo
        if status_id in (9, 13, 14, 15):
            return 7  # Azul claro → En ruta, entregado, cartera
        if payment_confirmed_id == 2 and not panel_produccion:  # Transferencia no confirmada o pago en tienda
            return 5  # Morado
        if payment_confirmed_id == 3 and not panel_produccion:
            return 6  # Verde claro (transferencia confirmada)
        if priority_id == 2:
            return 3  # Rojo (urgente)
        if order_delivery_type_id == 2 or status_id == 13:
            return 4  # Azul (tipo viene o entregado)
        

        # Convertir fecha y hora
        try:
            fecha_entrega = self.convertir_fecha_str_a_datetime(fecha_entrega_str)
            hora_entrega = datetime.strptime(hora_entrega_str, "%H:%M").time()
        except ValueError:
            return 1  # Verde si hay error de formato

        fecha_hora_entrega = datetime.combine(fecha_entrega, hora_entrega)

        # Si la entrega es otro día hacia adelante
        if fecha_entrega > ahora.date():
            return 1  # Verde

        # Calcular minutos restantes para la entrega
        tiempo_restante = (fecha_hora_entrega - ahora).total_seconds() / 60

        # Lógica de puntualidad usando valores_tiempo si están definidos
        if tiempo_restante <= min_rojo and status_id not in (9, 13):
            return 3  # Rojo
        if tiempo_restante <= min_rojo and status_id == 9:
            return 4  # Azul
        if min_rojo < tiempo_restante < min_naranja:
            return 2  # Naranja
        if tiempo_restante >= min_naranja:
            return 1  # Verde

        return 1  # Verde por defecto

    def crear_columnas_a_partir_de_consulta(
        self,
        consulta,
        *,
        muestra_max=300,         # cuántas filas muestrear para calcular anchos (performance)
        px_por_char=8,           # aproximación para fuente estándar Tk
        padding_px=24,           # padding extra por celda/columna
        min_px=80,               # ancho mínimo
        max_px=360,              # ancho máximo “normal”
        max_px_largo=520,        # ancho máximo para columnas largas (ej. Comments)
        columnas_largas=('Comments', 'BusinessEntityName', 'ClienteReferencia')
    ):
        """
        Genera metadatos de columnas para Tableview a partir de una lista de dicts.
        - Calcula el ancho estimando el largo del contenido (muestra de filas + encabezado).
        - Alinea por tipo (nums derecha, fechas centro).
        - Aplica mínimos/máximos y trata algunas columnas como ‘largas’.
        """
        if not consulta:
            return []

        # Orden de columnas: el del primer registro
        primer = consulta[0] or {}
        keys = list(primer.keys())
        if not keys:
            return []

        # Tomar muestra (performance)
        sample = consulta[:muestra_max]

        def es_numero(v):
            try:
                # Considera ints, floats y Decimals
                float(v) if not isinstance(v, (int, float)) else v
                return isinstance(v, (int, float)) or (isinstance(v, str) and v.strip().replace(',', '').replace('.', '', 1).lstrip('-').isdigit())
            except Exception:
                return False

        def es_bool(v):
            return isinstance(v, bool)

        def es_fecha_texto(s):
            # detección ligera para yyyy-mm-dd, dd/mm/yyyy, yyyy mm, hh:mm, etc.
            if not isinstance(s, str):
                return False
            s_ = s.strip()
            if len(s_) < 4:
                return False
            separators = ('-', '/', ' ')
            return any(sep in s_ for sep in separators) and any(ch.isdigit() for ch in s_)

        def tipo_columna(key):
            # mira la muestra para inferir el tipo dominante
            nums = bools = fechas = 0
            for row in sample:
                v = row.get(key)
                if v is None or v == '':
                    continue
                if es_bool(v):
                    bools += 1
                elif es_numero(v):
                    nums += 1
                elif isinstance(v, (bytes, bytearray)):
                    # improbable en UI, trátalo como texto
                    pass
                else:
                    if es_fecha_texto(v):
                        fechas += 1
            # heurística: el más frecuente gana
            if nums >= bools and nums >= fechas:
                return 'number'
            if bools >= nums and bools >= fechas:
                return 'bool'
            if fechas >= nums and fechas >= bools:
                return 'date'
            return 'text'

        def longitud_str(v):
            if v is None:
                return 0
            s = str(v)
            # si es número grande, simula formato con separadores (visualmente ocupa más)
            if es_numero(v):
                try:
                    n = float(str(v).replace(',', ''))
                    # representar con miles si procede
                    s = f"{n:,.2f}" if (abs(n) >= 1000 or (n != int(n))) else f"{int(n):,}"
                except Exception:
                    pass
            return len(s)

        columnas = []
        for i, key in enumerate(keys):
            # 1) tipo y alineación
            t = tipo_columna(key)
            if t == 'number':
                anchor = 'e'      # east/right
            elif t == 'bool':
                anchor = 'center'
            elif t == 'date':
                anchor = 'center'
            else:
                anchor = 'w'      # west/left

            # 2) calcular longitud máxima (contenido + encabezado)
            max_len = len(str(key))  # considerar el header
            for row in sample:
                max_len = max(max_len, longitud_str(row.get(key)))

            # 3) mapear a píxeles
            ancho_base = max_len * px_por_char + padding_px

            # 4) límites y tratamiento especial
            es_larga = key in columnas_largas
            limite_max = max_px_largo if es_larga else max_px
            width_px = max(min_px, min(ancho_base, limite_max))

            # 5) stretch: permite que la última o columnas largas se expandan
            stretch = True if (es_larga or i == len(keys) - 1) else False

            # 6) construir definición (Tableview de ttkbootstrap soporta estos campos)
            columnas.append({
                "text": key,
                "stretch": stretch,
                "width": int(width_px),
                "anchor": anchor
            })

        return columnas