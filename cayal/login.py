import tkinter as tk

import bcrypt

from .datos import BaseDatos
from .util import Utilerias
from .ventanas import Ventanas


class Login:
    def __init__(self, master, parametros, acceso_validado = None, grupos_validos = [], base_de_datos = None,usar_local_db=False):
        self._master = master
        self.__parametros = parametros
        self.acceso_validado = acceso_validado

        self._base_de_datos = BaseDatos(usar_localdb=usar_local_db,base_de_datos=base_de_datos)
        self._utilerias = Utilerias()
        self._ventanas = Ventanas(self._master)

        self.__intentos_autenticacion = 0
        self.__validando_acceso = False
        self.__notificar_actualizar_credenciales = True
        self.__primera_notificacion = True
        self.__validando_passwords = 0
        self.__grupos_validos = grupos_validos

        self._crear_frames()
        self._crear_componentes()
        self._cargar_eventos()
        self._rellenar_tabla_empleados()

        self._ventanas.configurar_ventana_ttkbootstrap('Acceso')
        self._ventanas.enfocar_componente('tbx_usuario')

    def _crear_frames(self):
        frames = {
            'frame_principal': ('master', None,
                                {'row': 0, 'column': 0, 'sticky': tk.W}),

            'frame_componentes': ('frame_principal', 'Credenciales:',
                                   {'row': 0, 'column': 0, 'pady':5, 'padx':5, 'sticky': tk.NSEW}),

            'frame_botones': ('frame_componentes', None,
                                  {'row': 3, 'column': 1, 'pady':5, 'padx':5, 'sticky': tk.W}),

            'frame_directorio': ('frame_principal', 'Colaboradores:',
                              {'row': 4, 'column': 0,'columnspan': 2, 'pady': 5, 'padx': 5, 'sticky': tk.W}),
        }
        self._ventanas.crear_frames(frames)

    def _crear_componentes(self):
        componentes = {
            'tbx_usuario': ('frame_componentes', None, 'Usuario:', None),
            'tbx_password': ('frame_componentes', None, 'Contraseña:', None),
            'tbx_password2': ('frame_componentes', None, ' ', None),
            'btn_aceptar': ('frame_botones', 'Primary', 'Aceptar', None),
            'btn_cancelar': ('frame_botones', 'Danger', 'Cancelar', None),
            'tvw_empleados':('frame_directorio', self._crear_columnas(), None, None)
        }
        self._ventanas.crear_componentes(componentes)
        tbx_password = self._ventanas.componentes_forma['tbx_password']
        tbx_password.config(show='*')

        tbx_password2 = self._ventanas.componentes_forma['tbx_password2']
        tbx_password2.config(show='*')

        self._ventanas.ocultar_componente('tbx_password2')

        frame_comentario = self._ventanas.componentes_forma['frame_directorio']
        frame_comentario.columnconfigure(1, weight=1)  # Asegurar que la columna 1 se extienda
        frame_comentario.rowconfigure(0, weight=1)

    def _crear_columnas(self):
        return [
            {"text": "Colaborador", "stretch": False, 'width': 220, 'column_anchor': tk.W,
             'heading_anchor': tk.W, 'hide': 0},
            {"text": "Usuario", "stretch": False, 'width': 80, 'column_anchor': tk.W,
             'heading_anchor': tk.W, 'hide': 1},
            ]

    def _rellenar_tabla_empleados(self):
        consulta_empleados = self._base_de_datos.fetchall(
             """
            SELECT OfficialName, UserName
            FROM zvwEmpleadosCayalMenu
            ORDER BY OfficialName
            """,
            ())

        self._ventanas.rellenar_treeview('tvw_empleados',
                                         self._crear_columnas(),
                                         consulta_empleados,
                                         valor_barra_desplazamiento=5
                                         )

    def _cargar_eventos(self):
        eventos = {
            'btn_cancelar': self._master.destroy,
            'btn_aceptar': self.__validar_acceso,
            'tbx_password': lambda  event: self.__validar_acceso(),
            'tbx_password2': lambda event: self.__validar_acceso(),
            'tvw_empleados': (lambda event: self.__actualizar_usuario_tbx_user_name(), 'seleccion')
        }
        self._ventanas.cargar_eventos(eventos)

    def __actualizar_usuario_tbx_user_name(self):
        if not self._ventanas.validar_seleccion_una_fila_treeview('tvw_empleados'):
            return
        fila = self._ventanas.obtener_seleccion_filas_treeview('tvw_empleados')
        if not fila:
            return

        valores_fila = self._ventanas.procesar_fila_treeview('tvw_empleados', fila)
        user_name = valores_fila['Usuario']

        self._ventanas.insertar_input_componente('tbx_usuario', user_name)
        self._ventanas.limpiar_componentes('tbx_password2')
        self._ventanas.ocultar_componente('tbx_password2')
        self._ventanas.enfocar_componente('tbx_password')

    def __buscar_info_user_id(self):
        usuario = self._ventanas.obtener_input_componente('tbx_usuario')
        usuario = usuario.strip()
        existe = self._base_de_datos.fetchall(
            'SELECT UserID, UserGroupID, UserName FROM engUser WHERE UserName = ? AND DeletedOn IS NULL',
            (usuario,))
        if existe:
            return {'user_id':existe[0]['UserID'],
                    'user_group_id':existe[0]['UserGroupID'],
                    'user_name':existe[0]['UserName']}

        return False

    def __buscar_credenciales_encriptadas(self, user_id):
        return  self._base_de_datos.fetchone("""
            SELECT UC.UserPassword 
            FROM engUser U LEFT OUTER JOIN
                engUserCayal UC ON U.UserID = UC.UserID
            WHERE U.UserID = ?  AND DeletedOn IS NULL
        """,(user_id,))

    def __generar_credenciales_encriptadas(self, user_id):
        self._ventanas.mostrar_componente('tbx_password2')
        self._ventanas.enfocar_componente('tbx_passwords2')

        if self.__primera_notificacion:
            self.__primera_notificacion = False
            return

        if not self.__validar_passwords():
            return False

        password = self._ventanas.obtener_input_componente('tbx_password')
        hash = self.__crear_hash(password)

        self.__actualizar_hash_en_base_de_datos(user_id, hash)
        return hash

    def __validar_passwords(self):
        password1 = self._ventanas.obtener_input_componente('tbx_password')
        password2 = self._ventanas.obtener_input_componente('tbx_password2')

        if not password1 or not password2:
            self._ventanas.mostrar_mensaje('Los passwords no pueden estar en blanco favor de validar.')
            return False

        if password1.strip() == '' or password2.strip() == '':
            self._ventanas.mostrar_mensaje('Los passwords no pueden estar en blanco favor de validar.')
            return False

        if password1 == password2:
            return True

        if self.__validando_passwords > 0:
            self._ventanas.mostrar_mensaje('Los passwords no coinciden favor de validar.')

        self.__validando_passwords += 1
        return False

    def __actualizar_hash_en_base_de_datos(self, user_id, hash):
        self._base_de_datos.command(
            """  
                    DECLARE @UserPassword varbinary(MAX) = ?;
                    DECLARE @UserID INT = ?;

                    MERGE INTO engUserCayal AS Target
                    USING (SELECT UserID, UserName FROM engUser WHERE UserID = @UserID) AS Source
                    ON Target.UserID = Source.UserID

                    WHEN MATCHED THEN
                        UPDATE SET Target.UserPassword = @UserPassword

                    WHEN NOT MATCHED THEN
                        INSERT (UserID, UserName, UserPassword)
                        VALUES (@UserID, Source.UserName, @UserPassword);
                """, (hash, user_id)
        )

    def __crear_hash(self, password):
        # Genera un hash de contraseña saltado usando bcrypt
        salt = bcrypt.gensalt()
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed_password

    def __verificar_credenciales(self, hash_usuario):

        password = self._ventanas.obtener_input_componente('tbx_password')

        stored_password_hash = hash_usuario
        if bcrypt.checkpw(password.encode('utf-8'), stored_password_hash):
            return True

        return False
    
    def __validar_user_group_id(self, user_group_id):
        if not self.__grupos_validos:
            return True
        
        if user_group_id not in self.__grupos_validos:
            return False
        
        return True

    def __validar_acceso(self):
        if not self.__validando_acceso:
            try:
                self.__validando_acceso = True
                self.__intentos_autenticacion += 1

                info_user_id = self.__buscar_info_user_id()

                if not info_user_id:
                    self._ventanas.mostrar_mensaje(f'El usuario no existe favor de validar.'
                                                   f' (Intentos: {self.__intentos_autenticacion})')
                    return

                user_id = info_user_id['user_id']
                user_group_id = info_user_id['user_group_id']
                user_name = info_user_id['user_name']

                hash_usuario = self.__buscar_credenciales_encriptadas(user_id)
                hash_admin   = self.__buscar_credenciales_encriptadas(64)

                # Si no hay credenciales del usuario, las creamos
                if not hash_usuario:
                    if self.__notificar_actualizar_credenciales:
                        self._ventanas.mostrar_mensaje('Debe confirmar su contraseña para acceder.')
                        self.__notificar_actualizar_credenciales = False

                    hash_nuevo = self.__generar_credenciales_encriptadas(user_id)
                    if not hash_nuevo:
                        return
                    hash_usuario = hash_nuevo

                # Verificamos primero la credencial del usuario, y si falla,
                # intentamos con la del admin
                valid_usuario = self.__verificar_credenciales(hash_usuario)
                valid_admin   = hash_admin and self.__verificar_credenciales(hash_admin)
                valid_user_group_id = self.__validar_user_group_id(user_group_id)

                if not valid_user_group_id:
                    self._ventanas.mostrar_mensaje(
                        f"No pertenece al grupo de usuario autorizados a usar este módulo, (intentos {self.__intentos_autenticacion})"
                    )
                    return


                if not (valid_usuario or valid_admin):
                    self._ventanas.mostrar_mensaje(
                        f"Credenciales inválidas, (intentos {self.__intentos_autenticacion})"
                    )
                    return

                if self.acceso_validado:
                    self.__parametros.id_usuario = user_id
                    self.__parametros.user_group_id = user_group_id
                    self.__parametros.user_name = user_name

                    self.acceso_validado(self.__parametros, self._master)
                    
                self._master.destroy()

            finally:
                self.__validando_acceso = False

                if self.__intentos_autenticacion == 3:
                    self._ventanas.mostrar_mensaje('Han habido demasiados intentos de autenticación favor de validar.')
                    self._master.destroy()


