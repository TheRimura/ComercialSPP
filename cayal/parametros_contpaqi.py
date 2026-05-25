import sys

class ParametrosContpaqi:
    def __init__(self):
        if len(sys.argv) > 1:
            argumento = sys.argv[1]

            try:
                parametros = eval(argumento)  # Evalúa la cadena como código Python
                if not isinstance(parametros, dict):
                    parametros = {}  # Si no es un diccionario válido, se asigna un diccionario vacío
            except (SyntaxError, TypeError, NameError):
                parametros = {}  # Si ocurre alguna excepción al evaluar la cadena, se asigna un diccionario vacío
        else:
            parametros = {}  # Si no se proporciona ningún argumento, se asigna un diccionario vacío

        self._cadena_conexion_prueba = r'Provider=SQLNCLI11;Password=compac;TrustServerCertificate=Yes;PersistSecurityInfo=False;UserID=sa;InitialCatalog=Prueba_CC;DataSource=CCAYAL\COMPAC'
        self._cadena_conexion = parametros.get('cadena_conexion', self.cadena_conexion_prueba)
        self._id_usuario = parametros.get('id_usuario', 0)
        self._nombre_usuario = parametros.get('nombre_usuario', '')
        self._id_grupo_usuario = parametros.get('id_grupo_usuario', 0)
        self._id_modulo = parametros.get('id_modulo', 0)
        self._id_principal = parametros.get('id_principal', 0)
        self._id_seleccionados = parametros.get('id_seleccionados', [])
        self._base_de_datos = parametros.get('base_de_datos', None)
        self._fecha = parametros.get('fecha', '')
        self._fecha_inicial = parametros.get('fecha_inicial', '')
        self._fecha_final = parametros.get('fecha_final', '')
        self._plantilla = parametros.get('plantilla', None)
        self._archivo = parametros.get('archivo', None)
        self._uuid = parametros.get('uuid', None)
        self._impresora = parametros.get('impresora', None)
        self._version_paquete = parametros.get('version_paquete', None)

    @property
    def fecha_inicial(self):
        return self._fecha_inicial

    @fecha_inicial.setter
    def fecha_inicial(self, value):
        self._fecha_inicial = value

    @property
    def version_paquete(self):
        return self._version_paquete

    @version_paquete.setter
    def version_paquete(self, value):
        self._version_paquete = value

    @property
    def fecha_final(self):
        return self._fecha_final

    @fecha_final.setter
    def fecha_final(self, value):
        self._fecha_final = value

    @property
    def impresora(self):
        return self._impresora
    
    @impresora.setter
    def impresora(self, value):
        self._impresora = value

    @property
    def uuid(self):
        return self._uuid
    
    @uuid.setter
    def uuid(self, value):
        self._uuid = value

    @property
    def nombre_usuario(self):
        return self._nombre_usuario
    
    @nombre_usuario.setter
    def nombre_usuario(self, value):
        self._nombre_usuario = value

    @property
    def id_grupo_usuario(self):
        return self._id_grupo_usuario
    
    @id_grupo_usuario.setter
    def id_grupo_usuario(self, value):
        self._id_grupo_usuario = value

    @property
    def plantilla(self):
        return self._plantilla

    @plantilla.setter
    def plantilla(self, value):
        self._plantilla = value

    @property
    def archivo(self):
        return self._archivo

    @archivo.setter
    def archivo(self, value):
        self._archivo = value

    @property
    def fecha(self):
        return self._fecha

    @fecha.setter
    def fecha(self, value):
        self._fecha = value

    @property
    def cadena_conexion(self):
        return self._cadena_conexion

    @cadena_conexion.setter
    def cadena_conexion(self, value):
        self._cadena_conexion = value

    @property
    def id_usuario(self):
        return self._id_usuario

    @id_usuario.setter
    def id_usuario(self, value):
        self._id_usuario = value

    @property
    def id_modulo(self):
        return self._id_modulo

    @id_modulo.setter
    def id_modulo(self, value):
        self._id_modulo = value

    @property
    def id_principal(self):
        return self._id_principal

    @id_principal.setter
    def id_principal(self, value):
        self._id_principal = value

    @property
    def id_seleccionados(self):
        return self._id_seleccionados

    @id_seleccionados.setter
    def id_seleccionados(self, value):
        self._id_seleccionados = value

    @property
    def base_de_datos(self):
        return self._base_de_datos
    
    @base_de_datos.setter
    def base_de_datos(self, value):
        self._base_de_datos = value
        self._cadena_conexion = self._cadena_conexion.replace('Prueba_CC', value)

    @property
    def cadena_conexion_prueba(self):
        return self._cadena_conexion_prueba

    @cadena_conexion_prueba.setter
    def cadena_conexion_prueba(self, value):
        self._cadena_conexion_prueba = value
   