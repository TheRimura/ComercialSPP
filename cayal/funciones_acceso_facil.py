#!/usr/bin/python
# -*- coding: utf-8 -*-

import clr
clr.AddReference("System.IO.Compression.FileSystem")
clr.AddReference('System.Windows.Forms')
clr.AddReference('System.IO')
clr.AddReference('System.Runtime')
clr.AddReference('System')
clr.AddReference('Microsoft.VisualBasic')
clr.AddReference('System.Data')
clr.AddReference('System.Net')
import System
from System.Windows.Forms import*
from System.Text.RegularExpressions import*
from System.Diagnostics import *
from System.IO import *
from System.IO.Compression import ZipFile
from System.Runtime import *
from System import *
from Microsoft.VisualBasic import Interaction
from System.Data import*
from System.Data.SqlClient import*
from System.Collections.Generic import*
from datetime import *
from System.Net import *
from System.Diagnostics import *
from System.ComponentModel import *
from System import Decimal
from System.Threading import Thread, ThreadStart
from System import Guid

class Funciones:

    def __init__(self, gl, cmn):
        
        self.gl = gl 
        self.xe = self.gl['main'].XEngineLib
        self.conexion = self.gl['conn']
        self.cmn = cmn

        self.ruta_carpeta_comercial = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86) + "\\Compac\\ComercialSP\\"
        self.ruta_carpeta_af = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86) + "\\Compac\\ComercialSP\\RTSoft\\AccesoFacil\\"
        self.ruta_iconos_comercial = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86) + "\\Compac\\ComercialSP\\Icons\\"
        self.ruta_origen_modulos = '\\\CCAYAL\Bibliotecas\CarnesCayal\Modulos\\'
        self.ruta_origen_plantillas = "\\\\ccayal\\Bibliotecas\\CarnesCayal\\Plantillas\\"
        self.ruta_carpeta_consultas = '\\\\ccayal\\Bibliotecas\\CarnesCayal\\Consultas\\'
        self.ruta_plantillas_af =  "C:\\Compac\\ComercialSP\\Formatos" 
        self.ruta_reportes_html_af = "C:\\Compac\\ComercialSP\\Reportes" 

    def obtener_hostname(self):
        return Dns.GetHostName()

    def buscar_id_procesos_por_nombre(self, nombre_programa):
        procesos_activos =[]
        procesos_activos = Process.GetProcessesByName(nombre_programa)
        return [proceso.Id for proceso in procesos_activos]

    def matar_proceso_por_id(self, lista_procesos):
        if lista_procesos:
            for id_proceso in lista_procesos:
                proceso = Process.GetProcessById(id_proceso)
                proceso.Kill()

    def buscar_proceso_por_nombre(self, nombre_proceso):
        procesos = Process.GetProcessesByName(nombre_proceso)
        return [proceso.Id for proceso in procesos]

    def generar_guid(self):
        # Generar un nuevo Guid (ID único)
        return Guid.NewGuid()

    def cerrar_instancias_duplicadas_contapi_comercial(self):
        ids_procesos = self.buscar_proceso_por_nombre("ComercialSP")
        id_mas_alto = max(ids_procesos)

        for id in ids_procesos:
            if id == id_mas_alto:
                continue
            else:
                proceso_a_cerrar = Process.GetProcessById(id)
                proceso_a_cerrar.Kill() 

    def cerrar_todas_instancias_contapi_comercial(self):
        procesos = Process.GetProcessesByName("ComercialSP")
        ids_procesos = [proceso.Id for proceso in procesos]

        for id in ids_procesos:
            proceso_a_cerrar = Process.GetProcessById(id)
            proceso_a_cerrar.Kill() 

    def cerrar_instancias_previas_programa(self, nombre_programa):
        final_encabezado_programa = nombre_programa.find('.exe')

        if final_encabezado_programa == -1:
            encabezado_programa = nombre_programa
        else:
            encabezado_programa = nombre_programa[0:final_encabezado_programa]

            lista_id_procesos = self.buscar_id_procesos_por_nombre(encabezado_programa)
            if lista_id_procesos:
                self.matar_proceso_por_id(lista_id_procesos)

    def recalcular_cobros_facturas(self):
        sql ="""
            SELECT DISTINCT D.DocumentID
            FROM docDocument D INNER JOIN
                docDocumentCFD CFD ON D.DocumentID=CFD.DocumentID INNER JOIN
                docDocumentPayment DP ON D.DocumentID=DP.DocumentID LEFT OUTER JOIN
                docFinancialOperationTaxDetail TD ON D.DocumentID=TD.DocumentID inner join 
                vwLBSCobroStatusComplementoPago  CP ON DP.FinancialOperationID=CP.FinancialOperationID
            WHERE ModuleID IN (1400,21,1319) AND CancelledOn IS NULL AND
                TD.FinancialOperationTaxDetailID IS NULL AND CP.ComplementoStatusIDObligatorio NOT IN (3,1)
        """
        consulta = self.buscar_tabla(sql)

        for reg in consulta.Rows:
            documento=int(reg['DocumentID'])
            self.agregar_objeto_impuesto_02(documento)
            self.recalcular_documento(documento)
    
    def agregar_objeto_impuesto_02(self, documento):
        
        self.comando_sql("""
            UPDATE docDocumentItem SET  ObjetoImpuesto='02' WHERE DocumentID = @Documento
        """, [('@Documento', documento)])

    def buscar_tabla(self, sql, parametros = None):
        adaptador = self.conexion.Adaptador(sql)
        if parametros:
            for parametro in parametros:
                adaptador.SelectCommand.Parameters.Add(SqlParameter(parametro[0], parametro[1]))

        datos = DataTable()
        adaptador.Fill(datos)

        return datos
    
    def buscar_valor(self, sql, parametros = None):
        adaptador = self.conexion.Adaptador(sql)
        if parametros:
            for parametro in parametros:
                adaptador.SelectCommand.Parameters.Add(SqlParameter(parametro[0], parametro[1]))

        datos = DataTable()
        adaptador.Fill(datos)

        return datos.Rows[0].ItemArray[0] if datos.Rows.Count > 0 else False
    
    def comando_sql(self, sql, parametros = None):
        datos = DataTable()
        comando = self.conexion.Comando(sql)
        if parametros:
            for parametro in parametros:
                comando.Parameters.Add(SqlParameter(parametro[0], parametro[1]))
        #comando.ExecuteNonQuery()
        lector = comando.ExecuteReader()
        datos.Load(lector)
        return datos.Rows[0].ItemArray[0] if datos.Rows.Count == 1 else 0

    def actualizar_vistas_sql_bd(self):
        sql = """
            EXEC dbo._actualizar_vista_mayoreo_21
            EXEC dbo._actualizar_vista_tickets_158
            EXEC dbo._actualizar_vista_minisuper_1400
        """
        self.comando_sql(sql)

    def eliminar_residuo_cobros(self):
        comando = self.conexion.Comando("""
            -- NOS ASEGURAMOS QUE POR TEMAS DE REDONDEO NO EXISTA REDONDEO RESIDUAL
            UPDATE D SET Balance = 0, StatusPaidID = 1
            FROM docDocument D
            WHERE Balance>-0.1 AND Balance<.2 AND Balance<>0 AND ModuleID in (21,1400,1319,152,158) AND StatusPaidID <> 3
        """)
        comando.ExecuteNonQuery()

    def homologar_usuarios_cobros_ccws(self):
        self.comando_sql("""
            UPDATE docFinancialOperation set CreatedBy = ur.UserID, VendorUserID= urv.UserID
            FROM docFinancialOperation inner JOIN
                engUser on docFinancialOperation.CreatedBy= engUser.UserID LEFT OUTER JOIN
                engUser uv on docFinancialOperation.VendorUserID=uv.UserID INNER JOIN
                engUser ur on [dbo].[Funcion_separar_por_columnas](docFinancialOperation.comments, 1, '-') = ur.UserName INNER JOIN
                engUser urv on dbo.Funcion_separar_por_columnas(dbo.docFinancialOperation.Comments, 2, '-') = urv.UserName
            WHERE docFinancialOperation.CreatedBy =1
        """)

    def crear_diccionario_parametros(self, id_principal, usuario_id, modulo_id):
        ids_seleccionados = self.ids_seleccionados()
        cadena_conexion = self.crear_cadena_conexion_contpaqi()
        uuid = self.generar_guid()

        diccionario_parametros = {}
        diccionario_parametros['cadena_conexion'] = cadena_conexion
        diccionario_parametros['id_usuario'] = usuario_id
        diccionario_parametros['id_modulo'] = modulo_id
        diccionario_parametros['id_principal'] = id_principal
        diccionario_parametros['id_seleccionados'] = ids_seleccionados
        diccionario_parametros['uuid'] = str(uuid)
        diccionario_parametros['impresora'] = ''

        return diccionario_parametros

    def crear_parametros_contpaqi(self):
        
        seleccionados = self.ids_seleccionados()
        seleccionados.sort

        parametros = {}
        parametros['cadena_conexion'] = self.crear_cadena_conexion_contpaqi()
        parametros['id_usuario'] = int(self.gl['main'].UserID)
        parametros['id_modulo'] = int(self.gl['main'].ModuleID)
        parametros['id_principal'] = seleccionados[0]
        parametros['id_seleccionados'] = seleccionados
        parametros['plantilla_html'] = ''
        parametros['informe_html'] = self.crear_ruta_completa(self.ruta_carpeta_af, 'informes_html')
        parametros['consulta_sql'] = None

        return parametros

    def recalcular_documentos_relacionados(self, documento):
        sql = """
            SELECT DocumentID FROM zvwDocumentosRecalculadosCayal WHERE SourceDocumentID = @Documento AND Status =0
            """
        documentos_relacionados = self.buscar_tabla(sql, [('@Documento', documento)])
        
        if documentos_relacionados.Rows.Count == 0:
            return False
        else:
            for reg in documentos_relacionados.Rows:
                documento_relacionado = int(reg['DocumentID'])
                self.recalcular_documento(documento_relacionado)
            
            self.comando_sql(
                'UPDATE zvwDocumentosRecalculadosCayal SET Status = 1 WHERE SourceDocumentID = @Documento',
                  [('@Documento', documento)])
            
            return True
        
    def recalcular_cobros_liquidacion(self, liquidation_id, status):
        
        if int(status) in (0, 2): # no liquidados y liquidados se espera 1 
            return

        documentos_relacionados = self.buscar_tabla("""
            SELECT DISTINCT DocumentID
            FROM PaymentLiquidationOrderDetails
            WHERE LiquidationID = @liquidation_id AND DeletedOn IS NULL
        """, [('@liquidation_id', liquidation_id)])

        for reg in documentos_relacionados.Rows:
            documento_relacionado = int(reg['DocumentID'])
            self.recalcular_documento(documento_relacionado)

            self.comando_sql(
            'UPDATE zvwDocumentosRecalculadosCayal SET Status = 1 WHERE SourceDocumentID = @Documento',
              [('@Documento', documento_relacionado)])
            
        self.comando_sql('UPDATE LiquidationOrdersCayal SET StatusRecalculation = 1 WHERE LiquidationID = @liquidation_id',
                                   [('@liquidation_id', liquidation_id)])
        

    def recalcular_pedidos_relacionados(self, documento):
        sql = """
            SELECT DocumentID FROM zvwDocumentosRecalculadosCayal WHERE OrderDocumentID = @Documento AND Status =0
            """
        documentos_relacionados = self.buscar_tabla(sql, [('@Documento', documento)])
        
        if documentos_relacionados.Rows.Count == 0:
            return False
        else:
            for reg in documentos_relacionados.Rows:
                documento_relacionado = int(reg['DocumentID'])
                self.recalcular_documento(documento_relacionado)
            
            self.comando_sql('UPDATE zvwDocumentosRecalculadosCayal SET Status = 1 WHERE OrderDocumentID = @Documento', [('@Documento', documento)])
            # habilita el docto para timbrado
            self.comando_sql('UPDATE docDocument SET ExportID = 1 WHERE OrderDocumentID = @DocumentID',[('@DocumentID',documento)])

            return True
        
    def recalcular_documentos_relacionados_uuid(self, uuid):
        sql = """
            SELECT DocumentID FROM zvwDocumentosRecalculadosCayal WHERE UUID = @UUID AND Status =0
            """
        documentos_relacionados = self.buscar_tabla(sql, [('@UUID', uuid)])
        
        if documentos_relacionados.Rows.Count == 0:
            return False
        else:
            for reg in documentos_relacionados.Rows:
                documento_relacionado = int(reg['DocumentID'])
                self.recalcular_documento(documento_relacionado)
            
            self.comando_sql('UPDATE zvwDocumentosRecalculadosCayal SET Status = 1 WHERE  UUID = @UUID',
                              [('@UUID', uuid)])
            
            return True

    def buscar_validaciones_de_archivo_pendientes(self, user_id):
        return self.buscar_valor("""
            SELECT COUNT(ID) FROM zvwArchivoImpresoCayal WHERE Validado = 0 AND ImpresoPor = @UserID """,
                                        [('@UserID', user_id)])

    def recalcular_documento_uuid(self, uuid):
        document_id = self.buscar_valor("SELECT DocumentID FROM zvwDocumentosRecalculadosCayal WHERE UUID = @UUID ",
                                        [('@UUID',uuid)])
        
        self.recalcular_documento(documento=document_id)
        self.comando_sql('UPDATE zvwDocumentosRecalculadosCayal SET Status = 1 WHERE DocumentID = @Documento',
                         [('@Documento', document_id)])
    
    def actualizar_costos_documentos_relacionados_uuid(self, uuid):
        sql = """
            SELECT D.DocumentID
            FROM docDocument D
            INNER JOIN 
              zvwDocumentosRecalculadosCayal DC ON D.DocumentID = DC.DocumentID
            WHERE DC.UUID = @UUID AND D.ModuleID IN (203, 202)
            """
        documentos_relacionados = self.buscar_tabla(sql, [('@UUID', uuid)])

        if documentos_relacionados.Rows.Count == 0:
            return False
        else:
            for reg in documentos_relacionados.Rows:
                documento_relacionado = int(reg['DocumentID'])
                self.actualizar_costos_documento(documento=documento_relacionado)
            return True
    
    def recalcular_documento(self, documento):
        
        xe = self.cmn.XEngineLib
        doc = Interaction.CreateObject("Doc.clsMain")
        doc.XEngineLib = xe

        xe.AffectStockNew(int(documento))
        doc.RecalcDocument(int(documento))

        self.agregar_objeto_impuesto_02(documento=documento)

    def recalcular_impuestos_documento(self, documento):
        xe = self.cmn.XEngineLib
        doc = Interaction.CreateObject("Doc.clsMain")
        doc.XEngineLib = xe
        doc.LoadDocument(int(documento)).SaveAllTaxes()

    def imprimir_documento_modulo_af(self, documento, modulo, funcion = None):
        
        # 1 impresion rapida, 2 previsualizacion,

        funcion = 1 if not funcion else funcion

        xe = self.cmn.XEngineLib
        xe.PrintModule(modulo, documento, 1)
    
    def generar_html_af(self, sql, template_html, archivo_destino_html):
         xe = self.cmn.XEngineLib
         xe.GetHtmlContent(sql, template_html, archivo_destino_html)
         

    def mostrar_mensaje(self, mensaje, titulo=None, tipo_mensaje=None):
	
        if tipo_mensaje == 'Warning':
            tipo_mensaje = MessageBoxIcon.Warning
        elif tipo_mensaje == 'Error':
            tipo_mensaje = MessageBoxIcon.Error
        elif tipo_mensaje == 'Exclamation':
            tipo_mensaje = MessageBoxIcon.Exclamation
        else:
            tipo_mensaje = MessageBoxIcon.Information
        
        titulo = 'Mensaje' if not titulo else titulo

        mensaje = '{0}'.format(mensaje)

        MessageBox.Show(mensaje, titulo, MessageBoxButtons.OK, tipo_mensaje)

    def mostrar_mensaje_pregunta(self, pregunta, titulo = None):
        validacion = MessageBox.Show(pregunta, titulo, MessageBoxButtons.YesNo, MessageBoxIcon.Warning)
        
        return True if validacion == DialogResult.Yes else False

    def eliminar_espacios_en_blanco(self, cadena):
        return Regex.Replace(cadena, r'\s+', '')

    def crear_cadena_conexion_contpaqi(self):
        cadena_conexion = self.xe.DataLayer.FullConnectionString
        return self.eliminar_espacios_en_blanco(cadena_conexion)

    def eliminar_versiones_anteriores_paquete(self, nombre_paquete):
        posicion_v = nombre_paquete.rfind('v')
        if posicion_v != -1:
            
            nombre_base = nombre_paquete[0:posicion_v-1]
            version = nombre_paquete[posicion_v+1:len(nombre_paquete)]
            numero_version = int(version)
            
            lista_carpetas_eliminar = ['{0}_v{1}'.format(nombre_base,i) for i in range(1,numero_version)]
            lista_carpetas_eliminar.append(nombre_base)
        
            for carpeta in lista_carpetas_eliminar:
                ruta_carpeta_paquete = self.crear_ruta_completa(self.ruta_carpeta_af, carpeta)
                if Directory.Exists(ruta_carpeta_paquete):
                    Directory.Delete(ruta_carpeta_paquete, True)

    def borrar_directorio(self, ruta_directorio):
        if Directory.Exists(ruta_directorio):
            Directory.Delete(ruta_directorio, True)

    def copiar_iconos_aplicativo(self, ruta_paquete, ruta_destino_iconos):
        ruta_origen_iconos = self.crear_ruta_completa(ruta_paquete,'iconos')
        
        #ruta_destino_iconos = self.ruta_carpeta_af
        #ruta_destino_iconos = ruta_destino_iconos[0:len(ruta_destino_iconos)-1]

        for i in range(2):
            limite_superior = ruta_destino_iconos.rfind('\\')
            ruta_destino_iconos = ruta_destino_iconos[0: limite_superior]

        ruta_destino_iconos = self.crear_ruta_completa(ruta_destino_iconos,'iconos')

        if not Directory.Exists(ruta_destino_iconos):
            Directory.CreateDirectory(ruta_destino_iconos)

        if Directory.Exists(ruta_origen_iconos):
            # Obtener la lista de archivos en la carpeta fuente
            file_list = Directory.GetFiles(ruta_origen_iconos)
            
            # Copiar cada archivo a la carpeta destino
            for source_file in file_list:
                file_name = Path.GetFileName(source_file)
                target_file = Path.Combine(ruta_destino_iconos, file_name)
                File.Copy(source_file, target_file, True) 

    def validar_paquete(self, nombre_archivo, iconos = None):
        
        # valida que exista el directorio del paquete si el directorio no existe busca el paquete para descomprimir
        limite_nombre = nombre_archivo.rfind('.')
        
        nombre_carpeta =  nombre_archivo[0:limite_nombre]
        ruta_carpeta_paquete =  self.crear_ruta_completa(self.ruta_carpeta_af,nombre_carpeta)
        ruta_completa_destino_paquete = self.crear_ruta_completa(self.ruta_carpeta_af, nombre_archivo)

        if not Directory.Exists(ruta_carpeta_paquete):
            
            # notifica al usuario
            MessageBox.Show('El programa asociado al botón se instalará a continuación...','Información', MessageBoxButtons.OK, MessageBoxIcon.Information)
            
            # si no existe el paquete en carpeta af
            if not File.Exists(ruta_completa_destino_paquete):
                
                #copia el paquete
                ruta_completa_origen_paquete = self.crear_ruta_completa(self.ruta_origen_modulos, nombre_archivo)
                File.Copy(ruta_completa_origen_paquete, ruta_completa_destino_paquete, True)
                
            # verifica si exist el descompresor
            ruta_destino_descompresor  = self.crear_ruta_completa(self.ruta_carpeta_af, 'descompresor_paquetes_zip.exe')
            
            if not File.Exists(ruta_destino_descompresor):
                    
                # copia si no existe el descompresor en la carpeta de af
                ruta_origen_descompresor = self.crear_ruta_completa(self.ruta_origen_modulos,'descompresor_paquetes_zip.exe')
                File.Copy(ruta_origen_descompresor, ruta_destino_descompresor, True)
            
            # extrae el contenido del paquete en el directorio de Acceso Facil
            self.ejecutar_programa('descompresor_paquetes_zip.exe', argumentos= nombre_archivo, esperar_termino_ejecucion = True)
            
            # elimina el paquete copiado desde el servidor una vez extraido
            File.Delete(ruta_completa_destino_paquete)

            self.eliminar_versiones_anteriores_paquete(nombre_carpeta)

            if iconos == 1:
                self.copiar_iconos_aplicativo(ruta_carpeta_paquete, self.ruta_iconos_comercial)


    def crear_ruta_completa(self, ruta, nombre_archivo):
	    return Path.Combine(ruta, nombre_archivo)
    
    def crear_ruta_programa(self, nombre_programa, directorio = None):
        ruta_destino = self.ruta_carpeta_af + directorio + '\\' if directorio else self.ruta_carpeta_af
        return self.crear_ruta_completa(ruta_destino, nombre_programa)
    
    def ejecutar_programa(self, nombre_programa, directorio = None, argumentos = None, esperar_termino_ejecucion = None, multiples_instancias = None):
        
        if not multiples_instancias:
            self.cerrar_instancias_previas_programa(nombre_programa)

        ruta = self.crear_ruta_programa(nombre_programa, directorio) 

        proceso = Process()
        proceso.StartInfo.FileName = ruta
        proceso.StartInfo.CreateNoWindow = True  # Oculta la ventana
        proceso.StartInfo.UseShellExecute = False  
        
        if argumentos:
            cadena_argumentos = '{0}'.format(argumentos)
            cadena_argumentos = self.eliminar_espacios_en_blanco(cadena_argumentos)
            proceso.StartInfo.Arguments = cadena_argumentos
            
        proceso.Start()

        if esperar_termino_ejecucion == True:
            proceso.WaitForExit()
        


    def minutos_faltantes_hora(self, hora):
	
        hora_texto = '{0}:00'.format(hora)
        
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

    def dia_del_mes(self):
        """Devuelve el número de día del mes actual."""
        return datetime.now().day


    def dia_de_la_semana(self):
        fecha_actual = datetime.now()
        dia = fecha_actual.strftime("%A")
        dias_semana = {
            "Monday": "Lunes",
            "Tuesday": "Martes",
            "Wednesday": "Miércoles",
            "Thursday": "Jueves",
            "Friday": "Viernes",
            "Saturday": "Sábado",
            "Sunday": "Domingo"
        }
        return dias_semana[dia]

    def fecha_corta(self,fecha):
        fecha = str(fecha)
        fecha = fecha[0:10]
        fecha = datetime.strptime(fecha, '%d/%m/%Y')
        fecha = fecha.replace(tzinfo=None)
        fecha = date(fecha.year, fecha.month, fecha.day)
        return fecha
    
    def fecha_corta_hoy(self):
        fecha_hoy=datetime.now()
        fecha_hoy=date(fecha_hoy.year, fecha_hoy.month, fecha_hoy.day)
        return fecha_hoy
    
    def fecha_bd_a_fecha_corta(self, fecha):
        fecha = str(fecha)
        fecha = fecha[0:10]
        fecha = datetime.strptime(fecha, '%d/%m/%Y')
        fecha = fecha.replace(tzinfo=None)
        fecha = date(fecha.year, fecha.month, fecha.day)
        return fecha

    def fecha_af_a_fecha_corta(self, fecha):
        fecha = str(fecha)
        fecha = fecha[0:10]
        fecha = datetime.strptime(fecha, '%Y/%m/%d')
        fecha = fecha.replace(tzinfo=None)
        fecha = date(fecha.year, fecha.month, fecha.day)
        return fecha
    
    def fecha_hoy_con_hora(self):
        return datetime.now()
    
    def actualiza_agenda_documento_mayoreo(self, documento):
        sql = """

            IF NOT EXISTS (SELECT DocumentID FROM docDocumentPaymentAgenda WHERE DocumentID = @Documento)
	    BEGIN
		
            INSERT INTO docDocumentPaymentAgenda(DocumentID,DatePayment,TotalPerc,Amount,PartialityNumber,CreatedOn,CreatedBy,
                                        DeletedBy,RemesaID,EliminadoRiesgo,FechaEmision,Reference,InterestAmount,Total,StatusID,PaidWithDocumentID)
            SELECT D.DocumentID, DATEADD(DAY, CASE  WHEN C.PaymentTermID = 0 THEN 0
                                                    WHEN C.PaymentTermID = 2 THEN 14
                                                    WHEN C.PaymentTermID = 3 THEN 30
                                                    WHEN C.PaymentTermID = 5 THEN 60
                                                    WHEN C.PaymentTermID = 6 THEN 90
                                                    WHEN C.PaymentTermID = 7 THEN 360
                                                    WHEN C.PaymentTermID = 12 THEN 45
                                                    WHEN C.PaymentTermID = 14 THEN 3
                                                    WHEN C.PaymentTermID = 15 THEN 7
                                                    WHEN C.PaymentTermID = 16 THEN 21
                                                    WHEN C.PaymentTermID = 17 THEN 30
                                                ELSE 0 END, D.CreatedOn),100,D.Balance,1,D.CreatedOn,D.CreatedBy,0,0,0,D.CreatedOn,'',0,D.Balance,0,0
            FROM docDocument D INNER JOIN
                orgCustomer C ON D.BusinessEntityID = C.BusinessEntityID
            WHERE DocumentID = @Documento AND C.DeletedOn IS NULL
			
        END
        ELSE
            UPDATE A SET DatePayment = DATEADD(DAY, CASE  WHEN C.PaymentTermID = 0 THEN 0
                                                    WHEN C.PaymentTermID = 2 THEN 14
                                                    WHEN C.PaymentTermID = 3 THEN 30
                                                    WHEN C.PaymentTermID = 5 THEN 60
                                                    WHEN C.PaymentTermID = 6 THEN 90
                                                    WHEN C.PaymentTermID = 7 THEN 360
                                                    WHEN C.PaymentTermID = 12 THEN 45
                                                    WHEN C.PaymentTermID = 14 THEN 3
                                                    WHEN C.PaymentTermID = 15 THEN 7
                                                    WHEN C.PaymentTermID = 16 THEN 21
                                                    WHEN C.PaymentTermID = 17 THEN 30
                                                ELSE 0 END, D.CreatedOn),
                        TotalPerc = 100, Amount = D.Balance, PartialityNumber = 1, CreatedOn = D.CreatedOn, CreatedBy = D.CreatedBy, DeletedBy = 0,
                        RemesaID = 0, EliminadoRiesgo = 0, FechaEmision = D.CreatedOn, Reference = '', InterestAmount = 0, Total = D.Balance,
                        StatusID = 0, PaidWithDocumentID =0
            FROM docDocumentPaymentAgenda A INNER JOIN
                docDocument D ON A.DocumentID = D.DocumentID INNER JOIN
                orgCustomer C ON D.BusinessEntityID = C.BusinessEntityID
            WHERE D.DocumentID = @Documento AND C.DeletedOn IS NULL
        """
        self.comando_sql(sql,[('@Documento',documento)])

    def actualizar_costos_documento(self, documento):
        
        consulta = self.buscar_tabla("""
                    SELECT CostosCalculados, ModuleID, 
                        CASE WHEN DeletedOn IS NULL THEN 0 ELSE 1 END Cancelado
                    FROM docDocument WHERE DocumentID = @Documento
                    """, [('@Documento', documento)])

        previamente_calculado = consulta.Rows[0]['CostosCalculados']
        cancelado = consulta.Rows[0]['Cancelado']
        modulo = consulta.Rows[0]['ModuleID']

        if previamente_calculado == 0:
            partidas = self.buscar_partidas_documento(documento)

            for partida in partidas.Rows:
                product_id = partida['ProductID']
                costo = partida['UnitPrice'] if modulo == 152 else partida['CostPrice']
                item = partida['DocumentItemID']
                fecha_costo = partida['DateItem']

                if fecha_costo:
                    #fecha_costo = self.fecha_bd_a_fecha_corta(fecha_costo)
                    info_producto = self.buscar_tabla("""
                        SELECT CostPrice, FechaCosto, ItemCosto
                        FROM orgProduct P
                        WHERE ProductID = @ProductID
                        """,  [('@Costo', costo), ('@ProductID', product_id)])
                    
                    fecha_costo_actual = info_producto.Rows[0]['FechaCosto']
                    costo_actual = info_producto.Rows[0]['CostPrice']
                    item_costo = info_producto.Rows[0]['ItemCosto']

                    fecha_costo_actual = fecha_costo if not fecha_costo_actual else fecha_costo_actual
                    #fecha_costo_actual = self.fecha_bd_a_fecha_corta(fecha_costo_actual)

                    if fecha_costo_actual <= fecha_costo:
                        if costo > 0:
                            self.comando_sql("""
                                UPDATE orgProduct SET CostPrice = @Costo, FechaCosto = @FechaCosto, ItemCosto = @ItemCosto
                                WHERE ProductID = @ProductID
                                """, [('@Costo', costo), ('@ProductID', product_id), ('@ItemCosto', item), ('@FechaCosto', fecha_costo)])
                        else:
                            self.comando_sql("""
                                UPDATE docDocumentItem SET CostPrice=@Costo WHERE DocumentItemID = @Item
                                """, [('@Costo', costo_actual), ('@item', item)])


            self.comando_sql('UPDATE docDocument SET CostosCalculados = 1 WHERE DocumentID = @Documento', [('@Documento', documento)])
            
            self.comando_sql("""
                    UPDATE docDocument SET TotalCost=datos.Total
                    FROM (select d.DocumentID,round(SUM (dt.CostPrice*dt.Quantity),2,1) as total
                            from docDocument d inner join
                                docDocumentItem dt on d.DocumentID = dt.DocumentID
                            where d.DocumentID=@Documento
                            group by d.DocumentID) as datos
                        where docDocument.DocumentID=datos.DocumentID
                    """, [('@Documento', documento)])

        if previamente_calculado == 1 and cancelado == 1:
            self.comando_sql('UPDATE docDocument SET TotalCost = 0 WHERE DocumentID = @Documento', [('@Documento', documento)])

        self.actualizar_cantidad_ajuste_almacen(documento, 1)

    def actualizar_precios_documento(self, documento):

        order_type_origin_id = self.buscar_valor("""
            SELECT     MAX(COALESCE(P.OrderTypeOriginID, 0)) AS OrderTypeOriginID
            FROM docDocument D
            LEFT JOIN docDocumentOrderCayal P
                ON D.OrderDocumentID = P.OrderDocumentID
            WHERE D.DocumentID = @Documento;
        """,[('@Documento',documento)])

        if order_type_origin_id != 6:
            sql = """
                    DECLARE @BusinessEntityID INT;
                    
                    -- Obtener BusinessEntityID vía función (reglas internas de conversión)
                    SET @BusinessEntityID = (
                        SELECT * FROM [dbo].[zvwBuscarBusinessEntityID-DocumentID](@Documento)
                    );
                    
                    UPDATE DT
                    SET
                        DT.UnitPrice   = COALESCE(PE.SalePrice, P.SalePrice),
                        DT.Total       = DT.Quantity * COALESCE(PE.SalePrice, P.SalePrice),
                        DT.TaxPerc     = ROUND(PRO.TaxPerc, 2, 0),
                        DT.ClaveUnidad = PRO.ClaveUnidad
                    FROM docDocument D
                    JOIN docDocumentItem DT
                        ON D.DocumentID = DT.DocumentID
                    LEFT JOIN orgCustomer C
                        ON C.BusinessEntityID = @BusinessEntityID
                    LEFT JOIN orgProductCustomerTypeSalePrice P
                        ON DT.ProductID = P.ProductID
                       AND P.CustomerTypeID = C.CustomerTypeID
                    LEFT JOIN orgProductSalePriceEspecial PE
                        ON PE.BusinessEntityID = @BusinessEntityID
                       AND DT.ProductID = PE.ProductID
                       AND PE.DeletedOn IS NULL
                       AND PE.Status = 1
                    LEFT JOIN orgProduct PRO
                        ON DT.ProductID = PRO.ProductID
                    WHERE
                        D.DocumentID = @Documento
                        AND DT.ProductID <> 5606
                        AND COALESCE(PE.SalePrice, P.SalePrice) IS NOT NULL;
                    """
            self.comando_sql(sql,[('@Documento',documento)])

    def actualizar_precios_pedidos(self):
        sql = """
                UPDATE DT
                SET
                    DT.UnitPrice   = CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END,
                    DT.Total       = DT.Quantity * (CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END),
                    DT.TaxPerc     = ROUND(PRO.TaxPerc, 2, 0),
                    DT.ClaveUnidad = PRO.ClaveUnidad
                FROM docDocumentOrderCayal D
                INNER JOIN orgCustomer C
                    ON D.BusinessEntityID = C.BusinessEntityID
                INNER JOIN docDocumentItemOrderCayal DT
                    ON D.OrderDocumentID = DT.DocumentID
                INNER JOIN orgProductCustomerTypeSalePrice P
                    ON DT.ProductID = P.ProductID
                INNER JOIN orgProduct PRO
                    ON DT.ProductID = PRO.ProductID
                LEFT JOIN orgProductSalePriceEspecial PE
                    ON C.BusinessEntityID = PE.BusinessEntityID
                   AND P.ProductID = PE.ProductID
                WHERE
                    P.CustomerTypeID = C.CustomerTypeID
                    AND CAST(D.DeliveryPromise AS date) = CAST(GETDATE() + 1 AS date)
                    AND D.StatusID < 4
                    AND PE.DeletedOn IS NULL
                    AND PE.Status = 1
                    AND D.OrderTypeOriginID <> 6
                    AND DT.ProductID <> 5606

                UPDATE DT
                SET
                    DT.UnitPrice   = CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END,
                    DT.Total       = DT.Quantity * (CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END),
                    DT.TaxPerc     = ROUND(PRO.TaxPerc, 2, 0),
                    DT.ClaveUnidad = PRO.ClaveUnidad
                FROM docDocumentOrderCayal D
                INNER JOIN orgCustomer C
                    ON D.BusinessEntityID = C.BusinessEntityID
                INNER JOIN docDocumentItemOrderCayalFinalProduction DT
                    ON D.OrderDocumentID = DT.DocumentID
                INNER JOIN orgProductCustomerTypeSalePrice P
                    ON DT.ProductID = P.ProductID
                INNER JOIN orgProduct PRO
                    ON DT.ProductID = PRO.ProductID
                LEFT JOIN orgProductSalePriceEspecial PE
                    ON C.BusinessEntityID = PE.BusinessEntityID
                   AND P.ProductID = PE.ProductID
                WHERE
                    P.CustomerTypeID = C.CustomerTypeID
                    AND CAST(D.DeliveryPromise AS date) = CAST(GETDATE() + 1 AS date)
                    AND D.StatusID < 4
                    AND PE.DeletedOn IS NULL
                    AND PE.Status = 1
                    AND D.OrderTypeOriginID <> 6
                    AND DT.ProductID <> 5606
                    
                UPDATE DT
                SET
                    DT.UnitPrice   = CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END,
                    DT.Total       = DT.Quantity * (CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END),
                    DT.TaxPerc     = ROUND(PRO.TaxPerc, 2, 0),
                    DT.ClaveUnidad = PRO.ClaveUnidad
                FROM docDocumentOrderCayal D
                INNER JOIN orgCustomer C
                    ON D.BusinessEntityID = C.BusinessEntityID
                INNER JOIN docDocumentItemOrderCayalExtra DT
                    ON D.OrderDocumentID = DT.DocumentID
                INNER JOIN orgProductCustomerTypeSalePrice P
                    ON DT.ProductID = P.ProductID
                INNER JOIN orgProduct PRO
                    ON DT.ProductID = PRO.ProductID
                LEFT JOIN orgProductSalePriceEspecial PE
                    ON C.BusinessEntityID = PE.BusinessEntityID
                   AND P.ProductID = PE.ProductID
                WHERE
                    P.CustomerTypeID = C.CustomerTypeID
                    AND CAST(D.DeliveryPromise AS date) = CAST(GETDATE() + 1 AS date)
                    AND D.StatusID < 4
                    AND PE.DeletedOn IS NULL
                    AND PE.Status = 1
                    AND D.OrderTypeOriginID <> 6
                    AND DT.ProductID <> 5606
                """
        self.comando_sql(sql)

    def actualizar_precios_pedido(self, order_document_id):
        sql = """
                DECLARE @StatusID INT =
                (
                    SELECT TOP 1 StatusID
                    FROM docDocumentOrderCayal
                    WHERE OrderDocumentID = @OrderDocumentID
                );
                
                IF @StatusID < 4
                BEGIN
                    UPDATE DT
                    SET
                        DT.UnitPrice   = CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END,
                        DT.Total       = DT.Quantity * (CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END),
                        DT.TaxPerc     = ROUND(PRO.TaxPerc, 2, 0),
                        DT.ClaveUnidad = PRO.ClaveUnidad
                    FROM docDocumentOrderCayal D
                    INNER JOIN orgCustomer C
                        ON D.BusinessEntityID = C.BusinessEntityID
                    INNER JOIN docDocumentItemOrderCayal DT
                        ON D.OrderDocumentID = DT.DocumentID
                    INNER JOIN orgProductCustomerTypeSalePrice P
                        ON DT.ProductID = P.ProductID
                    INNER JOIN orgProduct PRO
                        ON DT.ProductID = PRO.ProductID
                    LEFT JOIN orgProductSalePriceEspecial PE
                        ON C.BusinessEntityID = PE.BusinessEntityID
                       AND P.ProductID = PE.ProductID
                    WHERE
                        P.CustomerTypeID = C.CustomerTypeID
                        AND D.OrderDocumentID = @OrderDocumentID
                        AND PE.DeletedOn IS NULL
                        AND PE.Status = 1
                        AND D.OrderTypeOriginID <> 6
                        AND DT.ProductID <> 5606
                        ;
                
                    UPDATE DT
                    SET
                        DT.UnitPrice   = CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END,
                        DT.Total       = DT.Quantity * (CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END),
                        DT.TaxPerc     = ROUND(PRO.TaxPerc, 2, 0),
                        DT.ClaveUnidad = PRO.ClaveUnidad
                    FROM docDocumentOrderCayal D
                    INNER JOIN orgCustomer C
                        ON D.BusinessEntityID = C.BusinessEntityID
                    INNER JOIN docDocumentItemOrderCayalFinalProduction DT
                        ON D.OrderDocumentID = DT.DocumentID
                    INNER JOIN orgProductCustomerTypeSalePrice P
                        ON DT.ProductID = P.ProductID
                    INNER JOIN orgProduct PRO
                        ON DT.ProductID = PRO.ProductID
                    LEFT JOIN orgProductSalePriceEspecial PE
                        ON C.BusinessEntityID = PE.BusinessEntityID
                       AND P.ProductID = PE.ProductID
                    WHERE
                        P.CustomerTypeID = C.CustomerTypeID
                        AND D.OrderDocumentID = @OrderDocumentID
                        AND PE.DeletedOn IS NULL
                        AND PE.Status = 1
                        AND D.OrderTypeOriginID <> 6
                        AND DT.ProductID <> 5606
                        ;
                
                    UPDATE DT
                    SET
                        DT.UnitPrice   = CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END,
                        DT.Total       = DT.Quantity * (CASE WHEN PE.SalePrice IS NULL THEN P.SalePrice ELSE PE.SalePrice END),
                        DT.TaxPerc     = ROUND(PRO.TaxPerc, 2, 0),
                        DT.ClaveUnidad = PRO.ClaveUnidad
                    FROM docDocumentOrderCayal D
                    INNER JOIN orgCustomer C
                        ON D.BusinessEntityID = C.BusinessEntityID
                    INNER JOIN docDocumentItemOrderCayalExtra DT
                        ON D.OrderDocumentID = DT.DocumentID
                    INNER JOIN orgProductCustomerTypeSalePrice P
                        ON DT.ProductID = P.ProductID
                    INNER JOIN orgProduct PRO
                        ON DT.ProductID = PRO.ProductID
                    LEFT JOIN orgProductSalePriceEspecial PE
                        ON C.BusinessEntityID = PE.BusinessEntityID
                       AND P.ProductID = PE.ProductID
                    WHERE
                        P.CustomerTypeID = C.CustomerTypeID
                        AND D.OrderDocumentID = @OrderDocumentID
                        AND PE.DeletedOn IS NULL
                        AND PE.Status = 1
                        AND D.OrderTypeOriginID <> 6
                        AND DT.ProductID <> 5606
                        ;
                END
                """
        self.comando_sql(sql,[('@OrderDocumentID', order_document_id)])

    def descontinuar_precio_especial(self, id, usuario_id):
        self.comando_sql("""
        	UPDATE orgProductSalePriceEspecial SET 
        		DeletedBy=@UsuarioID,
        		DeletedOn = GETDATE(),
        		Status = 2
        	WHERE ID = @ID
        	""", [('@UsuarioID', usuario_id), ('@ID', id)])

    def descontinuar_precios_especiales_fecha(self, fecha=None):
        fecha = str(fecha) if fecha else str(self.fecha_corta_hoy())
        tabla = self.buscar_tabla("""
            SELECT ID
            FROM orgProductSalePriceEspecial
            WHERE CAST(FinalDate as date) = CAST(@Fecha as date) 
                AND Status = 1
        """, [('@Fecha', fecha)])

        if tabla.Rows.Count == 0:
            return

        for reg in tabla.Rows:
            id = reg['ID']
            self.descontinuar_precio_especial(id, 90) # usuario sistema

    def activar_precios_especiales_hoy(self):
        hoy = str(self.fecha_corta_hoy())

        tabla = self.buscar_tabla("""
            SELECT ID
            FROM orgProductSalePriceEspecial
            WHERE CAST(BeginingDate as date) <= CAST(@Fecha as date)
            AND Status = 0
        """, [('@Fecha', hoy)])

        if tabla.Rows.Count == 0:
            return

        for reg in tabla.Rows:
            id = reg['ID']
            self.comando_sql("""
                        UPDATE orgProductSalePriceEspecial SET 
                            Status = 1,
                            DateAffectation = GETDATE(),
                            AffectationUserID = @UsuarioID  
                        WHERE ID = @ID
                        """, [('@UsuarioID', 90), ('@ID', id)])


    def actualiza_folio_documento(self, documento, modulo):
        sql = """
            UPDATE docDocument SET FolioPrefix=(SELECT Serie FROM engDocumentFolio WHERE ModuleID = @modulo),
									Folio=(SELECT MAX(dbo.VAL(ISNULL([Folio]+1, 0))) FROM docDocument WHERE ModuleID = @modulo)
			WHERE DocumentID=@documento
            """
        self.comando_sql(sql,[('@documento', documento),('@modulo', modulo)])

    def es_remision(self, documento):
        sql = """
            DECLARE @IDEmpresa INT = (SELECT BusinessEntityID FROM docDocument WHERE DocumentID = @documento)
            DECLARE @DocFormaPago NVARCHAR(10) = (SELECT FormaPago FROM docDocumentCFD WHERE DocumentID = @documento)
            DECLARE @Ruta INT = (SELECT CASE WHEN X.BusinessEntityDepotID != 0 THEN A.ZoneID ELSE C.ZoneID END ZoneID  
                                FROM docDocument D INNER JOIN
                                    docDocumentExtra X ON D.DocumentID = X.DocumentID INNER JOIN
                                    orgCustomer C ON D.BusinessEntityID = C.BusinessEntityID LEFT JOIN
                                    orgDepot A ON X.BusinessEntityDepotID = A.DepotID
                                WHERE D.DocumentID = @documento)

            IF @IDEmpresa <> 8179
                BEGIN
                IF NOT EXISTS(SELECT CustomerID FROM docDocumentExt WHERE IDExtra=@documento) 
                    BEGIN INSERT INTO docDocumentExt (IDExtra,CustomerID) VALUES (@documento,@IDEmpresa) END
                ELSE
                    BEGIN UPDATE docDocumentExt SET CustomerID=@IDEmpresa WHERE IDExtra=@documento END
                    
                UPDATE docDocument SET BusinessEntityID=8179, chkCustom1=1, Custom3=@Ruta WHERE DocumentID=@documento
                
                UPDATE docDocumentCFD SET ReceptorUsoCFDI='S01',MetodoPago='PUE',
                                            FormaPago=(CASE WHEN @DocFormaPago NOT IN('28','04') THEN '01' ELSE @DocFormaPago END)
                        WHERE DocumentID=@documento
                END
    		"""
        self.comando_sql(sql,[('@documento', documento)])
    
    def es_factura(self, documento):

        sql =  """
            DECLARE @IDEmpresa INT = (SELECT BusinessEntityID FROM docDocument WHERE DocumentID = @documento)
            SELECT CayalCustomerTypeID FROM [dbo].[zvwBuscarInfoCliente-BusinessEntityID](@IDEmpresa)
            """
        resultado = self.buscar_tabla(sql,[('@documento', documento)])

        # si el cliente al que le pertenece el documento no tiene datos de facturacion entonces el documento debe ser remision
        
        if int(resultado.Rows[0]['CayalCustomerTypeID']) in (0,1):
            self.es_remision(documento)
        else:
            sql = """
                DECLARE @IDEmpresa INT = (SELECT BusinessEntityID FROM docDocument WHERE DocumentID = @documento)
                DECLARE @DocFormaPago NVARCHAR(10) = (SELECT FormaPago FROM docDocumentCFD WHERE DocumentID = @documento)
                DECLARE @Ruta INT = (SELECT CASE WHEN X.BusinessEntityDepotID != 0 THEN A.ZoneID ELSE C.ZoneID END ZoneID  
                                    FROM docDocument D INNER JOIN
                                        docDocumentExtra X ON D.DocumentID = X.DocumentID INNER JOIN
                                        orgCustomer C ON D.BusinessEntityID = C.BusinessEntityID LEFT JOIN
                                        orgDepot A ON X.BusinessEntityDepotID = A.DepotID
                                    WHERE D.DocumentID = @documento)

                IF NOT EXISTS(SELECT CustomerID FROM docDocumentExt WHERE IDExtra=@documento) 
                    BEGIN INSERT INTO docDocumentExt (IDExtra,CustomerID) VALUES (@documento,0) END
                ELSE
                    BEGIN UPDATE docDocumentExt SET CustomerID=0 WHERE IDExtra=@documento END
                
                UPDATE docDocument SET Custom3=@Ruta WHERE DocumentID=@documento
                """
            self.comando_sql(sql,[('@documento', documento)])
        
    def documento_tiene_sucursal(self, documento):
        sql = """
            SELECT DepotID 
            FROM orgDepot WHERE DeletedOn IS NULL AND BusinessEntityID = 
                (SELECT BusinessEntityID FROM docDocument WHERE DocumentID=@documento)
            """
        resultado = self.buscar_tabla(sql,[('@documento', documento)])
        return True if resultado.Rows.Count > 0 else False

    def cliente_tiene_sucursales_o_direcciones_adicionales(self, business_entity_id):
        resultado_sucursales = self.buscar_tabla('SELECT DepotID FROM orgDepot WHERE BusinessEntityID =  @cliente AND DeletedOn IS NULL',
                                      [('@cliente', business_entity_id)])

        resultado_direcciones = self.buscar_tabla("""
                                SELECT AddressDetailID 
                                FROM orgAddress
                                WHERE BusinessEntityID =  @cliente AND DeletedOn IS NULL AND AddressTypeID <> 1
                                                  """,
                                      [('@cliente', business_entity_id)])

        return True if resultado_direcciones.Rows.Count > 0 or resultado_sucursales.Rows.Count > 0 else False

    def buscar_documentos_pendientes_ccws(self, usuario_id):
        sql = """
            SELECT D.BusinessEntityID, D.DocumentID, D.FolioPrefix, D.Folio, E.OfficialName, C.ZoneID, 
			D.chkCustom1, CFD.CFDStatusID, dbo.Funcion_separar_por_columnas(D.Comments,1,';') Ccws, D.Comments, D.Total
            FROM docDocument D INNER JOIN
                engUser U ON D.Custom4=U.UserName INNER JOIN
                orgBusinessEntity E ON D.BusinessEntityID = E.BusinessEntityID INNER JOIN
                orgCustomer C ON E.BusinessEntityID = C.BusinessEntityID INNER JOIN
                docDocumentCFD CFD ON D.DocumentID = CFD.DocumentID
            WHERE D.CancelledOn IS NULL AND D.DeletedOn IS NULL AND D.ExportID=0 AND D.ModuleID=21 AND U.UserID=@usuario_id
                AND D.OrderDocumentID = 0
            
            UNION ALL
            
            SELECT D.BusinessEntityID, D.DocumentID, D.FolioPrefix, D.Folio, E.OfficialName, C.ZoneID, 
                D.chkCustom1, CFD.CFDStatusID, dbo.Funcion_separar_por_columnas(D.Comments,1,';') Ccws, D.Comments, D.Total
            FROM docDocument D INNER JOIN
                engUser U ON D.CreatedBy=U.UserID INNER JOIN
                orgBusinessEntity E ON D.BusinessEntityID = E.BusinessEntityID INNER JOIN
                orgCustomer C ON E.BusinessEntityID = C.BusinessEntityID INNER JOIN
                docDocumentCFD CFD ON D.DocumentID = CFD.DocumentID
            WHERE D.CancelledOn IS NULL AND D.DeletedOn IS NULL AND D.ExportID=0 AND D.ModuleID=21 AND U.UserID=@usuario_id
            AND D.OrderDocumentID = 0
            """
        return self.buscar_tabla(sql, [('@usuario_id', usuario_id)])
    
    def buscar_documentos_pendientes_sistema_pedidos_cayal(self, user_id):
        
        sql = """
            SELECT D.DocumentID
            FROM docDocument D INNER JOIN
                docDocumentCFD CFD ON D.DocumentID = CFD.DocumentID 
            WHERE ISNULL(CFD.CFDStatusID,0) = 0
            AND D.ModuleID = 21
            AND D.CancelledOn IS NULL
            AND D.DeletedOn IS NULL
            AND ISNULL(CFD.UserID,0) = 0
            AND SentInvoiceUserID = @usuario_id
            AND  D.ExportID <>1
            AND Cast(GETDATE() as date) = Cast(D.CreatedOn as date)
        """
        return self.buscar_tabla(sql, [('@usuario_id', user_id)])

    def indices_elementos_duplicados(self, lista):
        return [i for i, elemento in enumerate(lista) if lista.count(elemento) > 1]

    def folios_duplicados_tabla_documentos_ccws(self, tabla_documentos):
        folios_documentos_contpaqi = [reg['Folio'] for reg in tabla_documentos.Rows]
        folios_documentos_ccws = [reg['Ccws'] for reg in tabla_documentos.Rows]
        id_documentos_contpaqi = [reg['DocumentID'] for reg in tabla_documentos.Rows]
        
        duplicados_folios_contpaqi = self.indices_elementos_duplicados(folios_documentos_contpaqi)
        duplicados_folios_ccws = self.indices_elementos_duplicados(folios_documentos_ccws)
        
        indices_duplicados = [x for x in duplicados_folios_contpaqi] + [x for x in duplicados_folios_ccws]
        
        duplicados = list(set(indices_duplicados))
        
        documentos_descartados = []

        if len(duplicados) > 0:
            
            for idx in duplicados:
                document_id = id_documentos_contpaqi[idx]
                documentos_descartados.append(int(document_id))
                self.comando_sql('UPDATE docDocument SET CancelledOn = GETDATE(), CancelledBy = 90 WHERE DocumentID = @documento',[('@documento',document_id)])
        
        return documentos_descartados

    def productos_con_zero_cantidad(self, documento):

        sql = 'SELECT Count(DocumentItemID) Productos FROM docDocumentItem WHERE ISNULL(Quantity,0) = 0 AND DocumentID = @documento'
        resultado = self.buscar_tabla(sql, [('@documento', documento)])
        
        return True if int(resultado.Rows[0]['Productos']) > 0 else False

    def eliminar_suspencion_crediticia(self, business_entity_id):
        sql = """
                -- eliminacion de tabla de credito
                DELETE FROM zvwStatusCreditoCayal WHERE IDEmpresa = @BusinessEntityID
                
                INSERT INTO zvwBitacoraCambiosClientesT
                    (Fecha, Cliente, Incidencia, ValorAnterior, ValorNuevo, Ruta, Usuario)
                SELECT TOP (1)
                    GETDATE(),
                    E.OfficialName,
                    'ELIMINACION DE SUSPENSIÓN CREDITICIA',
                    'ELIMINACION DE SUSPENSIÓN CREDITICIA',
                    'ELIMINACION DE SUSPENSIÓN CREDITICIA',
                    Z.ZoneName,
                    'SISTEMA'
                FROM    orgBusinessEntity E
                JOIN    orgCustomer      C ON C.BusinessEntityID = E.BusinessEntityID
                JOIN    orgZone          Z ON Z.ZoneID           = C.ZoneID
                WHERE   E.BusinessEntityID = @BusinessEntityID
                AND C.DeletedOn IS NULL AND Z.DeletedOn IS NULL
                ORDER BY E.BusinessEntityID;  -- o el campo que tenga más sentido
                
                -- comentario crediticio
                UPDATE orgCustomer SET 
                ComentarioCredito = 'SI EXCEDE LO AUTORIZADO, TIENE QUE PAGAR LA DIFERENCIA' WHERE BusinessEntityID = @BusinessEntityID
                
                -- autorizacion credito en super
                UPDATE orgBusinessEntity SET Custom4 = 1 WHERE BusinessEntityID = @BusinessEntityID
            """
        self.comando_sql(sql,[('@BusinessEntityID',business_entity_id)])

    def obtener_info_documento(self, document_id):
        return self.buscar_tabla(
            'select * from  [dbo].[zvwBuscarInfoDocumentoCayal-DocumentID](@Documento)',
            [('@Documento', document_id)])

    def obtener_info_cliente(self, business_entity_id):
        return self.buscar_tabla(
            'SELECT * FROM [dbo].[zvwBuscarInfoCliente-BusinessEntityID](@BusinessEntityID)',
            [('@BusinessEntityID', business_entity_id)])

    def validar_credito_documento_cliente(self, business_entity_id=0, documento=0, comentarios_documento=None, total_documento=0):

        info_documento = self.buscar_tabla(
            'select BusinessEntityID, Comments, Total, CFDStatusID from  [dbo].[zvwBuscarInfoDocumentoCayal-DocumentID](@Documento)',
            [('@Documento',documento)])
        
        business_entity_id = info_documento.Rows[0]['BusinessEntityID']
        comentarios_documento = info_documento.Rows[0]['Comments']
        total_documento = info_documento.Rows[0]['Total']
        status_cfdi = info_documento.Rows[0]['CFDStatusID']

        if status_cfdi == 1:
            return
        
        info_cliente = self.buscar_tabla('SELECT * FROM [dbo].[zvwBuscarInfoCliente-BusinessEntityID](@BusinessEntityID)',[('@BusinessEntityID',business_entity_id)])
        
        credito_autorizado = float(info_cliente.Rows[0]['AuthorizedCredit'])
        ruta = int(info_cliente.Rows[0]['ZoneID'])
        
        if credito_autorizado > 0 and ruta == 1040:
            # revisa el status de credito bloqueado del clientes
            bloqueo_crediticio = int(info_cliente.Rows[0]['CreditBlock'])
            
            if bloqueo_crediticio == 1:
                tabla_credito = self.buscar_tabla('SELECT * FROM zvwStatusCreditoCayal WHERE IDEmpresa = @BusinessEntityID',[('@BusinessEntityID',business_entity_id)])
                    
                # si la tabla tiene registro el cliente esta bloqueado crediticiamente
                if tabla_credito.Rows.Count > 0:
                    fecha_alta_bd = tabla_credito.Rows[0]['FechaAlta']
                        
                    fecha_alta = self.fecha_corta(fecha_alta_bd)
                    fecha_hoy = self.fecha_corta_hoy()
                        
                    # si aplica elimina la restriccion crediticia
                    if fecha_hoy >= fecha_alta:
                        self.eliminar_suspencion_crediticia(business_entity_id)
                        
                comentario_crediticio = '--NO TIENE CRÉDITO SU COMPRA ES DE CONTADO.-- '
                comentario = '{0} {1}'.format(comentario_crediticio,comentarios_documento)
                self.comando_sql('UPDATE docDocument SET Comments = @comentario WHERE DocumentID = @documento',[('@comentario',comentario),('@documento',documento)])
                    
            else:
                # segun el monto restante del credito del cliente realiza la afectacion en el documento
                    
                # credito restante considera el documento actual
                credito_restante = float(info_cliente.Rows[0]['RemainingCredit'])
                debe = credito_autorizado - credito_restante
                    
                if credito_restante > 0:
                    # agrega el comentario que el cliente SI tiene credito disponible
                    comentario_crediticio = '--DEBE: {0}. CRÉDITO DISPONIBLE: {1}-- '.format(debe, credito_restante)
                    comentario = '{0} {1}'.format(comentario_crediticio,comentarios_documento)
                    self.comando_sql('UPDATE docDocument SET Comments = @comentario WHERE DocumentID = @documento',[('@comentario',comentario),('@documento',documento)])
                else:
                    credito_restante_real = credito_restante + total_documento
                    
                    # caso sin credito
                    if credito_restante_real <= 0:
                        comentario_crediticio = '--NO TIENE CRÉDITO SU COMPRA ES DE CONTADO.-- '
                        comentario = '{0} {1}'.format(comentario_crediticio,comentarios_documento)
                        self.comando_sql('UPDATE docDocument SET Comments = @comentario WHERE DocumentID = @documento',[('@comentario',comentario),('@documento',documento)])
                        
                    # caso credito parcial
                    elif credito_restante_real > 0 and credito_restante_real < total_documento:
                        obligatorio = total_documento - credito_restante_real
                        
                        comentario_crediticio = '--DEBE PAGAR OBLIGATORIAMENTE: {0}-- '.format(obligatorio)
                        comentario = '{0} {1}'.format(comentario_crediticio,comentarios_documento)
                        self.comando_sql('UPDATE docDocument SET Comments = @comentario WHERE DocumentID = @documento',[('@comentario',comentario),('@documento',documento)])
                        
                    # caso credito exacto al credito solicitado
                    elif credito_restante_real > 0 and credito_restante_real == total_documento:
                        comentario_crediticio = '--DEBE: {0}. CRÉDITO DISPONIBLE: {1}-- '.format(debe, 0)
                        comentario = '{0} {1}'.format(comentario_crediticio,comentarios_documento)
                        self.comando_sql('UPDATE docDocument SET Comments = @comentario WHERE DocumentID = @documento',[('@comentario',comentario),('@documento',documento)])

    def insertar_registro_de_oferta(self, tipo_oferta, documento, document_item_id, product_id, precio, cantidad, total, precio_oferta):
        sql = """
            INSERT INTO zvwProductosConDescuentoCayal(DocumentID,DocumentItemID,ProductID,Precio,Cantidad,Total,PrecioOferta,CantidadOferta,TotalOferta,TipoOfertaID,ComentarioNota,Descuento)
						VALUES(@Documento,@DocumentItemID,@ProductID,@Precio,@Cantidad,@Total,@PrecioOferta,@Cantidad,ROUND(@Cantidad*@PrecioOferta,2,1),@TipoOferta,
								CASE
                                WHEN @TipoOferta = 1 THEN '(OFERTA SEMANAL '+CAST(ROUND(@Precio,2,1) AS NVARCHAR)+')'
                                WHEN @TipoOferta = 2 THEN '(OFERTA LIMITADA '+CAST(ROUND(@Precio,2,1) AS NVARCHAR)+')'
                                WHEN @TipoOferta = 6 THEN '(DESC 5% DE: '+CAST(ROUND(@Precio,2,1) AS NVARCHAR)+' A '+
                                                            CAST(ROUND(@PrecioOferta,2,1) AS NVARCHAR)+')'
								WHEN @TipoOferta = 7 THEN '(OFERTA POR VOLUMEN '+CAST(ROUND(@Precio,2,1) AS NVARCHAR)+')'
									
                                    END,ROUND(@Total-@Cantidad*@PrecioOferta,2,1))
            """
        self.comando_sql(sql,[('@Documento',documento),
                              ('@DocumentItemID',document_item_id),
                              ('@ProductID',product_id),
                              ('@Precio',precio),
                              ('@Cantidad',cantidad),
                              ('@Total',total),
                              ('@PrecioOferta',precio_oferta),
                              ('@TipoOferta',tipo_oferta)])
    
    def marcar_documento_ofertado(self, documento, monto_descuento):
        sql = """
            DECLARE @monto_actual decimal = (SELECT ISNULL(CAST(DescuentoCayal AS decimal(20, 3)),0) FROM docDocument WHERE DocumentID = @documento)
            UPDATE docDocument SET ConDescuentoCayal = 1, DescuentoCayal = @monto_actual + @monto_descuento WHERE DocumentID = @documento 
            """
        if monto_descuento > 0:
            self.comando_sql(sql, [('@monto_descuento', self.redondear_a_moneda(monto_descuento)),('@documento', documento)])

    def buscar_partidas_documento(self, documento):
        return self.buscar_tabla('SELECT * FROM [dbo].[zvwBuscarPartidasDocumentoCayal-DocumentID](@documento)',[('@documento',documento)])

    def buscar_productos_ofertados(self):
        sql = 'SELECT ProductID FROM zvwProductosOfertadosCayal'
        resultado = self.buscar_tabla(sql)
        productos_ofertados = [producto['ProductID'] for producto in resultado.Rows]

        return productos_ofertados

    def buscar_partidas_sin_oferta_documento(self, documento):
        sql = """
            SELECT DT.UnitPrice, DT.ProductID, DT.Quantity, DT.Total, DT.DocumentItemID, P.TipoDeLinea
			FROM docDocument D INNER JOIN 
				docDocumentItem DT ON D.DocumentID=DT.DocumentID LEFT OUTER JOIN
				zvwProductosOfertadosCayal O ON O.ProductID=DT.ProductID INNER JOIN
				orgProduct P ON DT.ProductID=P.ProductID LEFT OUTER JOIN
				zvwProductosConDescuentoCayal PC ON DT.DocumentItemID=PC.DocumentItemID
			WHERE DT.DeletedOn IS NULL AND ProductTypeID<>3
					AND DT.DocumentID=@documento AND PC.DocumentItemID IS NULL
            """
        return self.buscar_tabla(sql,[('@documento',documento)])

    def oferta_empleados_cayal(self, partida, documento, productos_ofertados):

        # info necesaria para la afectacion
        document_item_id = partida['DocumentItemID']
        precio = float(partida['UnitPrice'])
        product_id = partida['ProductID']
        cantidad = partida['Quantity']
        total = partida['Total']
        tipo_linea = int(partida['TipoDeLinea'])
            
        # descuento del producto
        descuento_partida = 0
            
        # script de actualizacion en bd del precio del producto
        sql = """ 
            UPDATE docDocumentItem SET UnitPrice = CAST(Round(@PrecioOferta,2,0) as decimal(18,2)),
                Total= CAST(Round(@PrecioOferta,2,0) as decimal(18,2)) * Quantity
            WHERE DocumentItemID = @DocumentItemID
            """
            
        # valida que el producto sea tipo de linea 0
        if tipo_linea == 0 and product_id not in productos_ofertados:
            nuevo_precio = float(precio*0.95)
            descuento_partida = precio - nuevo_precio
            
            self.comando_sql (sql, [('@DocumentItemID',document_item_id),('@PrecioOferta',nuevo_precio)])
            self.insertar_registro_de_oferta(6, documento, document_item_id, product_id, precio, cantidad, total, nuevo_precio)
            
        return descuento_partida

    def aplicar_ofertas_documento(self, documento, ruta_id, business_entity_id = None):

        products_ofertados = self.buscar_productos_ofertados()
        
        # descuento 5% empleado --------------------------------------------------------
        if ruta_id == 1040:
            
            productos_sin_oferta = self.buscar_partidas_sin_oferta_documento(documento)
            descuento_empleado = 0
            
            if productos_sin_oferta.Rows.Count > 0:
                for producto in productos_sin_oferta.Rows:
                    descuento_producto = self.oferta_empleados_cayal(producto, documento, products_ofertados)
                    descuento_empleado += descuento_producto
                
            self.marcar_documento_ofertado(documento, descuento_empleado)

        # oferta semanal --------------------------------------------------------------
        productos_sin_oferta = self.buscar_partidas_sin_oferta_documento(documento)
        descuento_semanal = 0
        
        if productos_sin_oferta.Rows.Count > 0:

            for producto in productos_sin_oferta.Rows:
                descuento_producto = self.oferta_semanal(producto, documento)
                descuento_semanal += descuento_producto

            self.marcar_documento_ofertado(documento, descuento_semanal)    
            
    def oferta_semanal(self, partida, documento):

        document_item_id = partida['DocumentItemID']

        # consulta el descuento acumulado por oferta semanal en los productos del documento
        sql = """
                SELECT ISNULL((OD.PrecioAnteriorV - OD.PrecioOferta) * DT.Quantity,0) Descuento,
                    DT.ProductID, OD.PrecioAnteriorV, OD.PrecioOferta, DT.DocumentItemID, DT.Quantity, DT.Total, OC.TipoOferta
                FROM docDocument D INNER JOIN
                    docDocumentItem DT ON D.DocumentID = DT.DocumentID INNER JOIN
                    orgCustomer C ON D.BusinessEntityID = C.BusinessEntityID INNER JOIN
                    zvwProductosOfertadosCayal OC ON DT.ProductID = OC.ProductID INNER JOIN
                    zvwOfertasCayalDetalle OD ON  OC.DocumentID = OD.DocumentID
                WHERE DT.DocumentItemID = @DocumentItemID 
                    AND DT.DeletedON IS NULL AND C.CustomerTypeID = OD.Lista AND OD.ProductID = DT.ProductID
                    AND OC.TipoOferta IN (1,2)
            """
        resultado = self.buscar_tabla(sql,[('@DocumentItemID', document_item_id)])

        descuento_partida = 0

        if resultado.Rows.Count > 0:
            descuento_partida = resultado.Rows[0]['Descuento']
            product_id = partida['ProductID']
            cantidad = partida['Quantity']
            total = partida['Total']
            precio = resultado.Rows[0]['PrecioAnteriorV']
            nuevo_precio = resultado.Rows[0]['PrecioOferta']
            tipo_oferta = int(resultado.Rows[0]['TipoOferta'])

            self.insertar_registro_de_oferta(tipo_oferta, documento, document_item_id, product_id, precio, cantidad, total, nuevo_precio)   

        return descuento_partida    
    
    def redondear_a_moneda(self, valor):
        # Redondear hacia arriba a dos decimales
        valor_redondeado = self.redondear_hacia_arriba(valor, 2)
        return valor_redondeado

    def redondear_hacia_arriba(self, valor, decimales):
        factor = 10 ** decimales
        valor_redondeado = System.Math.Ceiling(valor * factor) / factor
        return valor_redondeado
    
    def redondear_cantidad(self, cantidad):
        return Decimal.Round(cantidad, 2)

    def buscar_nombre_usuario(self, user_id):
        return self.buscar_valor('SELECT UserName FROM engUser WHERE UserID = @UserID',[('@UserID', user_id)])

    def validar_usuarios_contpaq(self, usuario_id):
	
        hostname = self.obtener_hostname()
        
        info_usuario = self.buscar_tabla('SELECT UserName, UserGroupID FROM engUser WHERE UserID = @UserID',[('@UserID', usuario_id)])
        grupo_usuario = info_usuario.Rows[0]['UserGroupID']
        nombre_usuario = info_usuario.Rows[0]['UserName']
        mensaje_cierre = 'El usuario {0} no está autorizado para iniciar sesión en el equipo actual, la Instancia de Contpaq se cerrará.'.format(nombre_usuario)
        
        equipos_permitidos_cobranza = ['CAYAL-LAPMULTI','CAYAL-AUXADMIN','CCAYAL', 'CAYAL-AUXCOB','CAYAL-SISTEMAS']
        
        equipos_permitidos_cajeros = ['CAYAL-TIMBRAM1', 'CAYAL-TIMBRAM2', 'CAYAL-CAJAMINI2', 'CAYAL-CAJAMINI1', 'CCAYAL', 'CAYAL-JEFEADMIVO',
                                        'CAYAL-CAPTURAMAY1', 'CAYAL-MAYORCAJ4', 'CAYAL-MAYORCAJ5', 'CAYAL-SISTEMAS', 'CAYAL-AUXCOB', 'CAYAL-JFEADMIVO']
        
        if grupo_usuario == 11 and hostname not in equipos_permitidos_cajeros:
            # cierra todas las instancias de comercial
            self.mostrar_mensaje(mensaje_cierre)
            self.cerrar_todas_instancias_contapi_comercial()
            
        if grupo_usuario == 24 and hostname not in equipos_permitidos_cobranza:
            # cierra todas las instancias de comercial
            self.mostrar_mensaje(mensaje_cierre)
            self.cerrar_todas_instancias_contapi_comercial()

    def horario_cierre_cayal(self):
        hoy = self.fecha_hoy_con_hora()
        dia = hoy.weekday() # 0 lunes, 6 domingo 
        
        # condiciona la ejecucion de este script a  la horas mas cercanas al cierre del negocio
        return True if dia == 6 and self.minutos_faltantes_hora(14) <= 5 or dia != 6 and self.minutos_faltantes_hora(21) <= 5 else False

    def descontinuar_ofertas(self, usuario_id, documento_ofertado = None, fecha_baja_oferta = None, descontinuar_al_cierre = None):
        if documento_ofertado:
            documentos_ofertados = self.buscar_tabla(""" 
                    SELECT DocumentID, CAST(FechaBaja as Date) FechaBaja
                    FROM zvwOfertasCayal
                    WHERE Status = 1 AND TipoOferta in (1, 2, 4) AND DocumentID = @Documento
                """, [('@Documento', documento_ofertado)])
        else:
            documentos_ofertados = self.buscar_tabla(""" 
                    SELECT DocumentID, CAST(FechaBaja as Date) FechaBaja
                    FROM zvwOfertasCayal
                    WHERE Status = 1 AND TipoOferta in (1, 2, 4) -- ofertas semanal, limitada, dia
                """)
            
        # variable de control
        descontinuar = True
        fecha_hoy = self.fecha_corta_hoy()

        if descontinuar_al_cierre == True:
            if not self.horario_cierre_cayal():
                descontinuar = False
                
        if descontinuar:
            
            for reg in documentos_ofertados.Rows:
                documento = reg['DocumentID']
                
                # si no se definio fecha de baja de la oferta asume que es un documento a descontinuar en automatico
                if not fecha_baja_oferta:
                    fecha_baja_oferta_bd = reg['FechaBaja']
                    fecha_baja_oferta_documento = self.fecha_bd_a_fecha_corta(fecha_baja_oferta_bd)
                else:
                    fecha_baja_oferta_documento = fecha_baja_oferta

                # determina si es candidata a descontinuar
                if fecha_hoy >= fecha_baja_oferta_documento:
                    
                    detalle_productos_ofertados = self.buscar_tabla("""
                            SELECT OFE.ProductID, OFE.PrecioAnterior, OFE.Lista, P.SalePrice PrecioActual
                            FROM zvwOfertasCayalDetalle OFE INNER JOIN
                                orgProductCustomerTypeSalePrice P ON OFE.ProductID = P.ProductID AND OFE.Lista = P.CustomerTypeID
                                WHERE DocumentID =  @documento
                            """, [('@documento', documento)])
                    
                    for reg in detalle_productos_ofertados.Rows:
                        producto = reg['ProductID']
                        precio_anterior = reg['PrecioAnterior']
                        lista = reg ['lista']
                        precio_actual = reg['PrecioActual']
        
                        #compara el precio actual vs el precio anteior del articulo para saber si se cambia o no el precio
        
                        if precio_actual < precio_anterior:
                            parametros = [('@ProductID', producto), ('@CustomerTypeID', lista), ('@SalePrice', precio_anterior),
                                        ('@UserID', usuario_id), ('@Texto', 'OFERTA DESCONTINUADA') ]
                            self.comando_sql('EXEC dbo.zvwCambiarPrecioCayal @ProductID, @CustomerTypeID, @SalePrice, @UserID, @Texto', parametros)
                    
                        
                    #Actualiza la tabla de ofertas una vez se termina de recorrer los items del docto 
                    self.comando_sql('UPDATE zvwOfertasCayal SET UsuarioBaja = @UserID, Status = 0, FechaBajaReal = GETDATE() WHERE DocumentID= @Documento',
                                        [('@UserID', usuario_id), ('@Documento', documento)])
    
    
    def normalizar_facturas_globales(self):

        def cancelar_factura_global(factura, folio_fnv, motivo_cancelacion):
    
            self.comando_sql("""
                UPDATE docDocument SET Globalized = 0, DestinationDocumentID = 0 WHERE DestinationDocumentID = @Factura
                UPDATE docDocument SET Comments = @MotivoCancelacion, CancelledOn = GETDATE(), CancelledBy = 90 WHERE DocumentID = @Factura
            """, [("@Factura", factura), ('@MotivoCancelacion', motivo_cancelacion)])
            
            self.mostrar_mensaje("La factura {0} ha sido cancelada".format(folio_fnv))
            

        factura_globales = self.buscar_tabla("""
                SELECT D.DocumentID, ISNULL(FolioPrefix, '') + ISNULL(Folio, '') AS FolioFNV
                FROM docDocument D
                WHERE D.ModuleID=50 AND D.CancelledOn IS NULL AND ISNULL(YearGlobalInfo,0)=0
            """)
        
        for reg in factura_globales.Rows:
            factura_global = reg['DocumentID']
            folio_fnv = reg['FolioFNV']

            sql_ventas = ("""
                        SELECT
                            D.DocumentID, D.Fecha, D.Folio, D.SubTotal, D.Total
                        FROM
                            (
                            SELECT
                                ISNULL(FolioPrefix, '') + ISNULL(Folio, '') AS Folio,
                                DocumentID, Cast(CreatedON as date) Fecha, Total, SubTotal
                            FROM
                                docDocument
                            WHERE
                                DestinationDocumentID = @FacturaGlobal
                            ) D
                        INNER JOIN
                        (
                        SELECT
                            ProductKey
                        FROM
                            docDocumentItem
                        WHERE
                            DocumentID = @FacturaGlobal
                        ) G ON D.Folio = G.ProductKey
                    """)

            buscar_ventas_globalizadas = self.buscar_tabla(sql_ventas, [('@FacturaGlobal', factura_global)])
            documentos = []
            fecha_control = None
            control = 0

            # valida si las ventas tienen fechas iguales y totales distintos a cero
            for venta in buscar_ventas_globalizadas.Rows:
                
                documento = venta['DocumentID']
                folio_documento = venta['Folio']
                total_documento = venta['Total']
                sub_total_documento = venta['SubTotal']

                fecha_documento = self.fecha_bd_a_fecha_corta (venta['Fecha'])
                
                fecha_control = fecha_documento if not fecha_control else fecha_control
                
                if fecha_control != fecha_documento:
                    
                    texto = 'El documento {0} tiene una fecha distinta al resto de los documentos no se puede timbrar {1}'.format(folio_documento, folio_fnv)
                    
                    self.mostrar_mensaje(texto)
                    
                    cancelar_factura_global(factura_global, folio_fnv, motivo_cancelacion=texto)
                    
                    control = 1
                    
                    break

                elif total_documento == 0:
                    
                    texto = 'El total del documento {0} es cero y no se puede timbrar {1} por ello omita el documento e inténtelo de nuevo'.format(folio_documento, folio_fnv)
                    
                    self.mostrar_mensaje(texto)
                    
                    cancelar_factura_global(factura_global, folio_fnv, motivo_cancelacion=texto)
                    
                    control = 1
                    
                    break

                elif sub_total_documento == 0:

                    texto = 'El subtotal del documento {0} es cero y no se puede timbrar {1} por ello omita el documento e inténtelo de nuevo'.format(
                        folio_documento, folio_fnv)

                    self.mostrar_mensaje(texto)

                    cancelar_factura_global(factura_global, folio_fnv, motivo_cancelacion=texto)

                    control = 1

                    break
                else:
                    documentos.append({'documento':documento, 'folio':folio_documento})

            # valida si las ventas no contienen una partida en cero
            if control == 0:
                    
                for documento in documentos:
                        
                    partidas = self.buscar_partidas_documento(documento['documento'])
                        
                    for partida in partidas.Rows:
                        total = partida['SubTotal']
                        if total == 0:

                            texto = 'El documento {0} tiene una partida en cero por tanto {1} no se puede timbrar'.format(documento['folio'], folio_fnv)

                            self.mostrar_mensaje(texto)
                            
                            cancelar_factura_global(factura_global, folio_fnv, motivo_cancelacion=texto)
                            
                            control = 1
                            
                            break
                
            # actualiza los datos necesarios para que la factura se timbre
            if control == 0:
                anualidad = fecha_control.year
                mes = fecha_control.month
                
                clave_mes = self.buscar_valor('SELECT Clave FROM vwcboAnexo20v40_Meses WHERE ID = @Mes', [('@Mes', mes)])
                periodicidad = '01'
                
                self.comando_sql("""
                    UPDATE docDocument SET PeriodicityGlobalInfoID=@Periodicidad,
                                            MonthGlobalInfoID = @Mes,
                                            YearGlobalInfo = @Anualidad 
                    WHERE DocumentID=@Documento

                    """, [('@Periodicidad', periodicidad), ('@Mes', clave_mes), ('@Anualidad', anualidad), ('@Documento', factura_global)])
                self.crear_global_impuestos_ieps_cuota(global_document_id=factura_global)
                self.recalcular_documento(documento=factura_global)
                self.agregar_objeto_impuesto_02(documento=factura_global)
                self.actualizar_totales_factura_global(documento=factura_global)

    def actualizar_totales_factura_global_diario(self, fecha=None):
        """
        Busca facturas globales creadas en una fecha específica y actualiza sus totales.

        :param fecha: La fecha a consultar (formato preferido: 'YYYY-MM-DD').
                      Si es None, usa la fecha actual del servidor SQL.
        """

        # 1. Definir la consulta segura con placeholders
        # (Se utiliza 'GETDATE()' o un placeholder seguro)
        if fecha is None:
            sql = """
                SELECT D.DocumentID
                FROM docDocument D
                WHERE D.ModuleID=50
                    AND D.CancelledOn IS NULL
                    AND CAST(D.CreatedOn as date) = CAST(GETDATE() as date)
            """
            factura_globales = self.buscar_tabla(sql)
        else:
            # Usar un placeholder @Fecha y pasarlo como parámetro
            sql = """
                SELECT D.DocumentID
                FROM docDocument D
                WHERE D.ModuleID=50
                    AND D.CancelledOn IS NULL
                    AND CAST(D.CreatedOn as date) = CAST(@Fecha as date)
            """
            # Se asume que buscar_tabla acepta la consulta y los parámetros
            factura_globales = self.buscar_tabla(sql, [('@Fecha', str(fecha))])

        # 2. Procesar los resultados
        if factura_globales and factura_globales.Rows.Count != 0:
            for reg in factura_globales.Rows:
                factura_id = reg['DocumentID']
                self.actualizar_totales_factura_global(documento=factura_id)

    def cambiar_precios_masivamente(self, usuario_id, documento_precios = None, fecha_alta = None, cambiar_al_cierre = None):

        if documento_precios:
            documentos_precios = self.buscar_tabla(""" 
                    SELECT D.DocumentID, CP.FechaAlta, CP.ListasID
                    FROM zvwCambioPreciosMasivoCayal CP INNER JOIN
	                    docDocument D ON CP.DocumentID = D.DocumentID 
                    WHERE Status = 0 AND D.CancelledOn IS NULL AND D.DocumentID = @Documento
                """, [('@Documento', documento_precios)])
        else:
            documentos_precios = self.buscar_tabla(""" 
                    SELECT D.DocumentID, CP.FechaAlta, CP.ListasID
                    FROM zvwCambioPreciosMasivoCayal CP INNER JOIN
	                    docDocument D ON CP.DocumentID = D.DocumentID 
                    WHERE 
                        Status = 0
                        AND D.CancelledOn IS NULL
                        AND DATEPART(YEAR, FechaAlta) = DATEPART( YEAR, CAST(GETDATE() AS DATE))
                """)
            
        # variable de control
        cambiar_precios = True
        fecha_hoy = self.fecha_corta_hoy()

        if cambiar_al_cierre == True:
            if not self.horario_cierre_cayal():
                cambiar_precios = False
            
        if cambiar_precios and documentos_precios.Rows.Count > 0:
                          
             consulta_ofertas = self.buscar_tabla('SELECT ProductID FROM zvwProductosOfertadosCayal')
             productos_ofertados = [producto['ProductID'] for producto in consulta_ofertas.Rows]

             lineas_especiales = ['CERDO', 'POLLO', 'RES LOCAL', 'PAVOS', 'IMPORTADOS', 'LISTAS PARA COCINAR', 'HUEVO',
			                    'JAMONES', 'YOGHURTS', 'QUESOS', 'SALCHICHA', 'CHORIZOS', 'TOCINO', 'CHULETAS', 'PIZZAS Y PRIMAVERAS']

             for reg in documentos_precios.Rows:
                listas_afectadas = reg['ListasID']
                documento = reg['DocumentID']

                # valida la ejecucion de la fecha dependiendo si el alta es automatica o seleccionada
                if not fecha_alta:
                    fecha_alta_bd = reg['FechaAlta']
                    fecha_alta_documento = self.fecha_bd_a_fecha_corta(fecha_alta_bd)
                else:
                    fecha_alta_documento = fecha_alta

                if fecha_alta_documento <= fecha_hoy:
                     
                     partidas = self.buscar_tabla("""
                                SELECT DT.UnitPrice, DT.ProductID, P.Category1
                                FROM docDocumentItem DT INNER JOIN
                                    orgProduct P ON DT.ProductID = P.ProductID
                                WHERE DocumentID = @Documento AND DT.DeletedOn IS NULL
                                """,[('@Documento', documento)])
                     
                     if partidas.Rows.Count > 0:
                          # redondea los precios para garantizar que no haya temas de multiples digitos que afecten las ventas
                          
                          for i, partida in enumerate(partidas.Rows):
                            linea = partida['Category1']
                            linea =  linea.strip()

                            product_id = partida['ProductID']
                            
                            # si no es un producto en oferta actualiza el precio
                            if product_id not in productos_ofertados:

                                precio_original = partida['UnitPrice']
                                precio_redondeado = self.redondear_cantidad(precio_original)

                                # cambia el precio segun la afectacion requerida
                                # todas las listas de precios
                                if listas_afectadas == 19:
                                    for i in range(1, 12):
                                        parametros = [('@ProductID', product_id), ('@CustomerTypeID', i), ('@SalePrice', precio_redondeado),
                                        ('@UserID', usuario_id), ('@Texto', 'CAMBIO MASIVO DE PRECIOS') ]
                                        self.comando_sql('EXEC dbo.zvwCambiarPrecioCayal @ProductID, @CustomerTypeID, @SalePrice, @UserID, @Texto', parametros)
                                
                                # excepto la 7 10 y 11 en productos que no formen parte de las lineas especiales
                                if listas_afectadas == 20:

                                    for i in range(1, 12):
                                        if linea in lineas_especiales and i in [7, 10, 11]:
                                            continue
                                        else:
                                            parametros = [('@ProductID', product_id), ('@CustomerTypeID', i), ('@SalePrice', precio_redondeado),
                                                ('@UserID', usuario_id), ('@Texto', 'CAMBIO MASIVO DE PRECIOS') ]
                                            self.comando_sql('EXEC dbo.zvwCambiarPrecioCayal @ProductID, @CustomerTypeID, @SalePrice, @UserID, @Texto', parametros)

                                # considerando que la lista 1 es ID 21, 2 es ID 22.. al valor elegido se le resta 20 y se obtiene la lista
                                if listas_afectadas > 20:
                                    lista = listas_afectadas - 20
                                    parametros = [('@ProductID', product_id), ('@CustomerTypeID', lista), ('@SalePrice', precio_redondeado),
                                        ('@UserID', usuario_id), ('@Texto', 'CAMBIO MASIVO DE PRECIOS') ]
                                    self.comando_sql('EXEC dbo.zvwCambiarPrecioCayal @ProductID, @CustomerTypeID, @SalePrice, @UserID, @Texto', parametros)
                        
                     # afectaciones posteriores
                     self.comando_sql("""
                        MERGE INTO zvwCambioPreciosMasivoCayal AS target
                        USING (VALUES (@Documento)) AS source (DocumentID)
                        ON target.DocumentID = source.DocumentID
                        WHEN MATCHED THEN
                            UPDATE SET
                                Status = 1,
                                Estado = 'Realizado',
                                ValidadoPor = @UserID,
                                ValidadoEn = GETDATE();
                     """, [('@Documento', documento), ('@UserID', usuario_id)])
                    
                     # bloquea el documento 
                     self.comando_sql('UPDATE docDocument SET UserID = 90 WHERE DocumentID = @Documento', [('@Documento', documento)])

    def subir_ofertas(self, usuario_id, documento_ofertado = None, fecha_alta = None, fecha_final_oferta = None, cambiar_al_cierre = None):
        try:
            if documento_ofertado:
                    documentos_ofertados = self.buscar_tabla(""" 
                            SELECT O.DocumentID,O.TipoOferta,CAST(O.FechaBaja AS DATE) AS FechaFinalOferta,
                                    CAST(O.FechaAlta AS DATE) AS FechaAlta,O.Dia,O.IDDia
                            FROM zvwOfertasCayal O
                            WHERE O.Status IS NULL AND DocumentID = @Documento
                        """, [('@Documento', documento_ofertado)])
            else:
                    documentos_ofertados = self.buscar_tabla(""" 
                            SELECT O.DocumentID,O.TipoOferta,CAST(O.FechaBaja AS DATE) AS FechaFinalOferta,
                                    CAST(O.FechaAlta AS DATE) AS FechaAlta,O.Dia,O.IDDia
                            FROM zvwOfertasCayal O
                            WHERE O.Status IS NULL
                        """)
                
            # variable de control
            subir_ofertas = True
            fecha_hoy = self.fecha_corta_hoy()

            if cambiar_al_cierre == True:
                    # condiciona la ejecucion de este script a  la horas mas cercanas al cierre del negocio
                    if not self.horario_cierre_cayal():
                        subir_ofertas = False
                
            if subir_ofertas and documentos_ofertados.Rows.Count > 0:
                    
                    consulta_ofertas = self.buscar_tabla('SELECT ProductID FROM zvwProductosOfertadosCayal')
                    productos_ofertados = [producto['ProductID'] for producto in consulta_ofertas.Rows]

                    ofertas_mapping = {
                                        1: {'titulo': 'Oferta semanal del ', 'dia': 'Semana', 'id_dia': 7},
                                        2: {'titulo': 'Oferta válida del ', 'dia':'Limitada', 'id_dia': 8},
                                        3: {'titulo': 'Oferta por volumen ', 'dia':'Limitada', 'id_dia': 8},
                                        4: {'titulo': 'Oferta del día ', 'dia':'', 'id_dia': 0},
                                        5: {'titulo': 'Oferta en combo válida del ', 'dia':'', 'id_dia': 9},
                                        7: {'titulo': 'Oferta por volumen ', 'dia': 'Varios', 'id_dia': 8}
                                    }
                    
                    lineas_especiales = ['CERDO', 'POLLO', 'RES LOCAL', 'PAVOS', 'IMPORTADOS', 'LISTAS PARA COCINAR', 'HUEVO',
                                        'JAMONES', 'YOGHURTS', 'QUESOS', 'SALCHICHA', 'CHORIZOS', 'TOCINO', 'CHULETAS', 'PIZZAS Y PRIMAVERAS']

                    for oferta in documentos_ofertados.Rows:
                        # considera si la oferta no tiene fecha de alta definida
                        if not fecha_alta:
                            fecha_alta_bd = oferta['FechaAlta']
                            fecha_alta_documento = self.fecha_bd_a_fecha_corta(fecha_alta_bd)
                        else:
                            fecha_alta_documento = fecha_alta

                        # valida si la oferta es candidata a subirse
                        if fecha_alta_documento <= fecha_hoy:

                            documento = oferta['DocumentID']
                            tipo_oferta = oferta['TipoOferta']

                            # considera si la oferta no tiene fecha de termino definida
                            if not fecha_final_oferta:
                                fecha_final_oferta_bd = oferta['FechaFinalOferta']
                                fecha_final_oferta = self.fecha_bd_a_fecha_corta(fecha_final_oferta_bd)
                                            
                            nombre_dia_de_la_semana = self.dia_de_la_semana()
                            oferta_info = ofertas_mapping.get(tipo_oferta, {})
                            dia_oferta = oferta_info.get('dia', '') if tipo_oferta != 4 else nombre_dia_de_la_semana
                            id_dia = oferta_info.get('id_dia', 0) if tipo_oferta != 4 else dia
                            titulo = oferta_info.get('titulo', '')

                            titulo = '{0} {1} al {2}'.format(titulo, fecha_alta, fecha_final_oferta) if tipo_oferta != 4 else '{0} {1}'.format(titulo, nombre_dia_de_la_semana)

                            if tipo_oferta in [1,2,4]:
                                partidas = self.buscar_tabla("""
                                                SELECT DT.ProductID, DT.UnitPrice, P.Category1
                                                FROM docDocumentItem DT INNER JOIN
                                                    orgProduct P ON DT.ProductID = P.ProductID
                                                WHERE DT.DocumentID = @Documento AND DT.DeletedOn IS NULL
                                            """,[('@Documento', documento)])
                                

                                # productos cuyo precio ha sido cambiado
                                productos_afectados_satisfactoriamente = 0

                                for partida in partidas.Rows:
                                    product_id = partida['ProductID']

                                    linea = partida['Category1']
                                    linea = linea.strip()

                                    # omite el producto si previamente ha sido ofertado
                                    if product_id in productos_ofertados:
                                        continue

                                    precios_actuales_bd = self.buscar_tabla("""
                                                        SELECT SalePrice, CustomerTypeID 
                                                        FROM orgProductCustomerTypeSalePrice
                                                        WHERE ProductID = @ProductID
                                                                        """, [('@ProductID', product_id)])
                                    precios_actuales = {1:0, 2:0, 3:0, 4:0, 5:0, 6:0, 7:0, 8:0, 9:0, 10:0, 11:0}
                                    
                                    for i, precio in enumerate(precios_actuales_bd.Rows, start=1):
                                        precios_actuales[i] = self.redondear_cantidad(precio['SalePrice'])

                                    precio_oferta_bd = partida['UnitPrice']
                                    precio_oferta = self.redondear_cantidad(precio_oferta_bd)
                                    
                                    for i in range(1, 12):
                                        
                                        #Por requermiento de AracelyM 2022-06-22
                                        if linea in lineas_especiales and i in [7, 10, 11]:
                                            continue
                                        else:
                                            # consulta con base en la lista el precio actual del producto
                                            precio_actual = precios_actuales[i]

                                            # garantiza que el cliente siempre tendra el precio mas bajo
                                            if precio_actual > precio_oferta:

                                                # reliza la actualizacion de precios de la oferta
                                                parametros_afectacion = [('@ProductID', product_id), ('@CustomerTypeID', i), ('@SalePrice', precio_oferta),
                                                    ('@UserID', usuario_id), ('@Texto', 'ALTA DE OFERTA') ]

                                                self.comando_sql('EXEC dbo.zvwCambiarPrecioCayal @ProductID, @CustomerTypeID, @SalePrice, @UserID, @Texto', parametros_afectacion)

                                                # actualiza el registro de ofertas para la posterior normalizacion de los precios cuando la oferta caduque
                                                parametros_registro = [('@Documento', documento ), ('@ProductID', product_id ), ('@PrecioAnteriorV', precio_actual),
                                                                    ('@PrecioAnterior', precio_actual), ('@PrecioNuevo', precio_oferta), ('@Lista', int(i))]
                                                self.comando_sql("""
                                                                INSERT INTO zvwOfertasCayalDetalle(DocumentID, ProductID, PrecioAnterior, 
                                                                                                    PrecioAnteriorV, PrecioOferta, Lista)
                                                                VALUES(@Documento, @ProductID, @PrecioAnterior, @PrecioAnteriorV, @PrecioNuevo, @Lista)
                                                                """, parametros_registro)
                                                
                                                productos_afectados_satisfactoriamente += 1
                                
                                # realiza la afectaciones finales si y solo si por lo menos un producto dentro del documento fue afectado
                                if productos_afectados_satisfactoriamente > 0:
                                    
                                    # afectaciones posteriores
                                    parametros_postafectacion = [('@Documento', documento), ('@FechaAlta', str(fecha_alta)), ('@FechaBaja', str(fecha_final_oferta)),
                                                                ('@UserID', usuario_id), ('@TipoOferta', int(tipo_oferta)), ('@Dia', dia_oferta), ('@IDDia', int(id_dia))]
                                    
                                    self.comando_sql("""
                                                    MERGE INTO zvwOfertasCayal AS target
                                                    USING (VALUES (@Documento)) AS source (DocumentID)
                                                    ON target.DocumentID = source.DocumentID
                                                    WHEN MATCHED THEN
                                                        UPDATE SET
                                                            UsuarioAlta = @UserID,
                                                            FechaAlta = GETDATE(),
                                                            Status = 1
                                                    WHEN NOT MATCHED THEN
                                                        INSERT (DocumentID, FechaAlta, FechaBaja, UsuarioAlta, Status, TipoOferta, Dia, IDDia)
                                                        VALUES (@Documento, @FechaAlta, @FechaBaja, @UserID, 1, @TipoOferta, @Dia, @IDDia);
                                                    """, parametros_postafectacion)
                                    
                                    self.comando_sql("""
                                                    UPDATE docDocument SET Title = @Titulo, UserID = 90 WHERE DocumentID = @Documento
                                                    """, [('@Titulo', titulo), ('@Documento', documento)])                    
        except Exception as e:

            # Captura cualquier otra excepción genérica
            self.mostrar_mensaje("Ocurrió una excepción inesperada: {0}".format(e))


    def insertar_producto(self, document_id, product_id, depot_id, cantidad, precio, costo, total, tipo_captura, modulo_id):
        parametros = [('@DocumentID_', document_id), ('@ProductID_', product_id), ('@DepotID_', depot_id), 
                      ('@Cantidad_', cantidad), ('@Precio_', precio), ('@Costo_', costo), 
                      ('@Total_', total), ('@TipoCaptura_', tipo_captura), ('@ModuleID_', modulo_id)]
        
        return self.comando_sql("""
                        EXEC [dbo].[zvwInsertarProductoCayal]
                        @DocumentID = @DocumentID_, @ProductID = @ProductID_, @DepotID =  @DepotID_, @Cantidad = @Cantidad_,
                        @Precio = @Precio_, @Costo = @Costo_, @Total = @Total_, @TipoCaptura = @TipoCaptura_, @ModuleID = @ModuleID_;
                        """, parametros)
    
    def crear_documento(self, tipo_cfd, prefijo, business_entity_id, modulo_id, usuario_id, sucursal_id):
        parametros = [('@TipoCFD_', tipo_cfd), ('@Prefijo_', prefijo), ('@ClienteID_', business_entity_id),
                    ('@Modulo_', modulo_id), ('@UsuarioID_', usuario_id), ('@SucursalID_', sucursal_id)]
        
        return self.comando_sql("""
                            EXEC [dbo].[zvwCrearDocumentoCayal]
                            @TipoCFD = @TipoCFD_, @Prefijo = @Prefijo_, @ClienteID = @ClienteID_,
                            @Modulo = @Modulo_, @UsuarioID = @UsuarioID_, @SucursalID = @SucursalID_
                            """, parametros)
    
    def buscar_ultimo_costo_producto(self, product_id):
        consulta = self.buscar_tabla('SELECT CostPrice FROM orgProduct WHERE ProductID = @ProductID', [('@ProductID', product_id)])
        return consulta.Rows[0]['CostPrice'] if consulta.Rows.Count == 1 else 0

    def relacionar_documentos(self, documento, origen = None, destino = None):
        destino = 0 if not destino else destino
        origen = 0 if not origen else origen

        self.comando_sql("""
                         UPDATE docDocument SET DestinationDocumentID =  @Destino,
                                            Custom1 = (CASE WHEN ModuleID IN (203,202) THEN (SELECT ISNULL(FolioPrefix,'')+ISNULL(Folio,'')
                                                                                                 FROM docDocument WHERE DocumentID = @Destino)
                                                        ELSE NULL END)
                        WHERE DocumentID = @Documento
                        
                        UPDATE docDocument SET SourceDocumentID =  @Origen,
                                                Custom1 = (CASE WHEN ModuleID IN (203,202) THEN (SELECT ISNULL(FolioPrefix,'')+ISNULL(Folio,'')
                                                                                                 FROM docDocument WHERE DocumentID = @Origen)
                                                        ELSE NULL END)
                        WHERE DocumentID = @Documento
                        
                          """, [('@Origen', origen), ('@Destino', destino), ('@Documento', documento)])

    def crear_ajuste_inventario(self, product_id, cantidad, user_id, documento_origen, documento_ajuste, documento_entrada):
        
        if documento_ajuste == 0:
            documento_ajuste = self.crear_documento(0, 'MAM', 0, 1575, 90, 0)
        
        if documento_entrada == 0:
            documento_entrada = self.crear_documento(0, 'EA', 0, 202, 90, 0)
        
            self.comando_sql("""
                            INSERT INTO zvwMovimientosInventarioMinisuper (DocumentID, IDEA,TipoMov,CreadoPor,CreadoEn,Status)
                            VALUES(@Ajuste,@Entrada,'Ajuste', @UsuarioID, GETDATE(),0)
                            
                            UPDATE docDocument SET Comments='ENTRADA POR AJUSTE DE INVENTARIO',
                                                CustomCbo = 1 ,
                                                Custom1 = (SELECT ISNULL(FolioPrefix,'')+ISNULL(Folio,'')
                                                            FROM docDocument
                                                            WHERE DocumentID = @Documento) 
                            WHERE DocumentID = @Entrada
                            
                            """, [('@Documento', documento_origen) ,('@Ajuste', documento_ajuste), ('@Entrada', documento_entrada), ('@UsuarioID', user_id)])
        
        costo = self.buscar_ultimo_costo_producto(product_id)
        total = self.redondear_cantidad(costo*cantidad)
        
        self.insertar_producto(documento_ajuste, product_id, 2, cantidad, 0, costo, total, 0, 1575)
        self.insertar_producto(documento_entrada, product_id, 2, cantidad, 0, costo, total, 0, 202)
        
        self.relacionar_documentos(documento_entrada, origen = documento_ajuste)
        self.relacionar_documentos(documento_ajuste, destino = documento_entrada)
        
        self.actualizar_costos_documento(documento_entrada)

        self.recalcular_documento(documento_entrada)
        self.recalcular_documento(documento_ajuste)

        return {'ajuste': documento_ajuste, 'entrada': documento_entrada}
                
    def es_documento_procesable(self, documento):
        consulta = self.buscar_tabla("""
                    SELECT D.BusinessEntityID, D.Folio, D.FolioPrefix, D.Title, D.Comments, 
                        CASE WHEN D.ModuleID NOT IN (1400,21,1319,50) THEN 1 ELSE D.ExportID END AS ExportID, 
                        CASE WHEN D.CancelledON IS NULL THEN 0 ELSE 1 END Cancelado, CFD.CFDStatusID,
                        CASE WHEN D.DeletedON IS NULL THEN 0 ELSE 1 END Borrado
                    FROM docDocument D INNER JOIN
                        docDocumentCFD CFD ON D.DocumentID = CFD.DocumentID
                    WHERE D.DocumentID = @Documento
                    """, [('@Documento', documento)])

        export_id = consulta.Rows[0]['ExportID']
        cancelado = consulta.Rows[0]['Cancelado']
        status_cfd = consulta.Rows[0]['CFDStatusID']
        borrado = consulta.Rows[0]['Borrado']

        if export_id != 1:
            self.mostrar_mensaje('El documento está en proceso de actualización, permita que dicho proceso concluya.')
            return False
        elif cancelado == 1:
            self.mostrar_mensaje('El documento está cancelado y no puede procesarse por ello.')
            return False
        elif borrado == 1:
            self.mostrar_mensaje('El documento está borrado y no puede procesarse por ello.')
            return False
        elif status_cfd == 3:
            self.mostrar_mensaje('El documento está timbrado.')
            return False
        else:
            return consulta

    def clasificar_movimiento_almacen(self, documento, tipo, numero, comentario_usuario = None):

        tipos_movimientos_salida = {
            3: 'SALIDA POR MERMA',
            1: 'SALIDA POR AUTOCONSUMO',
            5: 'SALIDA POR CORTESÍA',
            7: 'SALIDA POR FALTANTES',
            6: 'SALIDA POR CRUCE DE PROCUCTOS',
            22: 'SALIDA POR ERROR',
            18: 'SALIDA DE FACTURACIÓN ANTICIPADA',
            16: 'SALIDA POR AJUSTE DE INVENTARIO',
            30: 'SALIDA POR COMPRAS EMPLEADOS'
        }

        tipos_movimientos_entrada = {
            1: 'ENTRADA POR AJUSTE DE INVENTARIO',
            2: 'ENTRADA POR BONIFICACIÓN DE PRODUCTOS',
            6: 'ENTRADA POR SOBRANTES DE PRODUCTOS',
            10: 'ENTRADA DE FACTURACIÓN ANTICIPADA'
        }
        
        comentario_movimiento = tipos_movimientos_entrada[numero] if tipo == 'entrada' else tipos_movimientos_salida[numero]
        comentario_documento = '{0} : {1}'.format(comentario_movimiento, comentario_usuario)

        self.comando_sql('UPDATE docDocument SET Title=@titulo, CustomCbo = @numero, Comments = @Comentario WHERE DocumentID = @Documento',
                        [('@Comentario', comentario_documento),('@numero', numero), ('@Documento', documento), ('@titulo', comentario_movimiento)])

    def cancelar_documento_almacen(self, documento, user_id):
        
        self.comando_sql("""
					UPDATE docDocument SET DeletedON = GETDATE(), DeletedBy = @UserID WHERE DocumentID = @Documento
                    UPDATE docDocument SET CancelledON = GETDATE(), CancelledBy = @UserID WHERE DocumentID = @Documento
					DELETE FROM orgProductKardex WHERE DocumentID = @Documento

                    UPDATE zvwMovimientosInventarioMinisuper SET Status=1, ValidadoPor=@UserID, ValidadoEn=GETDATE()
                    WHERE IDEA=@Documento
                
				""", [('@Documento', documento), ('@UserID', user_id)])
        
        self.actualizar_cantidad_ajuste_almacen(documento, 0)
        self.actualizar_costos_documento(documento)
        
    def actualizar_cantidad_ajuste_almacen(self, documento, tipo):
        
        consulta = self.buscar_tabla("""
                SELECT CustomCbo, ModuleID, CostosCalculados FROM docDocument WHERE DocumentID = @Documento
                """, [('@Documento', documento)])
        tipo_movimiento = int(consulta.Rows[0]['CustomCbo']) if consulta.Rows[0]['CustomCbo'] else 0
        modulo = int(consulta.Rows[0]['ModuleID'])
        
        costos_calculados = int(consulta.Rows[0]['CostosCalculados'])

        #if costos_calculados == 0:
        if (tipo_movimiento == 1 and modulo == 202) or (tipo_movimiento == 16 and modulo == 203):

            partidas = self.buscar_partidas_documento(documento)

            for partida in partidas.Rows:
                product_id = partida['ProductID']
                cantidad = partida['Quantity']
                cantidad = self.redondear_cantidad(cantidad)

                valor_ajuste = self.buscar_valor('SELECT CantidadAjustes FROM orgProduct WHERE ProductID = @ProductID', [('@ProductID', product_id)])
                cantidad_ajuste = 0 if not valor_ajuste else valor_ajuste
                cantidad_ajuste = self.redondear_cantidad(cantidad_ajuste)

                # incrementa
                if tipo == 1:
                    cantidad_ajuste += cantidad

                # decrementa
                if tipo == 0:
                    cantidad_ajuste -= cantidad
                
                self.comando_sql('UPDATE orgProduct SET CantidadAjustes = @CantidadAjuste WHERE ProductID = @ProductID', 
                                [('@ProductID', product_id), ('@CantidadAjuste', cantidad_ajuste)])
    
    def actualizar_precios_documento_almacen(self, id_empresa, documento):

        lista =  self.buscar_valor('SELECT C.CustomerTypeID FROM orgCustomer C WHERE C.BusinessEntityID = @IDEmpresa', [('@IDEmpresa', id_empresa)])
        
        self.comando_sql("""
                        UPDATE DT SET DT.UnitPrice = P.SalePrice, DT.Total = DT.Quantity *P.SalePrice
                        FROM docDocumentItem DT INNER JOIN
                            orgProductCustomerTypeSalePrice P ON DT.ProductID = P.ProductID 
                        WHERE DT.DocumentID = @Documento AND P.CustomerTypeID = @Lista
                        """, [('@Documento', documento), ('@Lista', lista)])
        
        self.comando_sql("""
                        UPDATE docDocument SET Total=datos.Total
                        FROM (select d.DocumentID,round(SUM (dt.UnitPrice*dt.Quantity),2,1) as total
                                from docDocument d inner join
                                    docDocumentItem dt on d.DocumentID = dt.DocumentID
                                where d.DocumentID=@Documento
                                group by d.DocumentID) as datos
                            where docDocument.DocumentID=datos.DocumentID
                        """, [('@Documento', documento)])

    def normalizar_salida_anticipada(self, factura, pedido, salida, usuario_id, tipo):
        
        folio_pedido = self.buscar_valor("SELECT ISNULL(FolioPrefix,'')+ISNULL(Folio,'') DocFolio FROM docDocument WHERE DocumentID = @PedidoID", [('@PedidoID', pedido)])

        if tipo == 0:
            pendientes_surtido = self.buscar_valor("""
                            SELECT COUNT(ProductID) 
                            FROM zvwPartidasFacturasAnticipadas 
                            WHERE Cantidad - Surtido > 0 AND DocumentID = @Documento
                            """,[('@Documento', factura)])

            numero_partidas = self.buscar_valor("""
                        SELECT COUNT(ProductID) FROM zvwPartidasFacturasAnticipadas WHERE DocumentID = @Documento
                    """,[('@Documento', factura)])
            if pendientes_surtido == 0:
                status = 1
            elif pendientes_surtido <= numero_partidas:
                status = 2
        
        else:
            saldo = self.buscar_valor('SELECT Saldo FROM zvwFacturacionAnticipadaMenu WHERE DocumentID = @Factura', [('@Factura', factura)])
            status = 1 if saldo <= 0 else 2
        
        self.comando_sql("""
                -- INSERTA CABECERA 
                INSERT INTO zvwSalidasFacturacionAnticipada (DocumentID, Salida, UsuarioID, TotalPrecio, TotalCosto, Folio, Fecha, Pedido, Factura) 
                SELECT @Factura, @Salida, @UsuarioID, D.Total, D.TotalCost, ISNULL(D.FolioPrefix,'')+ISNULL(D.Folio,'') Folio, GETDATE(), @Pedido,
                 (SELECT ISNULL(FolioPrefix,'')+ISNULL(Folio,'') DocFolio FROM docDocument WHERE DocumentID = @Factura)
                FROM docDocument D
                WHERE D.DocumentID = @Salida
                
                -- INSERTA DETALLE
                INSERT INTO zvwSalidasFacturacionAnticipadaDetalle(Folio, ProductID, Quantity, CostPrice, UnitPrice, TotalCost, TotalPrice, DocumentItemID, DateItem)
                SELECT ISNULL(D.FolioPrefix,'')+ISNULL(D.Folio,'') Folio, DT.ProductID, DT.Quantity, DT.CostPrice, DT.UnitPrice,
                        DT.CostPrice*DT.Quantity, DT.UnitPrice*Quantity, DT.DocumentItemID, DT.DateItem
                FROM docDocument D INNER JOIN
                    docDocumentItem DT ON D.DocumentID = DT.DocumentID
                WHERE D.DocumentID = @Salida
                    
                -- ACTUALIZA STATUS
                UPDATE zvwFacturacionAnticipada2 SET Status = @Status WHERE DocumentID = @Factura
                    
                -- SI SE HA ENTREGADO POR COMPLETO BORRA LAS PARTIDAS DEL RESPALDO
                IF @Status = 1
                BEGIN
                DELETE FROM zvwPartidasFacturasAnticipadas WHERE DocumentID = @Factura          
                END
                            
                -- RELACIONA FOLIO
                UPDATE docDocument SET Custom1 = (SELECT FolioFactura FROM zvwFacturacionAnticipada2 WHERE DocumentID = @Factura)
                WHERE DocumentID = @Salida
                    
                """, [('@Salida', salida), ('@Factura', factura), ('@Status', status), ('@UsuarioID', usuario_id), ('@Pedido', folio_pedido)])
    
    def crear_factura_anticipada(self, documento_base, semana_entrega, fecha_entrega, comentario, tipo_factura, usuario_id, tipo_base = None):
    
        info_docto = self.buscar_tabla("""
                    SELECT D.BusinessEntityID, X.BusinessEntityDepotID, ISNULL(D.FolioPrefix,'')+ISNULL(D.Folio,'') Folio, U.UserName
                    FROM docDocument D INNER JOIN
                        docDocumentExtra X ON D.DocumentID = X.DocumentID INNER JOIN
                        engUser U ON D.CreatedBy = U.UserID
                    WHERE D.DocumentID = @Documento
                                        """,[('@Documento', documento_base)])
        
        business_entity_id = info_docto.Rows[0]['BusinessEntityID']
        sucursal_id = info_docto.Rows[0]['BusinessEntityDepotID']
        folio_documento_base = info_docto.Rows[0]['Folio']
        usuario_documento_base = info_docto.Rows[0]['UserName']
        nombre_sucursal = self.buscar_valor('SELECT DepotName FROM orgDepot WHERE DepotID =  @SucursalID', [('@SucursalID', sucursal_id)]) if sucursal_id != 0 else ''

        factura_anticipada = None
        entrada_inventario = None

        partidas = self.buscar_partidas_documento(documento_base)

        for partida in partidas.Rows:
                
            product_id = partida['ProductID']
            cantidad = partida['Quantity']

            if not entrada_inventario:
                entrada_inventario =self.crear_documento(0, 'EA', 0, 202, usuario_id, 0)

            self.insertar_producto(entrada_inventario, product_id, 2, cantidad, 0, 0, 0, 0, 202)

        if tipo_base == 'pedido':

            for partida in partidas.Rows:
                
                product_id = partida['ProductID']
                precio = partida['UnitPrice']
                cantidad = partida['Quantity']
                subtotal = partida['Subtotal']

                if not factura_anticipada:
                    factura_anticipada = self.crear_documento(0, 'FM', business_entity_id, 21, usuario_id, sucursal_id)

                self.insertar_producto(factura_anticipada, product_id, 2, cantidad, precio, 0, subtotal, 0, 21)
            
            # marca el documento origen para que sea descartado por la herramienta que relaciona documentos para salida tipo cicsa
            self.comando_sql('UPDATE docDocument SET CustomCbo = 1 WHERE DocumentID = @DocumentoBase', [('@DocumentoBase', documento_base)])

            # relaciona los documentos (documento - origen - destino) solo aplica para facturas cuyo  origen es pedido
            self.relacionar_documentos(factura_anticipada, documento_base, 0)
            self.relacionar_documentos(documento_base, 0, factura_anticipada)

        else:
             factura_anticipada = documento_base

        # afectaciones posteriores
        semana_entrega_texto = '' if semana_entrega == 0 else 'SEMANA {0}'.format(semana_entrega)
        comentario_entrada = ' {0} - {1} {2}-{3}'.format(folio_documento_base, nombre_sucursal, semana_entrega_texto, comentario)
        self.clasificar_movimiento_almacen(entrada_inventario, 'entrada', 10, comentario_entrada)

        self.recalcular_documento(factura_anticipada)
        self.recalcular_documento(entrada_inventario)
        self.actualizar_costos_documento(entrada_inventario)
        
        self.relacionar_documentos(entrada_inventario, factura_anticipada, 0)

        # afecta la tabla de control
        total_factura = self.buscar_valor('SELECT Total FROM docDocument WHERE DocumentID = @Documento', [('@Documento', factura_anticipada)])
        nombre_usuario = self.buscar_valor('SELECT UserName FROM engUser WHERE UserID = @UsuarioID', [('@UsuarioID', usuario_id)])
        folio_factura_anticipada = self.buscar_valor("SELECT ISNULL(FolioPrefix,'') + ISNULL(Folio,'') DocFolio FROM docDocument WHERE DocumentID = @Documento", [('@Documento', factura_anticipada)])
        folio_entrada = self.buscar_valor("SELECT ISNULL(FolioPrefix,'') + ISNULL(Folio,'') DocFolio FROM docDocument WHERE DocumentID = @Documento", [('@Documento', entrada_inventario)])
        nombre_cliente = self.buscar_valor('SELECT OfficialName FROM orgBusinessEntity WHERE BusinessEntityID = @IDEmpresa', [('@IDEmpresa', business_entity_id)])

        self.comando_sql("""
            -- TABLA DE CONTROL
            INSERT INTO zvwFacturacionAnticipada2(DocumentID, FechaEntrega, SemanaEntrega, Agregado,
                                                Status, Empresa, FolioFactura, BusinessEntityID, TypeID,
                                                TotalFactura, Pedido, Entrada , uPedido, uEntrada, uFactura, Sucursal)
                        
                    VALUES(@FacturaID, @FechaEntrega, @SemanaEntrega, GETDATE(), 0, @Empresa, @FolioFactura, @BusinessEntityID,
                        @TipoFactura, @TotalFactura, @FolioPedido, @FolioEntrada, @UPedido, @Usuario, @Usuario, @Sucursal)
            
            -- RELACIONA ENTRADA CON FACTURA
            UPDATE docDocument SET Custom1 = @FolioFactura WHERE DocumentID = @EntradaID
            UPDATE docDocument SET Comments = @Comentario WHERE DocumentID = @FacturaID

            -- RESPALDA LAS PARTIDAS PARA AFECTACION DE SALIDAS
                         
                INSERT INTO zvwPartidasFacturasAnticipadas(DocumentID, ProductID, Cantidad, Surtido, Producto)
                    SELECT DocumentID,ProductID, SUM(Quantity),0, Description 
                    FROM docDocumentItem 
                    WHERE DocumentID = @FacturaID AND DeletedOn IS NULL
                    GROUP BY ProductID, DocumentID, Description
                         
            """,[('@FacturaID', factura_anticipada), ('@FechaEntrega', fecha_entrega), ('@SemanaEntrega', semana_entrega),
                ('@BusinessEntityID', business_entity_id), ('@TipoFactura', tipo_factura), ('@TotalFactura', total_factura),
                ('@FolioPedido', folio_documento_base), ('@FolioEntrada', folio_entrada), ('@UPedido', usuario_documento_base),
                ('@Usuario', nombre_usuario), ('@Sucursal', nombre_sucursal), ('@FolioFactura', folio_factura_anticipada),
                ('@Empresa', nombre_cliente), ('@EntradaID', entrada_inventario), ('@Comentario', comentario_entrada)])



    def validar_partidas_anticipadas_vs_pedido(self, factura_anticipada, pedido):
        
        folio_pedido = self.buscar_valor("SELECT ISNULL(FolioPrefix,'')+ISNULL(Folio,'') DocFolio FROM docDocument WHERE DocumentID = @PedidoID", [('@PedidoID', pedido)])
        
        partidas_anticipada = self.buscar_tabla("""
                    SELECT ProductID, Cantidad, Surtido
                    FROM zvwPartidasFacturasAnticipadas DT
                    WHERE DT.DocumentID = @FacturaID 
                    """, [('@FacturaID', factura_anticipada)])
        
        productos_factura_anticipada = {}
        
        for partida in partidas_anticipada.Rows:
            product_id = partida['ProductID']
            cantidad_original = partida['Cantidad'] 
            cantidad_surtida = partida['Surtido']

            productos_factura_anticipada[product_id] = {'cantidad_original':cantidad_original, 'cantidad_surtida':cantidad_surtida}


        partidas_pedido = self.buscar_tabla("""
                    SELECT ProductID, SUM(Quantity) Quantity, Description
                    FROM docDocumentItem DT
                    WHERE DT.DocumentID = @PedidoID AND DeletedOn IS NULL
                    GROUP BY ProductID, Description
                    """, [('@PedidoID', pedido)])
        
        for partida in partidas_pedido.Rows:
            product_id = partida['ProductID']
            producto = partida['Description']
            cantidad_pedido = partida['Quantity']

            if product_id not in productos_factura_anticipada:
                self.mostrar_mensaje('El pedido {0} contiene un producto que no esta contenido en la factura {1}.'.format(folio_pedido, producto))
                self.comando_sql('delete from zvwPendientesAfectarFacturaAnticipada WHERE IDPedido = @PedidoID', [('@PedidoID',pedido)])
                return False

            else:
                 cantidad_original = productos_factura_anticipada[product_id]['cantidad_original']
                 cantidad_surtida = productos_factura_anticipada[product_id]['cantidad_surtida']
                 cantidad_restante = cantidad_original - cantidad_surtida

                 if cantidad_pedido > cantidad_restante:
                    self.mostrar_mensaje('El pedido {0} contiene un producto cuya cantidad supera la cantidad restante a surtir {1}.'.format(folio_pedido, producto))
                    self.comando_sql('delete from zvwPendientesAfectarFacturaAnticipada WHERE IDPedido = @PedidoID', [('@PedidoID',pedido)])
                    return False
                 
                 else:
                     cantidad_surtida += cantidad_pedido
                     productos_factura_anticipada[product_id]['cantidad_surtida'] = cantidad_surtida
        
        for product_id, detalles_producto in productos_factura_anticipada.items():
            cantidad_surtida = detalles_producto['cantidad_surtida']

            self.comando_sql('UPDATE zvwPartidasFacturasAnticipadas SET Surtido = @Surtido WHERE DocumentID = @FacturaID AND ProductID = @ProductID',
                                 [('@Surtido', cantidad_surtida), ('@FacturaID', factura_anticipada), ('@Productid', product_id)])

        return True
    
    def afectar_saldo_factura_anticipada_acumulada(self, facturas_seleccionadas, salida):
    
        facturas_seleccionadas.sort()
        
        registro_replicable = self.buscar_tabla("""
                SELECT DocumentID, Salida, UsuarioID, Folio, TotalPrecio, TotalCosto, Fecha, TotalVales, Pedido
                            FROM zvwSalidasFacturacionAnticipada
                            WHERE Salida = @SalidaID
                                        """, [('@SalidaID', salida)])
        
        total_pedido = registro_replicable.Rows[0]['TotalPrecio']
        saldo_negativo = 0
        for factura in facturas_seleccionadas:

            acumulado_factura =  self.buscar_valor("""
                SELECT ISNULL(SUM(TotalPrecio),0) AS Acumulado
                FROM dbo.zvwSalidasFacturacionAnticipada
                WHERE Salida <> @SalidaID AND DocumentID = @FacturaID 
                """, [('@SalidaID', salida), ('@FacturaID', factura)])
            
            total_factura = self.buscar_valor('SELECT TotalFactura FROM zvwFacturacionAnticipada2 WHERE DocumentID = @FacturaID',
                                            [('@FacturaID', factura)])
            
            saldo_actual_factura = total_factura - acumulado_factura
            
            # en caso que haya un saldo negativo lo cual indicaria que un pedido sobrepaso al saldo de una factura
            if saldo_actual_factura < 0:

                registro_replicable = self.buscar_tabla("""
                SELECT DocumentID, Salida, UsuarioID, Folio, TotalPrecio, TotalCosto, Fecha, TotalVales, Pedido
                            FROM zvwSalidasFacturacionAnticipada
                            WHERE ID = (SELECT MAX(ID) FROM zvwSalidasFacturacionAnticipada WHERE DocumentID = @FacturaID)
                                        """, [('@FacturaID', factura)])
                
                total_pedido = registro_replicable.Rows[0]['TotalPrecio'] + saldo_actual_factura
                saldo_negativo = saldo_actual_factura
                saldo_actual_factura = 0

            # evalua el saldo de la factura vs el total pedido
            if saldo_actual_factura <= total_pedido:
                total_pedido = total_pedido - saldo_actual_factura
                nuevo_total = saldo_actual_factura if saldo_negativo == 0 else saldo_negativo
                
            else:
                nuevo_total = total_pedido
                total_pedido = 0
            
            # actualizamos el nuevo total (Total precio ) en la factura sino lo insertamos con el valor correspondiente
            self.comando_sql("""
                MERGE INTO zvwSalidasFacturacionAnticipada AS target
                USING (
                    SELECT 
                        @SalidaID AS Salida,
                        @FacturaID AS DocumentID,  -- Asegúrate de que @FacturaID sea la factura que estás procesando en el bucle
                        @UsuarioID AS UsuarioID,
                        @NuevoValor AS NuevoValor,
                        @Folio AS Folio,
                        @TotalCosto AS TotalCosto,
                        GETDATE() AS Fecha,
                        @TotalVales AS TotalVales,
                        @Pedido AS Pedido
                ) AS source
                ON target.Salida = source.Salida AND target.DocumentID = source.DocumentID
                WHEN MATCHED THEN
                    UPDATE SET target.TotalPrecio = source.NuevoValor
                WHEN NOT MATCHED THEN
                    INSERT (
                        DocumentID, Salida, UsuarioID, TotalPrecio, Folio, TotalCosto, Fecha, TotalVales, Pedido
                    )
                    VALUES (
                        source.DocumentID, source.Salida, source.UsuarioID, source.NuevoValor, source.Folio, 
                        source.TotalCosto, source.Fecha, source.TotalVales, source.Pedido
                    );
                             
                DECLARE @Restante FLOAT = (
                    SELECT FA.TotalFactura - SUM(SA.TotalPrecio) AS Acumulado
                    FROM dbo.zvwSalidasFacturacionAnticipada SA INNER JOIN
	                    zvwFacturacionAnticipada2 FA ON SA.DocumentID = FA.DocumentID
                    WHERE FA.DocumentID = @FacturaID
                    GROUP BY TotalFactura
                )
                             
                IF @Restante <= 0
                    BEGIN 
                       UPDATE zvwFacturacionAnticipada2 SET Status = 1 WHERE DocumentID = @FacturaID      
                    END
                ELSE 
                    BEGIN
                        UPDATE zvwFacturacionAnticipada2 SET Status = 2 WHERE DocumentID = @FacturaID
                    END
                
                    """,[('@NuevoValor', nuevo_total), ('@FacturaID', factura),
                        ('@SalidaID', registro_replicable.Rows[0]['Salida']),
                        ('@UsuarioID', registro_replicable.Rows[0]['UsuarioID']),
                        ('@Folio', registro_replicable.Rows[0]['Folio']),
                        ('@TotalCosto', registro_replicable.Rows[0]['TotalCosto']),
                        ('@TotalVales', registro_replicable.Rows[0]['TotalVales']),
                        ('@Pedido', registro_replicable.Rows[0]['Pedido'])])

                
            # validamos el restante si es cero rompemos el ciclo y salimos de la funcion
            if total_pedido <= 0:
                return
        
        return

    def eliminar_restricciones_crediticias_vencidas(self):

        tabla_credito = self.buscar_tabla('SELECT * FROM zvwStatusCreditoCayal WHERE TipoBaja = 2')

        fecha_hoy = self.fecha_corta_hoy()

        for reg in tabla_credito.Rows:
            fecha_alta_bd = reg['FechaAlta']
            fecha_alta = self.fecha_corta(fecha_alta_bd)
                
            if fecha_hoy >= fecha_alta:
                business_entity_id = reg['IDEmpresa']
                self.eliminar_suspencion_crediticia(business_entity_id)

        tabla_credito_vales = self.buscar_tabla('SELECT * FROM zvwStatusCreditoValesCayal')

        for reg in tabla_credito_vales.Rows:
            fecha_alta_bd = reg['FechaAlta']
            fecha_alta = self.fecha_corta(fecha_alta_bd)
                
            if fecha_hoy >= fecha_alta:
                business_entity_id = reg['IDEmpresa']
                self.eliminar_suspencion_crediticia_vales(business_entity_id)
                    
        # actualiza los registros de empleados para que su documento se marque para impresion
        self.comando_sql("""
            UPDATE E SET  E.Custom2 = 1
            FROM orgCustomer C INNER JOIN
                orgBusinessEntity E ON C.BusinessEntityID =  E.BusinessEntityID
            WHERE ZoneID = 1040
            
            UPDATE C SET C.ComentarioCredito = 'NO TIENE CRÉDITO, SU COMPRA ES DE CONTADO'
            FROM orgCustomer C INNER JOIN
                zvwStatusCreditoCayal E ON C.BusinessEntityID =  E.IDEmpresa 
                
            UPDATE EEQ SET EEQ.Custom4 = 1
            FROM orgCustomer C INNER JOIN
                zvwStatusCreditoCayal E ON C.BusinessEntityID =  E.IDEmpresa INNER JOIN
                orgBusinessEntity EEQ ON C.BusinessEntityID =  EEQ.BusinessEntityID
                
            """)
    
    def eliminar_suspencion_crediticia_vales(self, business_entity_id):
        sql = """
                -- eliminacion de tabla de credito
                DELETE FROM zvwStatusCreditoValesCayal WHERE IDEmpresa = @BusinessEntityID
                
                INSERT INTO zvwBitacoraCambiosClientesT
                    (Fecha, Cliente, Incidencia, ValorAnterior, ValorNuevo, Ruta, Usuario)
                SELECT TOP (1)
                    GETDATE(),
                    E.OfficialName,
                    'ELIMINACION DE SUSPENSIÓN VALES',
                    'ELIMINACION DE SUSPENSIÓN VALES',
                    'ELIMINACION DE SUSPENSIÓN VALES',
                    Z.ZoneName,
                    'SISTEMA'
                FROM    orgBusinessEntity E
                JOIN    orgCustomer      C ON C.BusinessEntityID = E.BusinessEntityID
                JOIN    orgZone          Z ON Z.ZoneID           = C.ZoneID
                WHERE   E.BusinessEntityID = @BusinessEntityID
                AND C.DeletedOn IS NULL AND Z.DeletedOn IS NULL
                ORDER BY E.BusinessEntityID;  -- o el campo que tenga más sentido

                UPDATE orgBusinessEntity SET Vales=0 WHERE BusinessEntityID = @BusinessEntityID
            """
        self.comando_sql(sql,[('@BusinessEntityID',business_entity_id)])


    def insertar_documento_a_recalcular(self, documento, origen):
        self.comando_sql("""
                EXEC zvwRecalcularDocumentos @DocumentID, @SourceDocumentID
                """, [('@DocumentID', documento), ('@SourceDocumentID', origen)])

    def ids_seleccionados(self):
        return [int(str(id).replace('L', '')) for id in self.gl['main'].IDs]

    def crear_directorio_af(self, directorio):
        
        ruta_directorio = self.crear_ruta_completa(self.ruta_carpeta_af, directorio)

        if not Directory.Exists(ruta_directorio):
            Directory.CreateDirectory(ruta_directorio)
    
    def obtener_directorio_documentos(self):
        """
        Devuelve el directorio Documentos del usuario en Windows (IronPython / .NET).
        Si no existe, lo crea.
        """
        ruta = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments)

        if not IO.Directory.Exists(ruta):
            IO.Directory.CreateDirectory(ruta)

        return ruta
    
    def obtener_directorio_temporal(self):
        """
        Devuelve el directorio temporal del usuario (según .NET).
        Crea la carpeta si no existe.
        """
        from System import IO

        ruta = IO.Path.GetTempPath()

        if not IO.Directory.Exists(ruta):
            IO.Directory.CreateDirectory(ruta)

        return ruta

    def existe_archivo(self, ruta_archivo):
        """
        Comprueba si un archivo existe en la ruta especificada.
        Retorna True si existe, False en caso contrario.
        """
        return File.Exists(ruta_archivo)
    
    def existe_directorio(self, ruta_directorio):
        return Directory.Exists(ruta_directorio)

    def crear_directorio(self, ruta_directorio):

        if not Directory.Exists(ruta_directorio):
            Directory.CreateDirectory(ruta_directorio)

    def copiar_todos_archivos_a_directorio(self, ruta_origen, ruta_destino):
        # Crear el directorio de destino si no existe
        if not Directory.Exists(ruta_destino):
            Directory.CreateDirectory(ruta_destino)

        # Obtener todos los archivos en el directorio de origen
        archivos = Directory.GetFiles(ruta_origen)

        # Recorrer cada archivo y copiarlo al destino
        for archivo in archivos:
            nombre_archivo = Path.GetFileName(archivo)  # Obtener solo el nombre del archivo
            ruta_destino_archivo = Path.Combine(ruta_destino, nombre_archivo)
            
            if not File.Exists(ruta_destino_archivo):
                File.Copy(archivo, ruta_destino_archivo, True)
            
            ruta_origen_archivo = Path.Combine(ruta_origen, nombre_archivo)
            self.eliminar_archivo(ruta_origen_archivo)

    def listar_archivos_directorio(self, ruta):
        # Directory.GetFiles devuelve string[]
        archivos_net = Directory.GetFiles(ruta)
        # Lo convertimos a lista de Python
        return [Path.GetFileName(a) for a in archivos_net]

    def copiar_archivo_a_directorio_af(self, ruta_origen, nombre_archivo, directorio = None):
        ruta_destino = None
        
        if directorio:
             ruta_destino_directorio = Path.Combine(self.ruta_carpeta_af, directorio)

             self.crear_directorio_af(directorio)

             ruta_destino = Path.Combine(ruta_destino_directorio, nombre_archivo)

        else:
            ruta_destino = Path.Combine(self.ruta_carpeta_af, nombre_archivo)

        if not File.Exists(ruta_destino):
            
            ruta_origen = Path.Combine(ruta_origen, nombre_archivo)
            
            if not File.Exists(ruta_origen):
                self.mostrar_mensaje('El archivo no existe en la ruta de origen')
            else:
                File.Copy(ruta_origen, ruta_destino, True)

    def valida_existencia_archivo(self, ruta_archivo, nombre_archivo):
        ruta_archivo = Path.Combine(ruta_archivo, nombre_archivo)

        return File.Exists(ruta_archivo)

    def valida_existencia_directorio(self, ruta_directorio):
        return Directory.Exists(ruta_directorio)
    
    def es_cantidad(self, text):
        text = str(text)

        if text.find('.') != -1:
            if text.replace(".", "", 1).isdigit():
                return True
        elif text.isdigit():
            return True
        else:
            return False

    def buscar_info_plantilla_html(self, modulo):
        
        info_plantilla = self.buscar_tabla("""
                SELECT Consulta, ModuloID, Plantilla, Aplicativo, Tipo, Reimpresion
                FROM zvwConsultasDeImpresion 
                WHERE ModuloID =  @ModuloID
                                           """,[('@ModuloID', modulo)])
        
        if info_plantilla.Rows.Count == 0:
            self.mostrar_mensaje('No existe definida una configuración de impresión para el modulo actual, favor de consultar con el Administrador.')
            return False
        
        return info_plantilla
    
    def valida_directorios_reporte_html(self, plantilla):
        # valida que exista el directorio plantillas y reportes_html en el directorio af si no es asi crealo
        if not self.valida_existencia_directorio(self.ruta_plantillas_af):
            self.crear_directorio(self.ruta_plantillas_af)
        
        if not self.valida_existencia_directorio(self.ruta_reportes_html_af):
            self.crear_directorio(self.ruta_reportes_html_af)

        # valida que exista el archivo en el directorio af si no es asi copialo desde el la ruta del servidor
        if not self.valida_existencia_archivo(self.ruta_plantillas_af, plantilla):
            
            if not self.valida_existencia_archivo(self.ruta_origen_plantillas, plantilla):
                self.mostrar_mensaje('No existe la plantilla ni en el servidor ni el directorio de af. Contate al Administrador.')
                return False
            
            ruta_plantilla_servidor = self.crear_ruta_completa(self.ruta_origen_plantillas, plantilla)
            ruta_plantilla = self.crear_ruta_completa(self.ruta_plantillas_af, plantilla)
            File.Copy(ruta_plantilla_servidor, ruta_plantilla, True)

        return True

    def valida_directorios_ghostprint(self):
        ruta_ghostprint = self.crear_ruta_completa(self.ruta_carpeta_comercial, 'GHOSTPRINT')
        ruta_gsprint = self.crear_ruta_completa(self.ruta_carpeta_comercial, 'GSPRINT')

        if not self.valida_existencia_directorio(ruta_ghostprint) or not self.valida_existencia_directorio(ruta_gsprint):
             
             if not self.valida_existencia_archivo(self.ruta_origen_modulos, 'impresion.zip'):
                self.mostrar_mensaje('No existen los archivos de ghostprint y gsprint en el servidor. Contate al Administrador.')
                return False
             
             ruta_comprimido_servidor = self.crear_ruta_completa(self.ruta_origen_modulos, 'impresion.zip')
             ruta_comprimido_comercial = self.crear_ruta_completa(self.ruta_carpeta_comercial, 'impresion.zip')

             File.Copy(ruta_comprimido_servidor, ruta_comprimido_comercial, True)

             self.descomprimir_archivo_zip('impresion.zip', self.ruta_carpeta_comercial)

        return True

    def descomprimir_archivo_zip(self, archivo_zip, directorio_destino):
	    # Se extraen los archivos del archivo ZIP en el directorio especificado
	    ZipFile.ExtractToDirectory(archivo_zip, directorio_destino)             

    def eliminar_archivo(self, ruta_archivo):
        File.Delete(ruta_archivo)

    def actualizar_total_factura_a_pedidos_relacionados_cayal(self, documento):
        # esta funcion toma el total de la factura recalculada recien generada desde el modulo de pedidos
        # actualiza ese total en el pedido y todos los pedidos relacionados que dieron origen a la factura

        # busca el total del documento recalculado
        total = self.buscar_valor('SELECT ISNULL(Total,0) Total FROM docDocument WHERE DocumentID = @Documento', [('@Documento',documento)])

        #busca el pedido relacionado al documento 
        order_document_id = self.buscar_valor(
            'SELECT ISNULL(OrderDocumentID, 0) OrderDocumentID FROM zvwDocumentosRecalculadosCayal WHERE  DocumentID = @Documento AND OrderDocumentID <>0',
            [('@Documento',documento)])
        
        if order_document_id == 0:
            return
        
        #busca los pedidos relacionados al mismo 
        pedidos = self.buscar_tabla("""
                    SELECT OrderDocumentID
                    FROM docDocumentOrderCayal
                    WHERE RelatedOrderID = @OrderDocumentID
                    """,[('@OrderDocumentID',order_document_id)])
        
        # actualiza cada pedido relacionado con el total del documento
        if pedidos.Rows.Count > 0:
            for reg in pedidos.Rows:
                order_document_id_related = reg['OrderDocumentID']
                
                self.comando_sql("""
                    UPDATE docDocumentOrderCayal SET FinalTotal=@Total WHERE OrderDocumentID = @OrderDocumentID
                    """,
                             [('@Total', total), ('@OrderDocumentID',order_document_id_related)])

        # actualiza el propio pedido con el total del documento
        self.comando_sql('UPDATE docDocumentOrderCayal SET FinalTotal=@Total WHERE DocumentID = @DocumentID',
                             [('@Total', total), ('@DocumentID',documento)])
        
    def actualizar_totales_factura_global(self, documento):
        datos = self.buscar_tabla("""
            SELECT SUM(D.SubTotal) Subtotal, SUM(D.TotalTax) Impuestos, SUM(D.Total) Total
            FROM docDocument D 
            WHERE CancelledOn IS NULL AND D.DestinationDocumentID = @Documento AND Globalized = 1
        """,[('@Documento', documento)])

        if datos.Rows.Count == 1:
            subtotal = datos.Rows[0]['Subtotal']
            impuestos = datos.Rows[0]['Impuestos']
            total = datos.Rows[0]['Total']

            self.comando_sql("""
                UPDATE DocDocument SET SubTotal=@Subtotal, TotalTax=@Impuestos, Total=@Total WHERE DocumentID = @Documento
            """,[('@Subtotal', subtotal), ('@Impuestos', impuestos), ('@Total', total), ('@Documento', documento),])

    def crear_salida_por_facturacion_anticipada(self, pedido, factura_anticipada, tipo_factura, usuario_id):
        partidas = self.buscar_partidas_documento(pedido)
        salida = 0
                    
        for partida in partidas.Rows:
            item = partida['DocumentItemID']
            precio = partida['UnitPrice']
            costo = partida['CostPrice']
            cantidad = partida['Quantity']
            product_id = partida['ProductID']
            total = partida['Subtotal']
                        
            if salida == 0:
                salida = self.crear_documento(0, 'SA', 0, 203, usuario_id, 0)
                self.clasificar_movimiento_almacen(salida, 'salida', 18)
                                
                self.relacionar_documentos(pedido, origen = None, destino = salida)
                self.relacionar_documentos(salida, origen = pedido, destino = None)
                        
            self.insertar_producto(salida, product_id, 2, cantidad, precio, costo, total, 0, 203)
                        
        self.recalcular_documento(salida)
        self.actualizar_costos_documento(salida)
        self.normalizar_salida_anticipada(factura_anticipada, pedido, salida, usuario_id, tipo_factura)
    
    def buscar_notas_con_impuesto_ieps_cuota(self, global_document_id):
        return self.buscar_tabla("""
            SELECT DISTINCT D.DocumentID,
              ISNULL(D.FolioPrefix, '')+ISNULL(D.Folio, '') DocFolio
            FROM docDocument D INNER JOIN
                docDocumentItem DT ON D.DocumentID = DT.DocumentID
            WHERE D.ModuleID = 158
            AND DT.TaxTypeID IN (18,19,20)
            AND D.CancelledOn IS NULL
            AND D.DestinationDocumentID = @Documento
        """,[('@Documento', global_document_id)])

    def borrar_cobro(self, financial_operation_id, document_id, user_id):
        # Ejecuta todo en un batch transaccional
        self.comando_sql("""
        BEGIN TRY
            BEGIN TRAN;

            DECLARE @FinancialOperationID int = @FinancialOperacionID;
            DECLARE @DocumentID           int = @DocumentIDParam;
            DECLARE @UserID               int = @UserIDParam;

            -- Borrar SOLO la(s) aplicación(es) de este FO al documento
            UPDATE docDocumentPayment
            SET DeletedBy = @UserID,
                DeletedOn = GETDATE()
            WHERE FinancialOperationID = @FinancialOperationID
            AND DocumentID           = @DocumentID
            AND DeletedOn IS NULL;

            -- Si ya no quedan aplicaciones de ese FO, marcarlo borrado
            IF NOT EXISTS (
                SELECT 1
                FROM docDocumentPayment
                WHERE FinancialOperationID = @FinancialOperationID
                AND DeletedOn IS NULL
            )
            BEGIN
                UPDATE docFinancialOperation
                SET DeletedBy = @UserID,
                    DeletedOn = GETDATE()
                WHERE FinancialOperationID = @FinancialOperationID
                AND DeletedOn IS NULL;
            END

            -- Recalcular totales del documento
            DECLARE @NewTotalPaid decimal(18,2) =
            ISNULL((
                SELECT SUM(Amount)
                FROM docDocumentPayment
                WHERE DocumentID = @DocumentID
                AND DeletedOn IS NULL
            ), 0);

            DECLARE @Total decimal(18,2), @CancelledOn datetime;
            SELECT @Total = Total, @CancelledOn = CancelledOn
            FROM docDocument WITH (UPDLOCK, ROWLOCK)
            WHERE DocumentID = @DocumentID;

            DECLARE @EffectiveTotal decimal(18,2) = CASE WHEN @CancelledOn IS NULL THEN @Total ELSE 0 END;
            DECLARE @NewBalance decimal(18,2)     = @EffectiveTotal - @NewTotalPaid;

            DECLARE @NewStatusPaidID int =
                CASE 
                WHEN @NewTotalPaid = 0   THEN 3
                WHEN @NewBalance   = 0   THEN 1
                ELSE 2
                END;

            UPDATE docDocument
            SET TotalPaid    = @NewTotalPaid,
                Balance      = @NewBalance,
                StatusPaidID = @NewStatusPaidID
            WHERE DocumentID = @DocumentID;

            COMMIT;
        END TRY
        BEGIN CATCH
            IF XACT_STATE() <> 0 ROLLBACK;
            THROW;
        END CATCH;
        """, [
            (u'@FinancialOperacionID', financial_operation_id),
            (u'@DocumentIDParam',      document_id),
            (u'@UserIDParam',          user_id),
        ])
        
    def crear_global_impuestos_ieps_cuota(self, global_document_id):
        # esta funcion se crea por la necesidad de timbrar documentos con impuesto especial IEPS cuota RECA
        tabla = self.buscar_notas_con_impuesto_ieps_cuota(global_document_id)
        if tabla.Rows.Count > 0:

            # busca el usuario al que pertenece la global
            user_id = self.buscar_valor('SELECT CreatedBy FROM docDocument WHERE DocumentID = @Documento', 
                              [('@Documento', global_document_id)])

            # crea el documento que será de tipo factura global entregada
            factura_id = self.crear_documento(tipo_cfd=1,
                                               prefijo='FNV',
                                               business_entity_id=8179,
                                               modulo_id=1319,
                                               usuario_id=user_id, 
                                               sucursal_id=0)

            # nueve los items para que pertenezcan a este documento
            for reg in tabla.Rows:
                documento = reg['DocumentID']
                folio_nota = reg['DocFolio']

                partidas = self.buscar_partidas_documento(documento)

                for partida in partidas.Rows:
                    product_id = partida['ProductID']
                    precio = partida['UnitPrice']
                    costo = partida['CostPrice']
                    cantidad = partida['Quantity']
                    total = partida['Subtotal']

                    self.insertar_producto(factura_id,
                                           product_id,
                                            2, #depot_id
                                            cantidad,
                                            precio,
                                            costo,
                                            total,
                                            1, #tipo_captura
                                            1319 #modulo id
                                            )

                # relaciona cada nota con la nueva factura
                self.comando_sql('UPDATE docDocument SET DestinationDocumentID=@FacturaGlobal WHERE DocumentID=@Documento',
                                 [('@FacturaGlobal', factura_id), ('@Documento', documento)])
                
                # borrar la nota de la factura global
                self.comando_sql("""
                    UPDATE docDocumentItem SET DocumentID = 0,  DeletedBy=89, DeletedOn=GETDATE()
                    WHERE DocumentID = @FacturaGlobal AND ProductKey = @FolioNota
                    """,[('@FacturaGlobal', global_document_id), ('@FolioNota', folio_nota)])
                
            # recalcula la nueva factura
            self.recalcular_documento(factura_id)

            # actualizar_folio
            folio = self.buscar_valor("""
                SELECT CASE WHEN MAX(ISNULL(Folio,0)) < M.DocNumberFrom THEN DocNumberFrom ELSE MAX(CAST(Folio AS bigint))+1 END
									FROM docDocument D INNER JOIN
										engDocumentFolio M ON D.ModuleID=M.ModuleID
									WHERE M.ModuleID=50
                                    GROUP BY M.DocNumberFrom
            """)

            # marca el documento para que aparezca en el modulo de facturas globales por nota
            self.comando_sql("""
                UPDATE docDocumentCFD SET CFDStatusID = 0, ReceptorUsoCFDI  = 'S01', MetodoPago = 'PUE', FormaPago = '01' 
                WHERE DocumentID = @Documento

                UPDATE docDocument SET ModuleID = 50, YearGlobalInfo=2000, Folio=@Folio WHERE DocumentID = @Documento
            """,
                              [('@Documento', factura_id),
                               ('@Folio', folio)
                               ])

    def buscar_correos_pendientes_cajeros(self, user_id):
        tabla = self.buscar_tabla("""
			SELECT D.DocumentID
            FROM docDocument D INNER JOIN
                docDocumentCFD CFD ON D.DocumentID=CFD.DocumentID
            WHERE CFD.UserID=@UserID 
            AND D.chkCustom1=0
            AND D.CancelledOn IS NULL 
            AND D.EmailSend=0 
            AND D.ModuleID IN (1319,1400,21)
			UNION ALL
			SELECT D.DocumentID
			FROM docDocument D INNER JOIN
                docDocumentCFD CFD ON D.DocumentID=CFD.DocumentID
			WHERE CFD.UserID=@UserID 
			AND D.ModuleID IN (1400, 21)
			AND D.chkCustom1=1
			AND D.CancelledOn IS NULL 
            AND D.EmailSend=0 
			AND D.Custom3 = 1040
        """,[('@UserID ', user_id)])

        return False if tabla.Rows.Count == 0 else True 

    def intercambiar_rfc(self, business_entity_id, user_id):

        def actualizar_bitacora(valor_anterior, valor_nuevo, incidencia, zone_name, usuario, official_name):
            try:
                self.comando_sql(""" 
                    INSERT INTO zvwBitacoraCambiosClientesT (IDEmpresa, Fecha, Cliente, Incidencia, ValorAnterior, ValorNuevo, Ruta, Usuario)
                    VALUES (@BusinessEntityID, GETDATE(), @Cliente, @Incidencia, @ValorAnterior, @ValorNuevo, @Ruta, @Usuario)
                """,[('@BusinessEntityID', business_entity_id),
                    ('@Cliente', official_name),
                    ('@Incidencia', incidencia),
                    ('@ValorAnterior', valor_anterior),
                    ('@ValorNuevo', valor_nuevo),
                    ('@Ruta', zone_name),
                    ('@Usuario', usuario)])
                
            except:
                raise Exception('Hubo un error al intentar actualizar la Bitácora')
            
        if business_entity_id == 8179:
            self.mostrar_mensaje('No se debe cambiar los datos del cliente PUBLICO EN GENERAL.')
            return
            
        if business_entity_id == 9277:
            self.mostrar_mensaje('No se debe cambiar los datos del cliente PG')
            return
            
        # actualizamos primero los valores al iniciar 
        
        
        info_cliente = self.buscar_tabla('SELECT * FROM [dbo].[zvwBuscarInfoCliente-BusinessEntityID](@BusinessEntityID)',
                        [('@BusinessEntityID',int(business_entity_id))])
        
        if not info_cliente:
            self.mostrar_mensaje('No se encontró información relacionada al cliente.')
            return
        
        cayal_customer_type_id = info_cliente.Rows[0]['CayalCustomerTypeID']
        
        if cayal_customer_type_id != 2:
            self.mostrar_mensaje('Cliente no válido para intercambio de RFC')
            return
            
        zone_id = info_cliente.Rows[0]['ZoneID']
        zone_name = self.buscar_valor('SELECT ZoneName FROM orgZone WHERE ZoneID = @ZoneID',[('@ZoneID', zone_id)])
        user_name = self.buscar_nombre_usuario(user_id)
        official_name = info_cliente.Rows[0]['OfficialName']
        company_type_name = info_cliente.Rows[0]['CompanyTypeName']
        official_number = info_cliente.Rows[0]['OfficialNumber']
        
        official_number_saved = self.buscar_valor('SELECT Custom3 FROM orgBusinessEntity WHERE BusinessEntityID = @BusinessEntityID',
        [('@BusinessEntityID',business_entity_id)])
        
        company_type_name_saved = self.buscar_valor('SELECT ResRegimenFiscal FROM orgBusinessEntity WHERE BusinessEntityID = @BusinessEntityID',
        [('@BusinessEntityID',business_entity_id)])
            
        if official_number =='XAXX010101000' and len(official_number_saved) > 11:
            
            #Validar que el RFC sea de persona fisica
            if official_number[4:5] == '0':
                self.comando_sql("""
                    UPDATE orgBusinessEntity SET BusinessEntityTypeID = 2,
                                                CategoryTypeID = 1,
                                                CompanyTypeName = @RegimenFiscalGuardado
                                            WHERE BusinessEntityID = @BusinessEntityID
                                            
                    UPDATE orgBusinessEntityMainInfo SET OfficialNumber = @OfficialNumber WHERE BusinessEntityID = @BusinessEntityID
                        
                """,[('@RegimenFiscalGuardado', company_type_name_saved),
                    ('@OfficialNumber', official_number_saved),
                    ('@BusinessEntityID', business_entity_id)])
                
                #Afecta bitácora
                actualizar_bitacora('XAXX010101000',
                                    official_number_saved,
                                    "ACTUALIZACIÓN DE RFC A PERSONA FISICA POR CANCELACION DE DOCTO",
                                    zone_name,
                                    user_name,
                                    official_name)

                actualizar_bitacora('616 - Sin obligaciones fiscales',
                                    company_type_name_saved,
                                    "ACTUALIZACIÓN DE REGIMEN FISCAL A PERSONA FISICA POR CANCELACION DE DOCTO",
                                    zone_name,
                                    user_name,
                                    official_name)
                        
                #De lo contrario es persona moral
            else:
                self.comando_sql("""
                        UPDATE orgBusinessEntity 
                        SET BusinessEntityTypeID = 1,
                            CategoryTypeID = 1,
                            CompanyTypeName = @CompanyTypeName
                        WHERE BusinessEntityID = @BusinessEntityID;
                    
                        UPDATE orgBusinessEntityMainInfo 
                        SET OfficialNumber = @RFCGuardado 
                        WHERE BusinessEntityID = @BusinessEntityID;
                    """, [
                        ('@CompanyTypeName', company_type_name_saved),
                        ('@RFCGuardado', official_number_saved),
                        ('@BusinessEntityID', business_entity_id)
                    ])
                
                #Afecta bitácora
                actualizar_bitacora('XAXX010101000',
                                    official_number_saved,
                                    "ACTUALIZACIÓN DE RFC A PERSONA MORAL POR CANCELACION DE DOCTO",
                                    zone_name,
                                    user_name,
                                    official_name)
                                    
                actualizar_bitacora('616 - Sin obligaciones fiscales',
                                    company_type_name_saved,
                                    "ACTUALIZACIÓN DE REGIMEN FISCAL A PERSONA FISICA POR CANCELACION DE DOCTO",
                                    zone_name,
                                    user_name,
                                    official_name)
                
        if official_number != 'XAXX010101000':
            self.comando_sql("""
                    UPDATE orgBusinessEntity
                    SET Custom3 = @Custom3,
                        ResRegimenFiscal = @ResRegimenFiscal,
                        BusinessEntityTypeID = 2,
                        CategoryTypeID = 2,
                        CompanyTypeName = @CompanyTypeName
                    WHERE BusinessEntityID = @BusinessEntityID;
                
                    UPDATE orgBusinessEntityMainInfo
                    SET OfficialNumber = @OfficialNumberMain
                    WHERE BusinessEntityID = @BusinessEntityID;
                """, [
                    ('@Custom3', official_number),
                    ('@ResRegimenFiscal', company_type_name),
                    ('@CompanyTypeName', '616 - Sin obligaciones fiscales'),
                    ('@OfficialNumberMain', 'XAXX010101000'),
                    ('@BusinessEntityID', business_entity_id)
                ])
            
            #Afecta bitácora
            actualizar_bitacora(official_number_saved,
                                'XAXX010101000',
                                "ACTUALIZACIÓN DE RFC A PUBLICO EN GENERAL POR CANCELACION DE DOCTO",
                                zone_name,
                                user_name,
                                official_name)
                                    
            actualizar_bitacora(company_type_name_saved,
                                '616 - Sin obligaciones fiscales',
                                "ACTUALIZACIÓN DE REGIMEN FISCAL A PUBLICO EN GENERAL POR CANCELACION DE DOCTO",
                                zone_name,
                                user_name,
                                official_name)
        
        if len(official_number)<1:
            self.comando_sql("""
                UPDATE orgBusinessEntity
                SET BusinessEntityTypeID = 2,
                    CategoryTypeID = 2,
                    CompanyTypeName = @CompanyTypeName
                WHERE BusinessEntityID = @BusinessEntityID;
            
                UPDATE orgBusinessEntityMainInfo
                SET OfficialNumber = @OfficialNumber
                WHERE BusinessEntityID = @BusinessEntityID;
            """, [
                ('@CompanyTypeName', '616 - Sin obligaciones fiscales'),
                ('@OfficialNumber', 'XAXX010101000'),
                ('@BusinessEntityID', business_entity_id)
            ])
            
            #Afecta bitácora
            actualizar_bitacora(official_number_saved,
                                'XAXX010101000',
                                "ACTUALIZACIÓN DE RFC A PUBLICO EN GENERAL POR CANCELACION DE DOCTO",
                                zone_name,
                                user_name,
                                official_name)
                                    
            actualizar_bitacora(company_type_name_saved,
                                '616 - Sin obligaciones fiscales',
                                "ACTUALIZACIÓN DE REGIMEN FISCAL A PUBLICO EN GENERAL POR CANCELACION DE DOCTO",
                                zone_name,
                                user_name,
                                official_name)
    
    def homologar_direccion_fiscal(self, business_entity_id):
        self.comando_sql("""
           UPDATE ADT
            SET
                ADT.StateProvince      = EM.AddressFiscalStateProvince, 
                ADT.City               = EM.AddressFiscalCity,
                ADT.Municipality       = EM.AddressFiscalMunicipality,
                ADT.Street             = EM.AddressFiscalStreet,
                ADT.Comments           = EM.AddressFiscalComments,
                ADT.CountryCode        = EM.AddressFiscalCountryCode,
                ADT.CityCode           = EM.AddressFiscalCityCode, 
                ADT.MunicipalityCode   = EM.AddressFiscalMunicipalityCode, 
                ADT.Telefono           = EM.BusinessEntityPhone
            FROM orgBusinessEntityMainInfo EM
            INNER JOIN orgAddressDetail ADT ON EM.AddressFiscalDetailID = ADT.AddressDetailID
            WHERE
                ADT.AddressDetailID = (SELECT AddressFiscalDetailID from orgBusinessEntityMainInfo WHERE BusinessEntityID = @business_entity_id)
                AND (
                    ISNULL(ADT.StateProvince, '')       <> ISNULL(EM.AddressFiscalStateProvince, '') OR
                    ISNULL(ADT.City, '')                <> ISNULL(EM.AddressFiscalCity, '') OR
                    ISNULL(ADT.Municipality, '')        <> ISNULL(EM.AddressFiscalMunicipality, '') OR
                    ISNULL(ADT.Street, '')              <> ISNULL(EM.AddressFiscalStreet, '') OR
                    ISNULL(ADT.Comments, '')            <> ISNULL(EM.AddressFiscalComments, '') OR
                    ISNULL(ADT.CountryCode, '')         <> ISNULL(EM.AddressFiscalCountryCode, '') OR
                    ISNULL(ADT.CityCode, '')            <> ISNULL(EM.AddressFiscalCityCode, '') OR
                    ISNULL(ADT.MunicipalityCode, '')    <> ISNULL(EM.AddressFiscalMunicipalityCode, '') OR
                    ISNULL(ADT.Telefono, '')            <> ISNULL(EM.BusinessEntityPhone, '')
                );

        """,[('@business_entity_id', business_entity_id)])
    
    def homologar_precios_oferta_vs_precios(self):
        self.comando_sql("""
            UPDATE OFED SET PrecioOferta = SalePrice
            FROM zvwOfertasCayal OFE INNER JOIN
                zvwOfertasCayaldetalle OFED ON OFE.DocumentID = OFED.DocumentID INNER JOIN
                orgProductCustomerTypeSalePrice P ON OFED.ProductID = P.ProductID
            WHERE OFE.Status = 1 
            AND OFED.Lista = P.CustomerTypeID 
            AND P.ProductID = OFED.ProductID
            AND P.SalePrice != OFED.PrecioOferta
        """)
    
    def normaliza_kardex_documentos_cancelados(self):
        self.comando_sql("""
            -- Elimina los registros de 'orgProductKardex' asociados a documentos eliminados o cancelados
            DECLARE @ultimaTransaccionID BIGINT
            DECLARE @transaccionesPendientes INT

            -- Obtener la transacción más reciente asociada a documentos eliminados o cancelados
            SET @ultimaTransaccionID = (
                SELECT MAX(k.StockTransactionID)
                FROM docDocument d
                INNER JOIN orgProductKardex k ON d.DocumentID = k.DocumentID
                WHERE d.DeletedOn IS NOT NULL OR d.CancelledOn IS NOT NULL
            )

            -- Contar cuántas transacciones están asociadas a documentos eliminados o cancelados
            SET @transaccionesPendientes = (
                SELECT COUNT(k.StockTransactionID)
                FROM docDocument d
                INNER JOIN orgProductKardex k ON d.DocumentID = k.DocumentID
                WHERE d.DeletedOn IS NOT NULL OR d.CancelledOn IS NOT NULL
            )

            -- Iterar y eliminar cada transacción una por una
            WHILE @transaccionesPendientes > 0
            BEGIN
                -- Eliminar la transacción actual
                DELETE FROM orgProductKardex
                WHERE StockTransactionID = @ultimaTransaccionID

                -- Decrementar el contador de transacciones pendientes
                SET @transaccionesPendientes = @transaccionesPendientes - 1

                -- Obtener la siguiente transacción más reciente
                SET @ultimaTransaccionID = (
                    SELECT MAX(k.StockTransactionID)
                    FROM docDocument d
                    INNER JOIN orgProductKardex k ON d.DocumentID = k.DocumentID
                    WHERE d.DeletedOn IS NOT NULL OR d.CancelledOn IS NOT NULL
                )
            END
        """)

    def normalizar_cantidad_residual_saldo_facturas(self):
        self.comando_sql("""
            -- Normaliza el saldo residual (en notación científica) en los documentos de facturación
            -- Establece el balance a cero si es menor a 0.2 y la diferencia entre Total y TotalPagado es menor a 1

            DECLARE @ultimoDocumentoID INT
            DECLARE @documentosPendientes INT

            -- Obtener el primer documento que cumple con los criterios
            SET @ultimoDocumentoID = (
                SELECT MAX(DOCUMENTID)
                FROM docDocument
                WHERE Balance > 0 AND Balance < 0.2
                AND ModuleID IN (21, 1400, 1319, 152)
            )

            -- Contar cuántos documentos cumplen los criterios
            SET @documentosPendientes = (
                SELECT COUNT(DOCUMENTID)
                FROM docDocument
                WHERE Balance > 0 AND Balance < 0.2
                AND ModuleID IN (21, 1400, 1319, 152)
            )

            -- Iterar hasta procesar todos los documentos que cumplen con los criterios
            WHILE @documentosPendientes > 0
            BEGIN
                -- Actualizar el documento: poner Balance en cero y marcar como pagado
                UPDATE docDocument
                SET Balance = 0,
                    StatusPaidID = 1
                WHERE DocumentID = @ultimoDocumentoID
                AND Total - TotalPaid < 1

                -- Reducir el contador de documentos pendientes
                SET @documentosPendientes = @documentosPendientes - 1

                -- Obtener el siguiente documento a procesar
                SET @ultimoDocumentoID = (
                    SELECT MAX(DOCUMENTID)
                    FROM docDocument
                    WHERE Balance > 0 AND Balance < 0.2
                    AND ModuleID IN (21, 1400, 1319, 152)
                )
            END
        """)
    
    def normalizar_totales_vs_partidas(self):
        self.comando_sql("""
            -- PARCHEA EL BUG QUE IMPIDE QUE EL SUBTOTAL (Total) DE ALGUNAS PARTIDAS 
            -- EN docDocumentItem SE CALCULE CORRECTAMENTE
            -- ESTO OCASIONA DIFERENCIAS ENTRE EL DETALLE DE VENTAS Y LOS CFDI VIGENTES

            UPDATE dt
            SET dt.Total = CAST(ROUND(CONVERT(MONEY, dt.Quantity * dt.UnitPrice, 1), 2, 0) AS DECIMAL(18, 2))
            FROM docDocument d
            INNER JOIN docDocumentItem dt ON d.DocumentID = dt.DocumentID
            WHERE 
                -- Solo partidas que no tienen DatastoreID
                dt.DatastoreID IS NULL

                -- Módulos relevantes: Facturación, Ventas, etc.
                AND d.ModuleID IN (21, 1316, 1319, 967)

                -- Documento no cancelado
                AND d.CancelledOn IS NULL

                -- Sin descuento ni retención
                AND dt.DiscountPerc = 0
                AND dt.RetentionPerc = 0

                -- Fecha de creación entre el 1 de noviembre de 2022 y hoy
                AND CAST(d.CreatedOn AS DATE) BETWEEN CAST('2022-11-01' AS DATE) AND CAST(GETDATE() AS DATE)

                -- Solo actualizar si hay diferencia entre el cálculo esperado y el Total actual
                AND CAST(ROUND(CONVERT(MONEY, dt.Quantity * dt.UnitPrice, 1), 2, 0) AS DECIMAL(18, 2)) 
                    <> CAST(ROUND(CONVERT(MONEY, dt.Total), 2, 0) AS DECIMAL(18, 2))
        """)
    def obtener_facturas_mayoreo(self, usuario_id = 0):

        self.buscar_valor

        self.comando_sql("""
                DECLARE @hoy date = CAST(SYSDATETIME() AS date);
                EXEC dbo.usp_Rebuild_DocListCache @FromDate=@hoy, @ToDate=@hoy, @ChkCustom1=NULL, @OnlyDue=0, @Skip=0, @Take=0;
            """)
        
        user_group_id = self.buscar_valor('SELECT UserGroupID FROM engUser WHERE UserID = @UserID',[('@UserID', usuario_id)])
        
        if user_group_id == 11:
            self.comando_sql("""
                DECLARE @hoy date = CAST(SYSDATETIME() AS date);
                EXEC dbo.usp_Rebuild_DocListCache @FromDate=@hoy, @ToDate=@hoy, @ChkCustom1=NULL, @OnlyDue=0, @Skip=0, @Take=0;
            """)
        else:
            self.comando_sql("""
                EXEC dbo.usp_Rebuild_DocListCache
                    @FromDate = NULL,
                    @ToDate   = NULL,
                    @ChkCustom1 = NULL,
                    @OnlyDue  = 1,      -- solo adeudos
                    @Skip     = 0,
                    @Take     = 0;
            """)

    def buscar_pendientes_timbrado_minisuper(self, user_id):
        nombre_usuario = self.buscar_nombre_usuario(user_id)
        pendientes  = self.buscar_tabla("""
            SELECT DocFolio 
            FROM  vwLBSDocCustomerInvoiceList1400
            WHERE CFDStatusID = 0 
            AND [Fecha Canc] IS NULL 
            AND Capturista = @UserName
        """,[('@UserName', nombre_usuario)])

        if pendientes.Rows.Count == 0:
            return True
        
        self.mostrar_mensaje('Tiene pendientes de timbrar en el módulo de ventas Minisuper.')
        return False
    
    def actualizar_monto_cobro_uuid(self, uuid=None, document_id=0):
        if not uuid and document_id == 0:
            self.mostrar_mensaje('La función no se ejecutará')
            return
        
        if document_id == 0:
            document_id = self.buscar_valor("""
                SELECT DR.DocumentID
                FROM zvwDocumentosRecalculadosCayal DR
                INNER JOIN docDocument D ON DR.DocumentID = D.DocumentID
                WHERE
                DR.UUID = @UUID
                """, [('@UUID', uuid)])
            
        consulta_cobro = self.buscar_tabla("""        
            SELECT TOP 1 
                DF.FinancialOperationID,
                DF.Amount,
                DP.SaldoInsoluto,
                (SELECT SUM(DF2.Amount)
                FROM docDocumentPayment DP2
                INNER JOIN docFinancialOperation DF2 
                    ON DP2.FinancialOperationID = DF2.FinancialOperationID
                WHERE DP2.DocumentID = @DocumentID
                AND DF2.DeletedOn IS NULL
                ) AS TotalAmount
            FROM docDocumentPayment DP
            INNER JOIN docFinancialOperation DF 
                ON DP.FinancialOperationID = DF.FinancialOperationID
            WHERE DP.DocumentID = @DocumentID
                AND DF.DeletedOn IS NULL
                AND DP.SaldoInsoluto <> 0
            ORDER BY DF.FinancialOperationID DESC;
            """, [('@DocumentID', document_id)])
                
        if consulta_cobro.Rows.Count != 0:
            
            financial_operation_id = consulta_cobro.Rows[0]['FinancialOperationID']
            monto_cobro = consulta_cobro.Rows[0]['Amount']
            total_cobrado = consulta_cobro.Rows[0]['TotalAmount']
            saldo_insoluto = consulta_cobro.Rows[0]['SaldoInsoluto']
            
            total_documento = self.buscar_valor("""
               SELECT 
                    CAST(ISNULL(D.Total, 0) AS DECIMAL(18,6)) AS Total
                FROM docDocument AS D
                WHERE D.DocumentID = @DocumentID
            """, [('@DocumentID', document_id)])

            diferencia = abs(total_documento -  total_cobrado)
            if diferencia < .1:
                nuevo_monto = monto_cobro - diferencia if saldo_insoluto < 0 else monto_cobro + diferencia
                
                self.comando_sql(
                    """
                    DECLARE @FinancialOperationID INT  = @_FinancialOperationID;
                    DECLARE @Amount DECIMAL(18, 2)     = @_Amount;      -- más preciso que FLOAT
                    DECLARE @DocumentID INT            = @_DocumentID;

                    -- 1 Actualiza el pago asociado
                    UPDATE docDocumentPayment
                    SET 
                        Amount = @Amount,
                        AmountPaidCurrency = @Amount,
                        SaldoInsoluto = 0
                    WHERE FinancialOperationID = @FinancialOperationID;

                    -- 2 Actualiza la operación financiera
                    UPDATE docFinancialOperation
                    SET 
                        Amount = @Amount,
                        AmountRate = @Amount,
                        FinancialEntityAmount = @Amount,
                        TotalLetter = dbo.FNCANTIDADCONLETRA(@Amount)
                    WHERE FinancialOperationID = @FinancialOperationID;

                    -- 3 Recalcula el total pagado del documento
                    UPDATE D
                    SET D.TotalPaid = ISNULL(SUMAS.TotalPagado, 0),
                        D.Balance = 0,
                        D.StatusPaidID = 1
                    FROM docDocument D
                    OUTER APPLY (
                        SELECT SUM(DF2.Amount) AS TotalPagado
                        FROM docDocumentPayment DP2
                        INNER JOIN docFinancialOperation DF2 
                            ON DP2.FinancialOperationID = DF2.FinancialOperationID
                        WHERE DP2.DocumentID = @DocumentID
                        AND DF2.DeletedOn IS NULL
                    ) AS SUMAS
                    WHERE D.DocumentID = @DocumentID;

                    """, [('@_FinancialOperationID', financial_operation_id),
                          ('@_Amount', nuevo_monto),
                          ('@_DocumentID', document_id)
                          ])
                
    def crear_registro_impresion(self, module_id, user_id, document_id = 0, uuid = None, motivo_id = 1):
        if uuid: 
            document_id = self.buscar_valor('SELECT DISTINCT DocumentID from zvwDocumentosRecalculadosCayal WHERE UUID = @UUID',
                                              [('@UUID', uuid)]
                                             )
        if document_id != 0:
            self.comando_sql("""
                INSERT INTO zvwhistorialimpresiones (DocumentID, Impreso, ImpresoPor, ModuloID, MotivoID)
                        VALUES (@DocumentID, GETDATE(), @UserID, @ModuleID, @MotivoID)

                UPDATE docDocument SET PrintedOn = GETDATE(), PrintedBy = @UserID WHERE DocumentID = @DocumentID
                
                """, [('@DocumentID', document_id), ('@UserID', user_id), ('@ModuleID', module_id),  ('@MotivoID', motivo_id)])
    
    def obtener_impresoras(self, ruta_archivo):
        """
        Lee un archivo cuyo contenido tiene la forma:
            {"primaria": "IMPRESORA_ADMIN", "secundaria": "IMPRESORA MAYOREO"}
        
        Retorna: (primaria, secundaria)
        Si hay error: (None, None)
        """

        try:
            # Verificar si el archivo existe (Acceso Fácil)
            if not self.existe_archivo(ruta_archivo):
                return None, None

            # Leer archivo manualmente
            f = open(ruta_archivo, "r")
            contenido = f.read().strip()
            f.close()

            # Remover llaves exteriores del "json"
            if contenido.startswith("{") and contenido.endswith("}"):
                contenido = contenido[1:-1]

            partes = contenido.split(",")

            primaria = None
            secundaria = None

            # Parse manual
            for parte in partes:
                parte = parte.strip()
                if ":" not in parte:
                    continue

                k, v = parte.split(":", 1)

                k = k.strip().replace('"', "")
                v = v.strip().replace('"', "")

                if k == "primaria":
                    primaria = v
                elif k == "secundaria":
                    secundaria = v

            return primaria, secundaria

        except Exception:
            return None, None

    def normalizar_credito_excedente(self, uuid=None, document_id=0):
        if not uuid and document_id == 0:
            self.mostrar_mensaje('La función no se ejecutará')
            return

        if document_id == 0:
            document_id = self.buscar_valor("""
                SELECT DR.DocumentID
                FROM zvwDocumentosRecalculadosCayal DR
                INNER JOIN docDocument D ON DR.DocumentID = D.DocumentID
                WHERE
                DR.UUID = @UUID
                """, [('@UUID', uuid)])

        consulta_info = self.buscar_tabla(
            """
            SELECT BusinessEntityID, ISNULL(Balance,0) AS Balance, ZoneID
            FROM [dbo].[zvwBuscarInfoDocumentoCayal-DocumentID](@DocumentID)
            """,
            [('@DocumentID', document_id)]
        )

        if consulta_info.Rows.Count == 0:
            return False

        business_entity_id =  consulta_info.Rows[0]['BusinessEntityID']
        balance =  consulta_info.Rows[0]['Balance']
        zone_id = consulta_info.Rows[0]['ZoneID']

        # Solo se normaliza si el documento está en balance cero
        if zone_id != 1040:
            return False

        if balance == 0:
            self.comando_sql(
                """
                UPDATE docDocument 
                SET CreditExceededAmount = @CreditExceededAmount
                WHERE DocumentID = @DocumentID
                """,
                [
                    ('@DocumentID', document_id),
                    ('@CreditExceededAmount', 0)
                ]
            )
            return False

        remaining_credit = self.buscar_valor(
            """
            SELECT RemainingCredit
            FROM [dbo].[zvwBuscarInfoCliente-BusinessEntityID](@BusinessEntityID)
            """,
            [('@BusinessEntityID', business_entity_id)]
        )

        if remaining_credit is None:
            return False

        if remaining_credit < 0:
            self.comando_sql(
                """
                UPDATE docDocument 
                SET CreditExceededAmount = @CreditExceededAmount
                WHERE DocumentID = @DocumentID
                """,
                [
                    ('@DocumentID', document_id),
                    ('@CreditExceededAmount', abs(remaining_credit))
                ]
            )
            return True

        return False

    def obtener_business_entity_id(self, document_id = 0):
        return self.buscar_valor('SELECT BusinessEntityID FROM [zvwBuscarBusinessEntityID-DocumentID](@Documento)',
                         [('@Documento', document_id)])

    def cancelar_pedidos_abiertos(self):
        consulta = self.buscar_tabla("""
        		SELECT OrderDocumentID
        		FROM docDocumentOrderCayal
        		WHERE
        			 StatusID = 1
        	""")

        if consulta.Rows.Count == 0:
            return

        for reg in consulta.Rows:
            order_document_id = reg['OrderDocumentID']
            comentario = 'Pedido no procesado por ningún usuario.'
            self.comando_sql("""
                UPDATE docDocumentOrderCayal SET CancelledOn = GETDATE(),
                                                CancelledBy = @UserID,
                                                CancelledComment = @CancelledComment,
                                                CancelledReasonID = @CancelledReasonID,
                                                StatusID = 10
                WHERE OrderDocumentID = @OrderDocumentID
                           """, [
                ('@OrderDocumentID',order_document_id),
                ('@UserID',90),
                ('@CancelledComment',comentario),
                ('@CancelledReasonID',73)
                ])

            self.insertar_registro_bitacora_pedidos(order_document_id=order_document_id,
                                                    change_type_id=10,
                                                    user_id=90,
                                                    comments=comentario
                                                    )


    def insertar_registro_bitacora_pedidos(self, order_document_id, change_type_id, user_id, comments=None):

        change_type = self.buscar_valor('SELECT ChangeType FROM CayalOrdersReasonsLog WHERE ChangeTypeID = @change_type_id',
                                    [('@change_type_id', change_type_id)])

        self.comando_sql("""
                    INSERT INTO CayalOrdersChangeLog (
                        OrderDocumentID,
                        ChangeTypeID,
                        ChangeType,
                        ChangeDetails,
                        CreatedBy,
                        CreatedOn
                        )
                     VALUES(
                     @order_document_id,
                      @change_type_id,
                       @change_type,
                        @comments,
                         @user_id,
                          GETDATE())
                    """, [
            ('@order_document_id', order_document_id),
            ('@change_type_id', change_type_id),
            ('@change_type', change_type),
            ('@comments', comments),
            ('@user_id', user_id)
        ])