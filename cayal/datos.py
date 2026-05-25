import platform
import pyodbc


class BaseDatos:
    def __init__(
        self,
        cadena_de_conexion: str = None,
        base_de_datos: str = None,
        usar_localdb: bool = False,
        localdb_instance: str = r"(localdb)\MSSQLLocalDB",
        servidor: str = None,
    ):
        self.__CADENA_DE_CONEXION_DEFAULT = (
            r"Provider=SQLNCLI11;Password=compac;PersistSecurityInfo=False;"
            r"UserID=sa;TrustServerCertificate=Yes;InitialCatalog=Prueba_CC;"
            r"DataSource=CCAYAL\COMPAC"
        )

        self.__CADENA_DE_CONEXION_DEFAULT_MAC = (
            "DRIVER={{ODBC Driver 18 for SQL Server}};"
            "SERVER=localhost,1433;"
            "DATABASE={db};"
            "UID=sa;"
            "PWD=YourStrong@Pass123;"
            "TrustServerCertificate=Yes;"
        )

        self.__CADENA_DE_CONEXION_LOCALDB_WIN = (
            "DRIVER={{{driver}}};"
            "SERVER={server};"
            "DATABASE={db};"
            "Trusted_Connection=Yes;"
            "Encrypt=No;"
        )

        self.__conexion_via_mac = False
        self.__usar_localdb = bool(usar_localdb)
        self.__localdb_instance = localdb_instance
        self.__servidor_override = (servidor or "").strip() or None
        self.__base_de_datos_explicita = base_de_datos is not None and str(base_de_datos).strip() != ""

        sis = platform.system()

        if cadena_de_conexion:
            self.__cadena_de_conexion = cadena_de_conexion
            self.__conexion_via_mac = (sis == "Darwin")

            if not self.__base_de_datos_explicita:
                p = self.__procesar_cadena_de_conexion_from(cadena_de_conexion)
                bd = (
                    p.get("InitialCatalog")
                    or p.get("Database")
                    or p.get("DATABASE")
                    or ""
                )
                bd = str(bd).strip()
                self.__base_de_datos = bd if bd else "ComercialSP"
            else:
                self.__base_de_datos = base_de_datos

        else:
            self.__base_de_datos = base_de_datos or "ComercialSP"

            if sis == "Darwin":
                self.__cadena_de_conexion = self.__CADENA_DE_CONEXION_DEFAULT_MAC.format(
                    db=self.__base_de_datos
                )
                self.__conexion_via_mac = True
            else:
                if self.__usar_localdb:
                    self.__cadena_de_conexion = ""
                else:
                    self.__cadena_de_conexion = self.__CADENA_DE_CONEXION_DEFAULT.replace(
                        "Prueba_CC",
                        self.__base_de_datos
                    )

                    if self.__servidor_override:
                        self.__cadena_de_conexion = self.__cadena_de_conexion.replace(
                            r"DataSource=CCAYAL\COMPAC",
                            rf"DataSource={self.__servidor_override}"
                        )

        self.__conexion_base_de_datos = self.__crear_conexion()
        print("CONN_STR_FINAL =", self.__conexion_base_de_datos)

    def __procesar_cadena_de_conexion_from(self, cadena: str):
        partes = (cadena or "").split(";")
        params = {}
        for elemento in partes:
            if "=" in elemento:
                clave, valor = elemento.split("=", 1)
                params[clave.strip()] = valor.strip()
        return params

    def __procesar_cadena_de_conexion(self):
        return self.__procesar_cadena_de_conexion_from(self.__cadena_de_conexion)

    def __buscar_driver_conexion(self):
        drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
        preferidos = [d for d in drivers if "ODBC Driver 18" in d] or [d for d in drivers if "ODBC Driver 17" in d]
        return preferidos[-1] if preferidos else (drivers[-1] if drivers else "")

    def __crear_conexion(self):
        sis = platform.system()

        if self.__conexion_via_mac:
            return self.__cadena_de_conexion

        driver = self.__buscar_driver_conexion()

        if sis != "Darwin" and self.__usar_localdb:
            server = str(self.__localdb_instance or "").strip()
            return self.__CADENA_DE_CONEXION_LOCALDB_WIN.format(
                driver=driver,
                server=server,
                db=self.__base_de_datos
            )

        p = self.__procesar_cadena_de_conexion()

        server = (p.get("DataSource") or p.get("Server") or p.get("SERVER") or "").strip()

        if self.__servidor_override:
            server = self.__servidor_override

        while "\\\\" in server:
            server = server.replace("\\\\", "\\")

        if self.__base_de_datos_explicita:
            database = str(self.__base_de_datos or "").strip()
        else:
            database = str(
                p.get("InitialCatalog") or p.get("Database") or p.get("DATABASE") or self.__base_de_datos or ""
            ).strip()

        user = (p.get("UserID") or p.get("UID") or "").strip()
        pwd = (p.get("Password") or p.get("PWD") or "").strip()

        if not server:
            raise ValueError("DataSource/Server vacío en cadena de conexión.")
        if not database:
            raise ValueError("Database/InitialCatalog vacío en cadena de conexión.")

        if self.__servidor_override or "Trusted_Connection=Yes" in self.__cadena_de_conexion:
            return (
                f"DRIVER={{{driver}}};"
                f"SERVER={server};"
                f"DATABASE={database};"
                f"Trusted_Connection=Yes;"
                f"TrustServerCertificate=Yes;"
            )

        if not user:
            raise ValueError("UserID/UID vacío en cadena de conexión.")

        return (
            f"DRIVER={{{driver}}};"
            f"SERVER={server};"
            f"DATABASE={database};"
            f"UID={user};"
            f"PWD={pwd};"
            f"TrustServerCertificate=Yes;"
        )

    def fetchone(self, sql, params=()):
        with pyodbc.connect(self.__conexion_base_de_datos) as conexion:
            cursor = conexion.cursor()
            cursor.execute(sql, params)
            resultado = cursor.fetchone()
            return resultado[0] if resultado else None

    def fetchall(self, sql, params=()):
        with pyodbc.connect(self.__conexion_base_de_datos) as conexion:
            cursor = conexion.cursor()
            cursor.execute(sql, params)

            rows = []
            columns = [column[0] for column in cursor.description]
            for row in cursor.fetchall():
                rows.append(dict(zip(columns, row)))
            return rows

    def exec_stored_procedure(self, procedimiento, params=(), sin_resultados=None):
        with pyodbc.connect(self.__conexion_base_de_datos) as conexion:
            cursor = conexion.cursor()
            procedimiento = f'EXEC [dbo].[{procedimiento}] ' + ', '.join(['?'] * len(params))
            cursor.execute(procedimiento, params)

            if not sin_resultados:
                row = cursor.fetchone()
                if row and isinstance(row, pyodbc.Row):
                    return row[0]

    def command(self, sql, params=()):
        with pyodbc.connect(self.__conexion_base_de_datos) as conexion:
            sql = f'{sql} SELECT SCOPE_IDENTITY() as scope_identity_id'
            cursor = conexion.cursor()
            cursor.execute(sql, params)

            cursor.nextset()
            if cursor.description is not None:
                for scope_identity_id in cursor:
                    return int(scope_identity_id[0]) if scope_identity_id[0] else None