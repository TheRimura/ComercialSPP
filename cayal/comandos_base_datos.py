from .datos import BaseDatos

class ComandosBaseDatos(BaseDatos):

    def __init__(
        self,
        cadena_de_conexion: str = None,
        base_de_datos: str = None,
        usar_localdb: bool = False,
        localdb_instance: str = r"(localdb)\MSSQLLocalDB",
        servidor: str = None,  # override de servidor sin romper defaults
    ):
        super().__init__(
            cadena_de_conexion=cadena_de_conexion,
            base_de_datos=base_de_datos,
            localdb_instance=localdb_instance,
            usar_localdb=usar_localdb,
            servidor=servidor,
        )
        
    def validar_documento(self, documento):
        
        consulta_documento = self.fetchall("""
            SELECT
                D.DocumentID,
                D.BusinessEntityID,
                ISNULL(D.FolioPrefix,'')+ISNULL(D.Folio, '') DocFolio,
                CASE WHEN D.CancelledON IS NULL THEN 0 ELSE 1 END Cancelado,
                CASE WHEN D.DeletedON IS NULL THEN 0 ELSE 1 END Borrado,
                ISNULL(CFD.CFDStatusID, 0) CFDStatusID, D.DestinationDocumentID,
                D.Globalized,
                X.BusinessEntityDepotID,
                X.AddressDetailID,
                ISNULL(D.Custom3,0) ZoneID,
                CAST(D.Balance   AS DECIMAL(18,2)) Balance
                
            FROM docDocument D LEFT OUTER JOIN
                docDocumentCFD CFD ON D.DocumentID = CFD.DocumentID LEFT OUTER JOIN
                docDocumentExtra X ON D.DocumentID = X.DocumentID
            WHERE D.DocumentID = ?
            """, (documento,))

        if not consulta_documento:
            return False
        
        return {
            'document_id': consulta_documento[0]['DocumentID'],
            'business_entity_id': consulta_documento[0]['BusinessEntityID'],
            'doc_folio': consulta_documento[0]['DocFolio'],
            'cancelled': consulta_documento[0]['Cancelado'],
            'deleted': consulta_documento[0]['Borrado'],
            'status_cfdi': consulta_documento[0]['CFDStatusID'],
            'destination_doucment_id': consulta_documento[0]['DestinationDocumentID'],
            'globalized': consulta_documento[0]['Globalized'],
            'business_entity_depot_id': consulta_documento[0]['BusinessEntityDepotID'],
            'address_detail_id': consulta_documento[0]['AddressDetailID'],
            'zone_id': consulta_documento[0]['ZoneID'],
            'balance': consulta_documento[0]['Balance']
        }

    def validar_complemento(self, financial_operation_id):
        
        consulta_documento = self.fetchall("""
            SELECT 
                D.FinancialOperationID,
                CASE WHEN D.CancelledON IS NULL THEN 0 ELSE 1 END Cancelado,
                CASE WHEN D.DeletedON IS NULL THEN 0 ELSE 1 END Borrado,
				ISNULL(CFD.CFDStatusID, 0) CFDStatusID
            FROM docFinancialOperation D  LEFT OUTER JOIN
                            docDocumentCFD CFD ON D.FinancialOperationID = CFD.FinancialOperationID
            WHERE D.FinancialOperationID = ?
                        """, (financial_operation_id,))

        if not consulta_documento:
            return False
        
        return {
            'financial_operation_id': consulta_documento[0]['FinancialOperationID'],
            'cancelled': consulta_documento[0]['Cancelado'],
            'deleted': consulta_documento[0]['Borrado'],
            'status_cfdi': consulta_documento[0]['CFDStatusID'],
        }

    def buscar_info_empleados_cayal(self):
        return self.fetchall("""
                ;WITH empleados AS (
                    SELECT BusinessEntityID
                    FROM zvwEmpleadosCayalMenu
                ),
                aplica AS (
                    SELECT e.BusinessEntityID, c.Coupons
                    FROM empleados e
                    CROSS APPLY [dbo].[zvwBuscarInfoCliente-BusinessEntityID](e.BusinessEntityID) c
                )
                SELECT 
                    E.BusinessEntityID,
                    ISNULL(Number,0)                         AS N, 
                    OfficialName, 
                    ISNULL(EM.BusinessEntityEMail,'')        AS BusinessEntityMail, 
                    CAST(ISNULL(C.CreditLimit,0) AS DECIMAL(10,2)) AS CreditLimit, 
                    CASE WHEN CRE.IDEmpresa IS NULL THEN 'Activo' ELSE 'Bloqueo' END AS Estado,
                    CASE WHEN CRE.TipoBaja = 3 THEN 'Permanente' 
                        WHEN CRE.TipoBaja = 2 THEN 'Periodo' 
                        ELSE 'Activo' END                    AS Bloqueo,
                    CAST(ISNULL(C.CouponsMount,0) AS DECIMAL(10,2)) AS CouponsMount,
                    CASE WHEN a.Coupons = 1 THEN 'Usado' ELSE 'Pendiente' END AS EstadoV,
                    
                    CASE WHEN CRE2.TipoBaja = 5 THEN 'Permanente' 
                        WHEN CRE2.TipoBaja = 4 THEN 'Periodo' 
                        ELSE 'Activo' END                    AS BloqueoV,
                    ISNULL(Clock,0)                           AS Reloj,
                    U.UserName,
                    UG.Value                                  AS AreaCayal,
                    UGR.GroupName                              AS ContpaqI
                FROM orgBusinessEntity E
                INNER JOIN orgBusinessEntityMainInfo EM  ON E.BusinessEntityID = EM.BusinessEntityID
                INNER JOIN orgCustomer C                 ON E.BusinessEntityID = C.BusinessEntityID
                LEFT  JOIN zvwCorreosEmpleadosCayal CR   ON E.BusinessEntityID = CR.BusinessEntityID
                LEFT  JOIN zvwStatusCreditoCayal CRE     ON E.BusinessEntityID = CRE.IDEmpresa
                LEFT  JOIN zvwStatusCreditoValesCayal CRE2 ON E.BusinessEntityID = CRE2.IDEmpresa
                LEFT  JOIN engUser U                     ON E.BusinessEntityID = U.BusinessEntityID
                LEFT  JOIN zvwAreasDeptosCayal UG        ON CR.AreaID = UG.ID
                LEFT  JOIN zvwGruposContpaqiCayal UGR    ON CR.EmployeeTypeID = UGR.UserGroupID
                LEFT  JOIN aplica a                      ON a.BusinessEntityID = E.BusinessEntityID
                WHERE 
                    C.DeletedOn IS NULL 
                    AND E.DeletedOn IS NULL 
                    AND C.ZoneID = 1040 
                    AND E.BusinessEntityID <> 6211
                    AND U.DeletedOn IS NULL
                ORDER BY OfficialName;
                            """,())

    def buscar_partidas_documento(self, documento, filtro = None):
        
        partidas = self.fetchall('SELECT * FROM [dbo].[zvwBuscarPartidasDocumentoCayal-DocumentID](?) ORDER BY DocumentItemID', (documento))
                
        if not filtro:
            return partidas
        else:
            nuevas_partidas = []
            for partida in partidas:
                nueva_partida = {}
                for clave, valor in partida.items():
                    if clave in filtro:
                        nueva_partida[clave] = valor
                nuevas_partidas.append(nueva_partida)

            return nuevas_partidas

    def buscar_info_documento(self, documento, filtro = None):
        informacion = self.fetchall('SELECT * FROM [dbo].[zvwBuscarInfoDocumentoCayal-DocumentID](?)', (documento))

        if not filtro:
            return informacion
        else:
            info_filtrada = []
            for clave, valor in informacion.items():
                if clave in filtro:
                    info_filtrada[clave] = valor
            return info_filtrada

    def cancelar_documento_administrativamente(self, documento, usuario_id, motivo, motivo_id, comentario, relacionado_id = None):

        relacionado_id = 0 if not relacionado_id else relacionado_id

        self.command("""
                    DECLARE @DocumentID INT = ?
                    DECLARE @UserID INT = ?
                    DECLARE @Motive NVARCHAR(255) = ?
                    DECLARE @CancellationReasonID INT = ?
                    DECLARE @Comment NVARCHAR(255) = ?
                    DECLARE @Relacionado INT = ?
                      
                    UPDATE docDocument SET CancelledOn = GETDATE(),
                                            CancelledBy = @UserID,
                                            Legend = @Motive,
                                            CancellationReasonID = @CancellationReasonID,
                                            Balance = Total,
                                            TotalPaid = 0,
                                            StatusPaidID = 3
                            WHERE DocumentID = @DocumentID
                     
                    UPDATE docFinancialOperation SET DeletedOn = GETDATE(), DeletedBy = @UserID 
                    WHERE FinancialOperationID IN (SELECT FinancialOperationID FROM docDocumentPayment WHERE DocumentID = @DocumentID)
                     
                    UPDATE docDocumentPayment SET DeletedOn = GETDATE(), DeletedBy = @UserID WHERE DocumentID = @DocumentID
                     
                    INSERT INTO zvwComentariosVentasCanceladas(DocumentID, Comentario, Motivo, Folio, Sustituye)
                             VALUES (@DocumentID, @Comment, @Motive,
                                    (SELECT ISNULL(FolioPrefix,'')+ISNULL(Folio,'') FROM DocDocument WHERE DocumentID = @DocumentID),
                                    (SELECT ISNULL(FolioPrefix,'')+ISNULL(Folio,'') FROM DocDocument WHERE DocumentID = @Relacionado))
                     
                    DELETE FROM orgProductKardex WHERE DocumentID = @DocumentID
                     
                    """, (documento, usuario_id, motivo, motivo_id, comentario, relacionado_id))    
    
    def crear_documento(self, tipo_cfd, prefijo, business_entity_id, modulo_id, usuario_id, sucursal_id, address_detail_id=0, send_to_invoice=0, way_to_pay_id=0):

        parametros = (tipo_cfd, prefijo, business_entity_id, modulo_id, usuario_id, sucursal_id, address_detail_id, send_to_invoice, way_to_pay_id)

        return self.exec_stored_procedure('zvwCrearDocumentoCayal', parametros)
               
    def copiar_partida(self, documento_destino, document_item_id, modulo_id):
        
        partida = self.buscar_info_partida(document_item_id)
        
        product_id = partida[0]['ProductID']
        depot_id = 2
        quantity = partida[0]['Quantity']
        price = partida[0]['UnitPrice']
        cost = 0
        total = partida[0]['Subtotal']
        capture_type_id = 1

        parametros = (documento_destino, product_id, depot_id, quantity, price,
                      cost, total, capture_type_id, modulo_id)
        
        return self.exec_stored_procedure('zvwInsertarProductoCayal', parametros)
    
    def insertar_partida_documento_cayal(self, parametros):        
        return self.exec_stored_procedure('zvwInsertarProductoCayal', parametros)

    def insertar_partida_pedido_cayal(self, parametros):
        return self.exec_stored_procedure('zvwInsertarProductoPedidoCayal', parametros)
    
    def respaldar_partida_pedido_cayal(self, parametros):
        return self.exec_stored_procedure('zvwInsertarProductoPedidoCayalExtra', parametros)
    
    def insertar_partida_surtida_pedido_cayal(self, parametros):
        return self.exec_stored_procedure('zvwInsertarProductoPedidoSurtidoCayal', parametros)

    def buscar_info_partida(self, document_item_id):
        return self.fetchall('SELECT * FROM [dbo].[zvwBuscarInfoPartidaDocumentoCayal-DocumentItemID](?)',(document_item_id))
    
    def registrar_documento_a_recalcular(self, nuevo_documento, documento_original, uuid=None):
        self.exec_stored_procedure('zvwRecalcularDocumentos', (nuevo_documento, documento_original, uuid), sin_resultados=True)

    def cliente_existente(self, cliente):
        cliente_existente = self.fetchone("""
                        SELECT BusinessEntityID FROM orgBusinessEntity WHERE OfficialName = ? AND DeletedOn IS NULL
                        """, (cliente))
        if cliente_existente:
            return cliente_existente

        return 0
    
    def cliente_borrado(self, cliente):
        cliente_existente = self.fetchone("""
                                SELECT BusinessEntityID FROM orgBusinessEntity WHERE OfficialName = ?
                                """, (cliente))
        if cliente_existente:
            return cliente_existente

        return 0

    def rfc_existente(self, rfc):
        rfc_existente = self.fetchone("""
                            SELECT E.BusinessEntityID 
                            FROM orgBusinessEntity E INNER JOIN
                                orgBusinessEntityMainInfo EM ON E.BusinessEntityID = EM.BusinessEntityID 
                            WHERE OfficialNumber = ? AND E.DeletedON IS NULL
                            """, (rfc))

        if rfc_existente:
            return rfc_existente

        return 0

    def rfc_borrado(self, rfc):
        rfc_existente = self.fetchone("""
                                    SELECT E.BusinessEntityID 
                                    FROM orgBusinessEntity E INNER JOIN
                                        orgBusinessEntityMainInfo EM ON E.BusinessEntityID = EM.BusinessEntityID 
                                    WHERE OfficialNumber = ?
                                    """, (rfc))
        if rfc_existente:
            return rfc_existente

        return 0
    
    def actualiza_orgCommunicationChannel(self, id_empresa, tipo, valor_anterior, valor_nuevo):
        
        #Tipo=1 'CORREO ELECTRÓNICO', Tipo=2 'TELEFONO DE CASA', Tipo=3 'TELEFONO DE CELULAR'
        valor_nuevo = None if valor_nuevo == '' else valor_nuevo

        if not valor_nuevo:
            self.command('DELETE FROM orgCommunicationChannel WHERE BusinessEntityID = ? AND ChannelTypeID = ?', (id_empresa, tipo))
        else:
            self.exec_stored_procedure('ActualizarCanalComunicacion', (id_empresa, tipo, valor_nuevo), sin_resultados=True)

    
    def crear_movimiento_de_almacen(self, tipo, numero, usuario, almacen, comentario_usuario=None):
        # Normaliza el tipo y valida
        tipo = (tipo or "").strip().lower()
        if tipo not in ('entrada', 'salida'):
            return

        modulo = 203 if tipo == 'salida' else 202
        prefijo = 'SA' if tipo == 'salida' else 'EA'

        document_id = self.crear_documento(
            0,          
            prefijo,    
            0,          
            modulo,     
            usuario,
            almacen
        )

        self.clasificar_movimiento_almacen(document_id, tipo, numero, comentario_usuario)

        return document_id

    def clasificar_movimiento_almacen(self, documento, tipo, numero, comentario_usuario=None):
        """
        Actualiza el documento con el movimiento de almacén correspondiente.
        """
        tipo = (tipo or "").strip().lower()
        if tipo not in ('entrada', 'salida'):
            return

        # Asegura numero como entero
        try:
            numero_int = int(numero)
        except (TypeError, ValueError):
            return

        # Obtiene el catálogo dinámicamente
        if tipo == 'salida':
            consulta = self.fetchall(
                "SELECT ItemData, ItemValue FROM engRefCombo WHERE CboGroupName = 'Tipo de salida'", ()
            )
        else:
            consulta = self.fetchall(
                "SELECT ItemData, ItemValue FROM engRefCombo WHERE CboGroupName = 'Tipo de entrada'", ()
            )

        if not consulta:
            return

        # Busca el registro del combo que coincida con 'numero'
        info_movimiento = next(
            (reg for reg in consulta if int(reg['ItemData']) == numero_int),
            None
        )
        if not info_movimiento:
            return

        titulo_movimiento = info_movimiento['ItemValue']
        comentario_movimiento = f"{tipo.upper()} POR {titulo_movimiento}"

        # Comentario final (evita terminar en ': None' o ': ')
        comentario_documento = (
            f"{comentario_movimiento}: {str(comentario_usuario).strip()}"
            if comentario_usuario and str(comentario_usuario).strip()
            else comentario_movimiento
        )

        # UPDATE (placeholders ? compatibles con pyodbc)
        sql = """
            UPDATE docDocument
            SET Title = ?, CustomCbo = ?, Comments = ?
            WHERE DocumentID = ?
        """
        params = (comentario_movimiento, numero_int, comentario_documento, documento)

        return self.command(sql, params)

    def actualizar_direccion_cliente(self, parametros, business_entity_id, usuario_id=None):

        if usuario_id is not None:
            parametros['usuario_id'] = usuario_id

        address_detail_id_param = parametros.get('address_detail_id', 0)
        depot_id = parametros.get('depot_id', 0)

        sql_address_detail = """
            DECLARE
                @AddressDetailID    INT = ?,
                @StateProvince      NVARCHAR(255) = ?,
                @City               NVARCHAR(255) = ?,
                @ZipCode            NVARCHAR(20)  = ?,
                @Municipality       NVARCHAR(255) = ?,
                @Street             NVARCHAR(255) = ?,
                @ExtNumber          NVARCHAR(50)  = ?,
                @Comments           NVARCHAR(MAX) = ?,
                @CreatedBy          INT           = ?,
                @StateProvinceCode  NVARCHAR(10)  = ?,
                @CityCode           NVARCHAR(10)  = ?,
                @MunicipalityCode   NVARCHAR(10)  = ?,
                @Telefono           NVARCHAR(50)  = ?,
                @Celular            NVARCHAR(50)  = ?,
                @Correo             NVARCHAR(255) = ?;

            IF @AddressDetailID > 0
            AND EXISTS (SELECT 1 FROM orgAddressDetail WHERE AddressDetailID = @AddressDetailID)
            BEGIN
                UPDATE orgAddressDetail
                SET StateProvince      = @StateProvince,
                    City              = @City,
                    ZipCode           = @ZipCode,
                    Municipality      = @Municipality,
                    Street            = @Street,
                    ExtNumber         = @ExtNumber,
                    Comments          = @Comments,
                    CreatedBy         = @CreatedBy,
                    StateProvinceCode = @StateProvinceCode,
                    CityCode          = @CityCode,
                    MunicipalityCode  = @MunicipalityCode,
                    Telefono          = @Telefono,
                    Celular           = @Celular,
                    Correo            = @Correo
                WHERE AddressDetailID = @AddressDetailID;
            END
            ELSE
            BEGIN
                INSERT INTO orgAddressDetail (
                    CountryID,
                    StateProvince,
                    City,
                    ZipCode,
                    Municipality,
                    Street,
                    ExtNumber,
                    Comments,
                    CreatedOn,
                    CreatedBy,
                    DeletedBy,
                    UserID,
                    CountryCode,
                    StateProvinceCode,
                    CityCode,
                    MunicipalityCode,
                    IsFiscalAddress,
                    Telefono,
                    Celular,
                    Correo
                )
                VALUES (
                    412,
                    @StateProvince,
                    @City,
                    @ZipCode,
                    @Municipality,
                    @Street,
                    @ExtNumber,
                    @Comments,
                    GETDATE(),
                    @CreatedBy,
                    0,
                    0,
                    412,
                    @StateProvinceCode,
                    @CityCode,
                    @MunicipalityCode,
                    0,
                    @Telefono,
                    @Celular,
                    @Correo
                );

                SET @AddressDetailID = SCOPE_IDENTITY();
            END;

            SELECT @AddressDetailID;
        """

        params_address_detail = (
            address_detail_id_param,
            parametros['state_province'],
            parametros['city'],
            parametros['zip_code'],
            parametros['municipality'],
            parametros['street'],
            parametros['ext_number'],
            parametros['comments'],
            parametros.get('usuario_id', 64),
            parametros['state_code'],
            parametros['city_code'],
            parametros['municipality_code'],
            parametros['telefono'],
            parametros['celular'],
            parametros['correo'],
        )

        address_detail_id = self.command(sql_address_detail, params_address_detail)

        # ------------------------------------------------------------------
        # orgAddress: vincular la dirección con el BusinessEntity
        # ------------------------------------------------------------------
        if business_entity_id and address_detail_id:
            sql_org_address = """
                MERGE INTO orgAddress AS target
                USING (
                    VALUES (0, ?, 0, ?, ?, ?, ?, 0)
                ) AS source (
                    AltID,
                    BusinessEntityID,
                    ContactID,
                    AddressDetailID,
                    AddressTypeID,
                    AddressName,
                    IsMainAddress,
                    DeletedBy
                )
                ON  target.BusinessEntityID = source.BusinessEntityID
                AND target.AddressDetailID  = source.AddressDetailID
                WHEN MATCHED THEN
                    UPDATE SET
                        target.AddressTypeID  = source.AddressTypeID,
                        target.AddressName    = source.AddressName,
                        target.IsMainAddress  = source.IsMainAddress,
                        target.DeletedBy      = source.DeletedBy
                WHEN NOT MATCHED THEN
                    INSERT (
                        AltID,
                        BusinessEntityID,
                        ContactID,
                        AddressDetailID,
                        AddressTypeID,
                        AddressName,
                        IsMainAddress,
                        DeletedBy
                    )
                    VALUES (
                        source.AltID,
                        source.BusinessEntityID,
                        source.ContactID,
                        source.AddressDetailID,
                        source.AddressTypeID,
                        source.AddressName,
                        source.IsMainAddress,
                        source.DeletedBy
                    );
            """

            params_org_address = (
                business_entity_id,
                address_detail_id,
                parametros.get('address_type_id', 2),
                parametros.get('address_name', 'Dirección'),
                parametros.get('is_main_address', 0),
            )

            self.command(sql_org_address, params_org_address)

        # ------------------------------------------------------------------
        # orgDepot, si aplica
        # ------------------------------------------------------------------
        if depot_id and address_detail_id:
            sql_depot = """
                DECLARE @DireccionID INT = ?;
                DECLARE @DepotID    INT = ?;

                UPDATE orgDepot
                SET AddressDetailID = @DireccionID
                WHERE DepotID = @DepotID;

                UPDATE orgAddress
                SET DepotID = @DepotID
                WHERE AddressDetailID = @DireccionID;
            """

            self.command(sql_depot, (address_detail_id, depot_id))

        return address_detail_id or 0
    
    def buscar_info_usuario_user_name(self, user_name):
        return self.fetchall("""
                SELECT UserID, UserGroupID, UserName, ReportAccess FROM engUser WHERE UserName = ? AND DeletedOn IS NULL
            """,(user_name,))
    
    def buscar_hash_usuario(self, user_id):
        return self.fetchone(""" 
                    SELECT UC.UserPassword
                    FROM engUser U
                        LEFT JOIN engUserCayal UC ON U.UserID = UC.UserID
                    WHERE U.UserID = ? AND U.DeletedOn IS NULL    
                """,(user_id,))
    
    def guardar_o_actualizar_direcciones(self, cliente, business_entity_id, usuario_id):
        """
        Recorre cliente.addresses_details y hace MERGE para cada dirección
        usando actualizar_direccion_cliente.

        Reglas:

        - La ÚNICA forma de saber si es dirección fiscal es:
            detalle['IsMainAddress'] == 1
        - Si IsMainAddress == 1 → se fuerza AddressTypeID = 1.
        - Funciona igual para clientes nuevos (AddressDetailID = 0) o existentes.
        """

        address_fiscal_id = None
        direccion_fiscal = None

        for detalle in cliente.addresses_details:
            # ID actual (0 si es nueva)
            original_detail_id = detalle.get('AddressDetailID', 0) or 0

            # Bandera que viene desde la UI / BD
            is_main_address = 1 if detalle.get('IsMainAddress', 0) == 1 else 0

            # Si IsMainAddress == 1 → fiscal, y forzamos AddressTypeID = 1
            if is_main_address == 1:
                address_type_id = 1
                es_fiscal = True
            else:
                address_type_id = detalle.get('AddressTypeID', 2)
                es_fiscal = False

            parametros = {
                'state_province':     detalle.get('StateProvince', ''),
                'city':               detalle.get('City', ''),
                'zip_code':           detalle.get('ZipCode', ''),
                'municipality':       detalle.get('Municipality', ''),
                'street':             detalle.get('Street', ''),
                'ext_number':         detalle.get('ExtNumber', ''),
                'comments':           detalle.get('Comments', ''),
                'state_code':         detalle.get('StateProvinceCode', ''),
                'city_code':          detalle.get('CityCode', ''),
                'municipality_code':  detalle.get('MunicipalityCode', ''),
                'address_type_id':    address_type_id,
                'address_name':       detalle.get('AddressName', 'Dirección'),
                'is_main_address':    is_main_address,
                'telefono':           detalle.get('Telefono', ''),
                'depot_id':           detalle.get('DepotID', 0),
                'address_detail_id':  original_detail_id,
                'usuario_id':         usuario_id,
                'celular':            detalle.get('Celular', ''),
                'correo':             detalle.get('Correo', ''),
            }

            # 👉 aquí se inserta/actualiza y SE OBTIENE EL ID REAL
            address_detail_id = self.actualizar_direccion_cliente(
                parametros,
                business_entity_id,
                usuario_id
            )

            # Actualizar en memoria
            detalle['AddressDetailID'] = address_detail_id
            detalle['IsMainAddress'] = is_main_address
            detalle['AddressTypeID'] = address_type_id

            # Si esta dirección es la fiscal, guardamos el ID REAL
            if es_fiscal:
                address_fiscal_id = address_detail_id
                direccion_fiscal = detalle

        return address_fiscal_id, direccion_fiscal
    
    def ejecutar_reporte(self, store_procedure: str, date_from: str, date_to: str) -> list[dict]:
        
        params = (date_from, date_to)
        store_procedure = f"exec {store_procedure} ?, ?"
        consulta =  self.fetchall(store_procedure, params=params)
        
        return consulta


    def obtener_info_reportes(self):
        return self.fetchall(""" 
        SELECT
            S.ReportSectionID,
            S.[Key]            AS SectionKey,
            S.Title            AS SectionTitle,
            S.[Description]    AS SectionDescription,
            S.Icon,
            R.ReportID,
            R.[Key]            AS ReportKey,
            R.Title            AS ReportTitle,
            R.[Description]    AS ReportDescription,
            R.StoreProcedure   AS StoreProcedure
        FROM dbo.engReportSection S
        LEFT JOIN dbo.engReport R
            ON S.ReportSectionID = R.ReportSectionID
            AND R.[Status] = 1
        WHERE S.[Status] = 1
        ORDER BY
            S.DisplayOrder,
            R.DisplayOrder;
        """)

    def crear_cliente(self, cliente, id_usuario, crear_direccion=True):

        # ---------------------------------------------
        # orgBusinessEntity  (CREATE / UPDATE con MERGE)
        # ---------------------------------------------
        business_entity_id_param = getattr(cliente, "business_entity_id", 0) or 0

        sql_business_entity = """
            MERGE INTO orgBusinessEntity AS target
            USING (
                VALUES (
                    ?,  -- BusinessEntityID (0 = crear, >0 = actualizar)
                    ?,  -- BusinessEntityTypeID
                    ?,  -- OfficialName
                    ?,  -- CommercialName
                    ?,  -- CompanyTypeName
                    ?,  -- CategoryTypeID
                    ?,  -- Comments (Custom3 / referencia)
                    ?,  -- CreatedBy  (usuario)
                    ?,  -- ResRegimenFiscal
                    ?   -- CIDCayal
                )
            ) AS source (
                BusinessEntityID,
                BusinessEntityTypeID,
                OfficialName,
                CommercialName,
                CompanyTypeName,
                CategoryTypeID,
                Comments,
                CreatedBy,
                ResRegimenFiscal,
                CIDCayal
            )
            ON target.BusinessEntityID = source.BusinessEntityID
            WHEN MATCHED THEN
                UPDATE SET
                    target.BusinessEntityTypeID = source.BusinessEntityTypeID,
                    target.OfficialName         = source.OfficialName,
                    target.CommercialName       = source.CommercialName,
                    target.CompanyTypeName      = source.CompanyTypeName,
                    target.CategoryTypeID       = source.CategoryTypeID,
                    target.Comments             = source.Comments,
                    target.ResRegimenFiscal     = source.ResRegimenFiscal,
                    target.CIDCayal             = source.CIDCayal
            WHEN NOT MATCHED THEN
                INSERT (
                    AltID,
                    BusinessEntityTypeID,
                    BusinessEntityCompanyTypeID,
                    CorporateBusinessEntityID,
                    OfficialName,
                    CommercialName,
                    CompanyTypeName,
                    CategoryTypeID,
                    CountryID,
                    LanguageID,
                    Comments,
                    IsCorporate,
                    IsOwned,
                    CreatedOn,
                    CreatedBy,
                    deletedBy,
                    UserID,
                    AltIDBACl,
                    AltIDBASup,
                    RegionID,
                    Custom3,
                    VersionSync,
                    XMLImportUseProductKey,
                    BusinessEntityKey,
                    ContribuyenteIEPS,
                    PublicoEnGeneral,
                    AplicaIVA8,
                    ResRegimenFiscal,
                    CIDCayal
                )
                VALUES (
                    0,
                    source.BusinessEntityTypeID,
                    0,
                    0,
                    source.OfficialName,
                    source.CommercialName,
                    source.CompanyTypeName,
                    source.CategoryTypeID,
                    412,
                    3,
                    source.Comments,
                    0,
                    0,
                    GETDATE(),
                    source.CreatedBy,
                    0,
                    0,
                    0,
                    0,
                    0,
                    source.Comments,
                    14047,
                    0,
                    '0000000000000',
                    0,
                    0,
                    0,
                    source.ResRegimenFiscal,
                    source.CIDCayal
                );
        """  # 👈 OJO: MERGE termina en ';'

        business_entity_id = self.command(
            sql_business_entity,
            (
                business_entity_id_param,
                cliente.business_entity_type_id,
                cliente.official_name,
                cliente.commercial_name,
                cliente.company_type_name,
                cliente.category_type_id,
                cliente.reference,
                id_usuario,
                cliente.company_type_name,   # ResRegimenFiscal
                cliente.cif                  
            )
        ) or business_entity_id_param

        cliente.business_entity_id = business_entity_id

        if crear_direccion:

            # ---------------------------------------------
            # Direcciones (orgAddressDetail + orgAddress)
            # ---------------------------------------------
            address_fiscal_id, direccion_fiscal = self.guardar_o_actualizar_direcciones(
                cliente,
                business_entity_id,
                id_usuario
            )

            # ---------------------------------------------
            # orgBusinessEntityMainInfo  (CREATE / UPDATE)
            # ---------------------------------------------
            if address_fiscal_id and direccion_fiscal:
                self.command("""
                    MERGE INTO orgBusinessEntityMainInfo AS target
                    USING (
                        VALUES (
                            ?, ?, ?, ?,       -- BusinessEntityID, OfficialNumber, Phone, Email
                            ?,                -- AddressFiscalDetailID
                            'Dirección fiscal', 'MEXICO',
                            ?, ?, ?, ?, ?, ?, ?,          -- State, City, Zip, Municipality, Street, ExtNumber, Comments
                            'MEX',
                            ?, ?, ?,          -- StateCode, CityCode, MunicipalityCode
                            0                 -- AddressDeliveryDetailID
                        )
                    ) AS source (
                        BusinessEntityID,
                        OfficialNumber,
                        BusinessEntityPhone,
                        BusinessEntityEmail,
                        AddressFiscalDetailID,
                        AddressFiscalName,
                        AddressFiscalCountryName,
                        AddressFiscalStateProvince,
                        AddressFiscalCity,
                        AddressFiscalZipCode,
                        AddressFiscalMunicipality,
                        AddressFiscalStreet,
                        AddressFiscalExtNumber,
                        AddressFiscalComments,
                        AddressFiscalCountryCode,
                        AddressFiscalStateProvinceCode,
                        AddressFiscalCityCode,
                        AddressFiscalMunicipalityCode,
                        AddressDeliveryDetailID
                    )
                    ON target.BusinessEntityID = source.BusinessEntityID
                    WHEN MATCHED THEN
                        UPDATE SET
                            target.OfficialNumber                  = source.OfficialNumber,
                            target.BusinessEntityPhone             = source.BusinessEntityPhone,
                            target.BusinessEntityEmail             = source.BusinessEntityEmail,
                            target.AddressFiscalDetailID           = source.AddressFiscalDetailID,
                            target.AddressFiscalName               = source.AddressFiscalName,
                            target.AddressFiscalCountryName        = source.AddressFiscalCountryName,
                            target.AddressFiscalStateProvince      = source.AddressFiscalStateProvince,
                            target.AddressFiscalCity               = source.AddressFiscalCity,
                            target.AddressFiscalZipCode            = source.AddressFiscalZipCode,
                            target.AddressFiscalMunicipality       = source.AddressFiscalMunicipality,
                            target.AddressFiscalStreet             = source.AddressFiscalStreet,
                            target.AddressFiscalExtNumber          = source.AddressFiscalExtNumber,
                            target.AddressFiscalComments           = source.AddressFiscalComments,
                            target.AddressFiscalCountryCode        = source.AddressFiscalCountryCode,
                            target.AddressFiscalStateProvinceCode  = source.AddressFiscalStateProvinceCode,
                            target.AddressFiscalCityCode           = source.AddressFiscalCityCode,
                            target.AddressFiscalMunicipalityCode   = source.AddressFiscalMunicipalityCode,
                            target.AddressDeliveryDetailID         = source.AddressDeliveryDetailID
                    WHEN NOT MATCHED THEN
                        INSERT (
                            BusinessEntityID,
                            OfficialNumber,
                            BusinessEntityPhone,
                            BusinessEntityEmail,
                            AddressFiscalDetailID,
                            AddressFiscalName,
                            AddressFiscalCountryName,
                            AddressFiscalStateProvince,
                            AddressFiscalCity,
                            AddressFiscalZipCode,
                            AddressFiscalMunicipality,
                            AddressFiscalStreet,
                            AddressFiscalExtNumber,
                            AddressFiscalComments,
                            AddressFiscalCountryCode,
                            AddressFiscalStateProvinceCode,
                            AddressFiscalCityCode,
                            AddressFiscalMunicipalityCode,
                            AddressDeliveryDetailID
                        )
                        VALUES (
                            source.BusinessEntityID,
                            source.OfficialNumber,
                            source.BusinessEntityPhone,
                            source.BusinessEntityEmail,
                            source.AddressFiscalDetailID,
                            source.AddressFiscalName,
                            source.AddressFiscalCountryName,
                            source.AddressFiscalStateProvince,
                            source.AddressFiscalCity,
                            source.AddressFiscalZipCode,
                            source.AddressFiscalMunicipality,
                            source.AddressFiscalStreet,
                            source.AddressFiscalExtNumber,
                            source.AddressFiscalComments,
                            source.AddressFiscalCountryCode,
                            source.AddressFiscalStateProvinceCode,
                            source.AddressFiscalCityCode,
                            source.AddressFiscalMunicipalityCode,
                            source.AddressDeliveryDetailID
                        );
                """, (
                    business_entity_id,
                    cliente.official_number,
                    cliente.phone,
                    cliente.email,
                    address_fiscal_id,
                    direccion_fiscal.get('StateProvince', ''),
                    direccion_fiscal.get('City', ''),
                    direccion_fiscal.get('ZipCode', ''),
                    direccion_fiscal.get('Municipality', ''),
                    direccion_fiscal.get('Street', ''),
                    direccion_fiscal.get('ExtNumber', ''),
                    direccion_fiscal.get('Comments', ''),
                    direccion_fiscal.get('StateProvinceCode', ''),
                    direccion_fiscal.get('CityCode', ''),
                    direccion_fiscal.get('MunicipalityCode', '')
                ))

        # ---------------------------------------------
        # orgCustomer  (CREATE / UPDATE con MERGE)
        # ---------------------------------------------
        self.command("""
            MERGE INTO orgCustomer AS target
            USING (
                VALUES (
                    0,
                    1,
                    ?,      -- BusinessEntityID
                    ?,      -- CustomerTypeID
                    ?,      -- CustomerCategory
                    3,
                    1,
                    0,
                    0,
                    ?,      -- DeliveryTypeID
                    0,
                    0,
                    ?,      -- CreatedBy
                    0,
                    GETDATE(),
                    GETDATE(),
                    ?,      -- Reference
                    ?,      -- ZoneID
                    0,
                    12370,
                    0,
                    1,
                    1,
                    0,
                    ?,      -- ReceptorUsoCFDI
                    ?,      -- MetodoPago
                    ?,      -- FormaPago
                    0,
                    0,
                    ?       -- CouponsMount
                )
            ) AS source (
                AltID,
                OwnedBusinessEntityID,
                BusinessEntityID,
                CustomerTypeID,
                CustomerCategory,
                CurrencyID,
                PaymentTermID,
                Discount,
                CreditLimit,
                DeliveryTypeID,
                RetentionEarningGlobalPerc,
                RetentionTaxGlobalPerc,
                CreatedBy,
                DeletedBy,
                ActivatedOn,
                CreatedOn,
                Reference,
                ZoneID,
                EquivalenceSurcharge,
                VersionSync,
                ValidatedBy,
                SalesUp,
                DesglosarIEPS,
                PriceListID,
                ReceptorUsoCFDI,
                MetodoPago,
                FormaPago,
                DobleNodoXmlRep,
                CreditLimitNumDocs,
                CouponsMount
            )
            ON target.BusinessEntityID = source.BusinessEntityID
            WHEN MATCHED THEN
                UPDATE SET
                    target.CustomerTypeID   = source.CustomerTypeID,
                    target.CustomerCategory = source.CustomerCategory,
                    target.DeliveryTypeID   = source.DeliveryTypeID,
                    target.Reference        = source.Reference,
                    target.ZoneID           = source.ZoneID,
                    target.ReceptorUsoCFDI  = source.ReceptorUsoCFDI,
                    target.MetodoPago       = source.MetodoPago,
                    target.FormaPago        = source.FormaPago,
                    target.CouponsMount     = source.CouponsMount
            WHEN NOT MATCHED THEN
                INSERT (
                    AltID,
                    OwnedBusinessEntityID,
                    BusinessEntityID,
                    CustomerTypeID,
                    CustomerCategory,
                    CurrencyID,
                    PaymentTermID,
                    Discount,
                    CreditLimit,
                    DeliveryTypeID,
                    RetentionEarningGlobalPerc,
                    RetentionTaxGlobalPerc,
                    CreatedBy,
                    DeletedBy,
                    ActivatedOn,
                    CreatedOn,
                    Reference,
                    ZoneID,
                    EquivalenceSurcharge,
                    VersionSync,
                    ValidatedBy,
                    SalesUp,
                    DesglosarIEPS,
                    PriceListID,
                    ReceptorUsoCFDI,
                    MetodoPago,
                    FormaPago,
                    DobleNodoXmlRep,
                    CreditLimitNumDocs,
                    CouponsMount
                )
                VALUES (
                    source.AltID,
                    source.OwnedBusinessEntityID,
                    source.BusinessEntityID,
                    source.CustomerTypeID,
                    source.CustomerCategory,
                    source.CurrencyID,
                    source.PaymentTermID,
                    source.Discount,
                    source.CreditLimit,
                    source.DeliveryTypeID,
                    source.RetentionEarningGlobalPerc,
                    source.RetentionTaxGlobalPerc,
                    source.CreatedBy,
                    source.DeletedBy,
                    source.ActivatedOn,
                    source.CreatedOn,
                    source.Reference,
                    source.ZoneID,
                    source.EquivalenceSurcharge,
                    source.VersionSync,
                    source.ValidatedBy,
                    source.SalesUp,
                    source.DesglosarIEPS,
                    source.PriceListID,
                    source.ReceptorUsoCFDI,
                    source.MetodoPago,
                    source.FormaPago,
                    source.DobleNodoXmlRep,
                    source.CreditLimitNumDocs,
                    source.CouponsMount
                );
        """, (
            business_entity_id,
            cliente.customer_type_id,
            cliente.customer_category,
            cliente.delivery_type_id,
            id_usuario,
            cliente.reference,
            cliente.zone_id,
            cliente.receptor_uso_cfdi,
            cliente.metodo_pago,
            cliente.forma_pago,
            cliente.coupons_mount,
        ))

        # ---------------------------------------------
        # orgCommunicationChannel (correo / teléfonos)
        # ---------------------------------------------
        self.actualiza_orgCommunicationChannel(business_entity_id, 1, None, cliente.email)
        self.actualiza_orgCommunicationChannel(business_entity_id, 2, None, cliente.phone)
        self.actualiza_orgCommunicationChannel(business_entity_id, 3, None, cliente.cellphone)

        return business_entity_id

    def procesar_direccion_seleccionada_cbx(self, valor_cbx, consulta_direcciones):
        address_detail_id = 0
        depot_id = 0
        address_name = ''
        depot_name = ''

        for reg in consulta_direcciones:
            address_name = reg.get('AddressName', None)
            depot_name = reg.get('DepotName', None)

            if address_name and valor_cbx == address_name:
                address_detail_id = reg.get('AddressDetailID', 0)
                break

            if depot_name and valor_cbx == depot_name:
                address_detail_id = reg.get('AddressDetailID', 0)
                break

        address_name = '' if not address_name else address_name
        depot_name = '' if not depot_name else depot_name

        return {'address_detail_id': address_detail_id,
                'address_name': address_name,
                'depot_id': depot_id,
                'depot_name': depot_name}
    
    def buscar_informacion_direccion_whatsapp(self, address_detail_id, business_entity_id):
        def generar_mensaje_whatsapp(info_direccion, info_cliente):
            mensaje = (
                f"📍 ¿Podría confirmar si los datos de su dirección son correctos?  \n\n"
                f"👤 *Cliente:* {info_cliente.get('OfficialName','')}\n"
                f"📍 *Dirección del cliente* ({info_direccion.get('AddressName')})\n"
                f"🏠 *Calle:* {info_direccion.get('Street', '')}\n"
                f"🔢 *Número:* {info_direccion.get('ExtNumber', '')}\n"
                f"📮 *C.P.:* {info_direccion.get('ZipCode', '')}\n"
                f"🏘️ *Colonia:* {info_direccion.get('City', '')}\n"
                f"🏙️ *Municipio:* {info_direccion.get('Municipality', '')}\n"
                f"🌎 *Estado:* {info_direccion.get('StateProvince', '')}\n\n"
                f"📞 *Teléfono:* {info_direccion.get('Telefono', '')}\n"
                f"📱 *Celular:* {info_cliente.get('CellPhone','')}\n\n"
                f"📝 *Comentarios:* {info_direccion.get('Comments', '').strip()}\n"
                f"🚚💸 *Envío a domicilio:* ${info_direccion.get('DeliveryCost', '')} (En compras menores a 200)\n"
                )
            
            if info_cliente.get('CayalCustomerTypeID',0) == 2:
                fiscales = (
                    f"\n📧 *Correo:* {info_cliente.get('Email', '')}\n"
                    f"🆔 *RFC:* {info_cliente.get('OfficialNumber', '')}\n"
                    f"📄 *Uso CFDI:* {info_cliente.get('ReceptorUsoCFDI', '')}\n"
                )
                mensaje += fiscales
            
            mensaje = mensaje.replace('None','')

            return mensaje
        
        consulta = self.buscar_detalle_de_direccion(address_detail_id)
        info_direccion = consulta[0]

        consulta_cliente = self.buscar_info_cliente(business_entity_id)
        info_cliente = consulta_cliente[0]
        
        return generar_mensaje_whatsapp(info_direccion, info_cliente)

    def homologar_direccion_fiscal(self, address_detail_id):
        self.command("""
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
                ADT.AddressDetailID = ?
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

        """,(address_detail_id,))

    def buscar_detalle_direccion_formateada(self, address_detail_id):
        direccion = {}
        consulta_direccion = self.buscar_detalle_de_direccion(address_detail_id)
        if not consulta_direccion:
            return
        
        consulta_direccion = consulta_direccion[0]
        direccion['address_detail_id'] = consulta_direccion['AddressDetailID']
        direccion['address_name'] = consulta_direccion.get('AddressName', None)
        direccion['depot_id'] = consulta_direccion.get('DepotID',None)
        direccion['telefono'] = consulta_direccion.get('Telefono','')
        direccion['celular'] = ''
        direccion['calle'] = consulta_direccion.get('Street','')
        direccion['numero'] = consulta_direccion.get('ExtNumber','')
        direccion['comentario'] = consulta_direccion.get('Comments','')
        direccion['cp'] = consulta_direccion.get('ZipCode',None)
        direccion['colonia'] = consulta_direccion.get('City',None)
        direccion['estado'] = consulta_direccion.get('StateProvince',None)
        direccion['municipio'] = consulta_direccion.get('Municipality',None)

        return direccion

    def buscar_sucursales(self, business_entity_id):
        return self.fetchall("""
            SELECT A.DepotID, A.DepotName,  A.AddressDetailID
            FROM orgBusinessEntity E INNER JOIN
                orgDepot A ON E.BusinessEntityID=A.BusinessEntityID 
            WHERE E.BusinessEntityID = ? AND A.DeletedOn IS NULL
        """, (business_entity_id,))

    def buscar_direcciones(self, business_entity_id):
        return self.fetchall("""
            SELECT AddressDetailID, AddressName, AddressTypeID
            FROM orgAddress 
            WHERE BusinessEntityID = ? AND DeletedON IS NULL
        """, (business_entity_id,))
    
    def rellenar_cbx_direcciones(self, business_entity_id, cbx_direcciones=None):
        consulta_direcciones = self.buscar_direcciones(business_entity_id)

        address_detail_ids = [direccion['AddressDetailID'] for direccion in consulta_direcciones]
        address_detail_ids = list(set(address_detail_ids))

        # si existen sucursales agregalas a la consulta de direcciones

        consulta_sucursales = self.buscar_sucursales(business_entity_id)

        if consulta_sucursales:
            fiscal_detail_id = self.fetchone("""
                                    SELECT AddressFiscalDetailID
                                    FROM orgBusinessEntityMainInfo
                                    WHERE BusinessEntityID = ?
                                             """, (business_entity_id,))

            for sucursal in consulta_sucursales:
                address_detail_id = sucursal['AddressDetailID']

                if address_detail_id == fiscal_detail_id:
                    consulta_direcciones.append(sucursal)

                if address_detail_id != fiscal_detail_id and address_detail_id not in address_detail_ids:
                    consulta_direcciones.append(sucursal)

        nombres_cbx = []

        for direccion in consulta_direcciones:
            address_name = direccion.get('AddressName', None)
            depot_name = direccion.get('DepotName', None)

            nombre = address_name if not depot_name else depot_name
            nombres_cbx.append(nombre)

        if cbx_direcciones:
            cbx_direcciones['values'] = nombres_cbx
            cbx_direcciones.set(nombres_cbx[0])

        return consulta_direcciones

    def rellenar_cbx_colonias_por_ruta(self, cbx_colonia):

        consulta_colonias = self.fetchall("""
                   SELECT CountryAddressID, State, Municipality, MunicipalityCode, StateCode, AutonomiaCode, 
                            CountryID, CountryCode, Pais, CityCode, Autonomia, City,
                          EFA.ZoneID, ZipCode, CargoEnvio DeliveryCost
                    FROM engRefCountryAddress EFA INNER JOIN
					orgZone Z ON EFA.ZoneID = z.ZoneID
                    WHERE Efa.ZoneID IS NOT NULL
                    ORDER BY City
                """, ())
        colonias = [colonia['City'] for colonia in consulta_colonias]
        colonias.insert(0, 'Seleccione')

        cbx_colonia['values'] = colonias
        cbx_colonia.set(colonias[0])

        return consulta_colonias

    def borrar_direccion(self, address_detail_id, usuario_id):

        self.command("""
                     DECLARE @UsuarioID INT = ?
                     DECLARE @DireccionID INT = ?
                     
                     UPDATE orgAddressDetail SET DeletedOn = GETDATE(), DeletedBy = @UsuarioID WHERE AddressDetailID = @DireccionID
                     UPDATE orgAddress SET DeletedOn = GETDATE(), DeletedBy = @UsuarioID WHERE AddressDetailID = @DireccionID

                     """,
                     (usuario_id, address_detail_id))
        

    def buscar_direcciones_adicionales(self, business_entity_id):

        return self.fetchall("""
                SELECT ADT.AddressDetailID, AD.AddressName, ADT.City, 
                        CAST(ADT.CreatedOn as date) CreatedOn, U.UserName, 
                        ADT.Street, ADT.ExtNumber, ADT.Comments, ADT.ZipCode, ADT.StateProvince,
						ADT.Municipality, ADT.StateProvinceCode, ADT.MunicipalityCode, ADT.CityCode, ADT.Telefono, 
                            ISNULL(ADT.Correo,'') Correo, ISNULL(ADT.Celular,'') Celular,
                        AD.DepotID,
                        CAST((select * from [dbo].[zvwBuscarCargoEnvio-AddressDetailID](ADT.AddressDetailID)) AS DECIMAL(10,2)) AS DeliveryCost
                FROM orgAddress AD INNER JOIN
                    orgAddressDetail ADT ON AD.AddressDetailID = ADT.AddressDetailID INNER JOIN
                    engUser U ON ADT.CreatedBy = U.UserID
                WHERE AD.BusinessEntityID = ? AND AD.DeletedOn IS NULL AND AD.AddressTypeID <> 1
            """, (business_entity_id))

    def buscar_detalle_de_direccion(self, address_detail_id, uuid=None):

        if uuid:
            address_detail_id = self.fetchone('SELECT AddressDetailID FROM orgAddress WHERE UUID = ?',(uuid,))

        return self.fetchall("""
                    DECLARE @AddressDetailID INT = ?
                    SELECT AD.AddressDetailID, AD.AddressName, ISNULL(AD.DepotID,0) 
                             DepotID, ADT.Telefono,
                            ADT.Street, ADT.ExtNumber, ADT.Comments,
                            ADT.ZipCode, ADT.City, ADT.StateProvince, ADT.Municipality,ADT.CityCode,
                            CAST((select * from [dbo].[zvwBuscarCargoEnvio-AddressDetailID](ADT.AddressDetailID)) AS DECIMAL(10,2)) AS DeliveryCost,
                            ISNULL(ADT.Correo,'') Correo, ISNULL(ADT.Celular,'') Celular
                    FROM orgAddress AD INNER JOIN
                        orgAddressDetail ADT ON AD.AddressDetailID = AD.AddressDetailID
                    WHERE AD.AddressDetailID = @AddressDetailID AND ADT.AddressDetailID = @AddressDetailID
                """,(address_detail_id,))

    def buscar_direcciones_cliente(self, business_entity_id):

        return self.fetchall("""
                SELECT
                    ADT.AddressDetailID,
                    AD.AddressTypeID,
                    CASE
                        WHEN ISNULL(AL.DepotID, 0) = 0 THEN AD.AddressName
                        ELSE AL.DepotName
                    END AS AddressName,
                    ISNULL(AL.DepotID, ISNULL(AD.DepotID, 0)) AS DepotID,
                    ADT.City,
                    ADT.CreatedOn,
                    U.UserName,
                    ADT.Street,
                    ADT.ExtNumber,
                    ADT.Comments,
                    ADT.ZipCode,
                    ADT.StateProvince,
                    ADT.Municipality,
                    ADT.StateProvinceCode,
                    ADT.MunicipalityCode,
                    ADT.CityCode,
                    ADT.Telefono,
                    CAST(
                        (SELECT *
                        FROM dbo.[zvwBuscarCargoEnvio-AddressDetailID](ADT.AddressDetailID)
                        ) AS DECIMAL(10, 2)
                    ) AS DeliveryCost,
                    ISNULL(ADT.Correo, '')  AS Correo,
                    ISNULL(ADT.Celular, '') AS Celular
                FROM orgAddress AS AD
                INNER JOIN orgAddressDetail AS ADT
                    ON AD.AddressDetailID = ADT.AddressDetailID
                INNER JOIN engUser AS U
                    ON ADT.CreatedBy = U.UserID
                LEFT JOIN orgDepot AS AL
                    ON ADT.AddressDetailID = AL.AddressDetailID
                WHERE
                    AD.BusinessEntityID = ?
                    AND AD.DeletedOn IS NULL;
            """, (business_entity_id))

    def buscar_info_productos(
        self,
        ids_productos,
        lista_precios=None,
        no_en_venta=None,
        business_entity_id=0
    ):

        _ids_productos = ids_productos if isinstance(ids_productos, list) else [ids_productos]
        customer_type = lista_precios if lista_precios else 2

        usar_precio_especial = 1 if int(business_entity_id or 0) > 0 else 0

        sql = f"""
            SELECT  
                P.ProductID, 
                P.ProductName, 
                P.ProductKey, 
                P.Category1,
                P.Unit, 
                P.ClaveUnidad, 
                P.ProductTypeID, 
                P.AvailableForSale,
                P.ClaveProdServ, 
                P.CostPrice, 
                ISNULL(P.CantidadAjustes,0) CantidadAjustes,
                P.FechaCosto,
                P.ItemCosto, 
                P.TipoDeLinea, 
                P.TaxTypeID, 
                ISNULL(I.QtyPresent, 0) AS QtyPresent,

                -- 🔑 Precio final
                CASE 
                    WHEN {usar_precio_especial} = 1 AND PE.SalePrice IS NOT NULL
                        THEN PE.SalePrice
                    ELSE Pre.SalePrice
                END AS SalePrice,

                ISNULL(OFE.PrecioAnterior,0) AS PrecioAnteriorOferta,
                ISNULL(P.Equivalencia, 0) AS Equivalencia,
                P.ProductTypeIDCayal,
                P.PluCayal,
                P.WebStoreCayal,
                P.Featured,
                P.ProductionComments

            FROM orgProduct P

            LEFT JOIN (
                SELECT ProductID, DepotID, QtyPresent 
                FROM vwLBSProductQuantityList 
                WHERE DepotID = 2
            ) I ON P.ProductID = I.ProductID

            LEFT JOIN orgProductCustomerTypeSalePrice Pre
                ON P.ProductID = Pre.ProductID
            AND Pre.CustomerTypeID = ?

            LEFT JOIN orgProductSalePriceEspecial PE
                ON PE.ProductID = P.ProductID
            AND PE.BusinessEntityID = ?
            AND PE.DeletedOn IS NULL
            AND PE.Status = 1

            LEFT JOIN (
                SELECT DISTINCT
                    OFED.ProductID,
                    OFED.PrecioAnterior
                FROM zvwOfertasCayal OFE
                INNER JOIN zvwOfertasCayalDetalle OFED
                    ON OFE.DocumentID = OFED.DocumentID
                WHERE OFE.[Status] = 1
                AND OFED.Lista = ?
            ) OFE ON P.ProductID = OFE.ProductID

            WHERE 
                P.DeletedOn IS NULL
                {"AND P.AvailableForSale = 1" if not no_en_venta else ""}
                AND P.ProductID IN ({','.join('?' for _ in _ids_productos)})

            ORDER BY P.ProductName
        """

        params = [
            customer_type,            # Pre.CustomerTypeID
            business_entity_id,       # PE.BusinessEntityID
            customer_type             # OFED.Lista
        ] + list(_ids_productos)

        consulta = self.fetchall(sql, params)

        if consulta:
            return consulta

        # fallback existente (no se toca)
        sql = sql.replace("WHERE DepotID = 2", "WHERE P.ProductTypeID = 3")
        consulta = self.fetchall(sql, params)
        return consulta
    
    def buscar_product_id_termino(self, termino_buscado):
         
         return self.fetchall("""
                DECLARE @Termino NVARCHAR(255) = ?
                             
                SELECT P.ProductID
                FROM orgProduct P 
                WHERE CAST(P.ProductKey AS NVARCHAR(255)) LIKE '%' + @Termino + '%' 
                            OR CAST(P.ProductName AS NVARCHAR(255)) LIKE '%' + @Termino + '%'
                AND P.DeletedOn IS NULL
                """, (termino_buscado,))
    
    def buscar_product_id_clave(self, termino_buscado):
         
         return self.fetchall("""
                DECLARE @Termino NVARCHAR(255) = ?
                             
                SELECT P.ProductID
                FROM orgProduct P 
                WHERE CAST(P.ProductKey AS NVARCHAR(255)) = @Termino
                AND P.DeletedOn IS NULL
                """, (termino_buscado,))
        
    def buscar_product_id_linea(self, linea):
         
         return self.fetchall("""
                DECLARE @Termino NVARCHAR(255) = ?
                             
                SELECT P.ProductID
                FROM orgProduct P 
                WHERE CAST(P.Category1 AS NVARCHAR(255)) LIKE '%' + @Termino + '%' 
                AND P.DeletedOn IS NULL
                """, (linea,))

    def buscar_precios_producto(self, product_id):

        return self.fetchall(""" 
                SELECT P.ProductID,	P.CustomerTypeID, P.SalePrice
                FROM orgProductCustomerTypeSalePrice P
                WHERE P.ProductID = ?
                """,(product_id))

    def buscar_productos_en_oferta(self, lista_precios = None):

        sql = """
                SELECT TOF.ProductID, PrecioAnteriorV SalePriceBefore,
                            PrecioOferta SalePrice, Lista, 
                             Dia, FechaAlta, FechaBaja, P.ProductName, TP.Value Tipo,
                            P.ProductKey, P.ClaveUnidad, P.TaxTypeID, P.ClaveProdServ
                FROM zvwProductosOfertadosCayal TOF INNER JOIN
                    zvwOfertasCayalDetalle TOFD ON TOF.DocumentID = TOFD.DocumentID INNER JOIN
                    orgProduct P ON TOF.ProductID  = P.ProductID INNER JOIN
					zvwTiposDeOfertaCayalMnu TP ON TOF.TipoOferta = TP.ID
                WHERE TOF.ProductID = TOFD.ProductID
                """
        if lista_precios:
            sql = f"""
                SELECT TOF.ProductID, PrecioAnteriorV SalePriceBefore,
                        PrecioOferta SalePrice, Lista, 
                        Dia, FechaAlta, FechaBaja, P.ProductName, TP.Value Tipo,
                        P.ProductKey, P.ClaveUnidad, P.TaxTypeID,  P.ClaveProdServ
                FROM zvwProductosOfertadosCayal TOF INNER JOIN
                    zvwOfertasCayalDetalle TOFD ON TOF.DocumentID = TOFD.DocumentID INNER JOIN
                    orgProduct P ON TOF.ProductID  = P.ProductID INNER JOIN
					zvwTiposDeOfertaCayalMnu TP ON TOF.TipoOferta = TP.ID
                WHERE TOF.ProductID = TOFD.ProductID AND Lista = {lista_precios}
                """
        return self.fetchall(sql)

    
    def buscar_existencia_productos(self, ids_productos):
        if not isinstance(ids_productos, list):
            _ids_productos = [ids_productos]

        sql = """
                SELECT P.ProductID,
                       ISNULL(I.QtyAvailable,0) - ISNULL(P.CantidadAjustes,0) Existencia 
                FROM orgProduct P INNER JOIN
                vwLBSProductQuantityList I ON P.ProductID = I.ProductID
                WHERE P.ProductID IN ({})
            """.format(','.join('?' for _ in _ids_productos))
        
        return self.fetchall(sql,(_ids_productos))
    

    def buscar_informacion_usos_producto(self, product_id):

        return self.fetchall("""
                SELECT P.ProductID, Info.Observaciones, Info.Preparacion, 
                             Info.Presentacion, Info.Caracteristicas, P.ProductName,
                        Info.PathImagen
                FROM zvwInformacionProductos Info INNER JOIN
                    orgProduct P ON Info.ProductID = P.ProductID
                WHERE P.ProductID = ?
                """, (product_id))
    
    def actualiza_agenda_documento_mayoreo(self, documento):
        self.command("""
            DECLARE @Documento INT = ?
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
        """,(documento,))
        
    
    def afectar_informacion_usos_productos(self, diccionario):
        parametros = (
            diccionario['ProductID'], 
            diccionario['Observaciones'],
            diccionario['Preparacion'],
            diccionario['Presentacion'],
            diccionario['Caracteristicas'],
            diccionario['PathImagen']
        )

        self.command("""
            DECLARE @ProductID INT = ?
            DECLARE @Observaciones NVARCHAR(MAX) = ?
            DECLARE @Preparacion NVARCHAR(MAX) = ?
            DECLARE @Presentacion NVARCHAR(MAX) = ?
            DECLARE @Caracteristicas NVARCHAR(MAX) = ?
            DECLARE @PathImagen NVARCHAR(MAX) = ?

            MERGE INTO zvwInformacionProductos AS target
            USING (SELECT @ProductID AS ProductID) AS source
            ON target.ProductID = source.ProductID
            WHEN MATCHED THEN
                UPDATE SET 
                    target.Observaciones = @Observaciones,
                    target.Preparacion = @Preparacion,
                    target.Presentacion = @Presentacion,
                    target.Caracteristicas = @Caracteristicas,
                    target.PathImagen = @PathImagen
            WHEN NOT MATCHED BY TARGET THEN
                INSERT (ProductID,
                        Observaciones,
                        Preparacion,
                        Presentacion,
                        Caracteristicas,
                        PathImagen)
                VALUES (@ProductID, @Observaciones, @Preparacion,
                        @Presentacion, @Caracteristicas, @PathImagen);
            """, parametros)



    def buscar_en_historial_ultimo_costo_producto(self, product_id, document_item_id):
            # esta funcion busca el ultimo costo del producto sin atender al hecho 
            # de que puede o no  pertenecer a un documento cancelado o borrado
        consulta = self.fetchall("""
                       	SELECT TOP(1) Row#, DocumentItemID, CostPrice, Cancelado, DateItem
                        FROM(
                            SELECT 
                                    ROW_NUMBER() OVER(ORDER BY DT.DocumentItemID DESC) AS Row#,
                                    DT.DocumentItemID,
                                    CASE WHEN D.ModuleID = 152 THEN DT.UnitPrice ELSE DT.CostPrice END CostPrice,
                                    DT.DateItem,
                                    CASE WHEN   D.CancelledOn IS NOT NULL OR D.DeletedOn IS NOT NULL THEN 1 ELSE 0 END Cancelado

                                FROM
                                    docDocument D INNER JOIN
                                    docDocumentItem DT ON D.DocumentID = DT.DocumentID
                                    
                                WHERE DT.ProductID = ?
                                    AND D.ModuleID IN (202, 152, 203)
                                    AND DT.DocumentItemID <> ?
                                )TB
                            WHERE Cancelado = 0
							ORDER BY Row#

                            """, (product_id, document_item_id))

        return consulta[0] if consulta else {}

    def buscar_ultimo_costo_producto(self, product_id):
                # esta funcion recupera el ultimo costo desde el producto
        return self.fetchall("""
                    SELECT ISNULL(CostPrice, 0) CostPrice, ISNULL(FechaCosto, CreatedOn) FechaCosto, ItemCosto 
                    FROM orgProduct 
                    WHERE ProductID = ?
                """, (product_id,))[0]

    def buscar_usos_de_cfdi(self):
        return self.fetchall("""
            -- omite usos de cfdi no validos para cayal
            SELECT * FROM vwcboAnexo20v40_UsoCFDI WHERE ID NOT IN (12, 23) ORDER BY ID
            """, ())
    
    def buscar_formas_de_pago(self):
        return self.fetchall("""
            -- formas de pago aceptadas por cayal
            SELECT * FROM vwcboAnexo20v33_FormaPago WHERE ID IN (1, 2, 3, 4, 28, 99)
            """, ())
    
    def buscar_metodos_de_pago(self):
        return self.fetchall("""
            SELECT * FROM vwcboAnexo20v33_MetodoDePago
            """, ())

    def buscar_regimenes_ficales(self):
        return self.fetchall("""
                SELECT * FROM vwcboAnexo20v40_RegimenFiscal WHERE ID NOT IN (3,4)
                            """, ())
    
    def buscar_info_cliente(self, business_entity_id):
        return self.fetchall(
            'SELECT * FROM [dbo].[zvwBuscarInfoCliente-BusinessEntityID](?)',
            (business_entity_id,))

    def buscar_terminales_bancarias(self):
        return self.fetchall('SELECT ID, Banco, Afiliacion, Barcode, FinancialEntityID FROM zvwTerminalesBancariasCayalMenu WHERE Status = 0', ())


    def insertar_cobro_en_documento(self, parametros, financial_operation_id = None):
        
        if not financial_operation_id:
            parametros_cobro = (parametros['payment_method_id'], parametros['business_entity_id'],
                            parametros['amount'], parametros['date_operation'],
                            parametros['official_number'], parametros['official_name'],
                            parametros['financial_entity_id'], parametros['afiliacion'],
                            parametros['created_by'])
        
            financial_operation_id = self.crear_cobro(parametros_cobro)

        parametros_integracion = (parametros['document_id'], parametros['date_operation'],
                                  parametros['amount'], financial_operation_id)
        
        self.integrar_cobro_documento(parametros_integracion)
        
        self.actualizar_status_paid(parametros['document_id'], parametros['total_paid'], parametros['total'])
        
        if parametros['payment_method_id'] in (28, 4):
            self.actualizar_cobro_tarjeta(parametros['document_id'])

        return financial_operation_id

    def actualizar_status_paid(self, document_id, total_paid, total):
        balance = total - total_paid

        if balance == total:
            status_paid_id = 3

        if balance == 0:
            status_paid_id = 1

        if balance > 0:
            status_paid_id = 2

        if balance < 0:
            status_paid_id = 4

        self.command(
            'UPDATE docDocument SET Balance = ?, StatusPaidID = ?, TotalPaid = ? WHERE DocumentID = ?',
            (balance, status_paid_id, total_paid, document_id))
    
    def actualizar_cobro_tarjeta(self, document_id):
        self.command('UPDATE docDocument SET CobroTarjeta = 1 WHERE DocumentID = ?',
                     (document_id,))

    def crear_cobro(self, parametros):

        return self.command("""
                             
            DECLARE @PaymentMethodID INT = ?
            DECLARE @BusinessEntityID INT = ?
            DECLARE @Amount FLOAT = ?
            DECLARE @DateOperation DATETIME2 = ?
            DECLARE @OfficialNumber NVARCHAR(20) = ?
            DECLARE @OfficialName NVARCHAR(255) = ?
            DECLARE @BancoID INT = ?
            DECLARE @Afiliacion BIGINT = ?                             
            DECLARE @CreatedBy INT = ?
            DECLARE @TextoCobro NVARCHAR(100)
                                             
            SET @TextoCobro = (CASE
                                WHEN @PaymentMethodID = 1 THEN 'Cobro Efectivo A '
                                WHEN @PaymentMethodID = 2 THEN 'Cobro Cheque A '
                                WHEN @PaymentMethodID = 3 THEN 'Cobro Transferencia A '
                                WHEN @PaymentMethodID = 4 THEN 'Cobro TCredito A '
                                WHEN @PaymentMethodID = 28 THEN 'Cobro TDebito A '
                                ELSE '' END)
                                                               
            INSERT INTO docFinancialOperation (ModuleID, DocumentTypeID, DocRecipientID, OwnedBusinessEntityID, BusinessEntityID, CurrencyID,
                                                Rate, FinancialEntityID, PaymentMethodID, AmountRate, Amount, FinancialEntityAmount, Description,
                                                CreatedOn, CreatedBy, DateOperation, DateAffectation, DebitCreditCoef, TotalLetter, RFC, RecipientName,
                                                BancoID, Afiliacion)
                      VALUES (248, 31, 1, 1, @BusinessEntityID, 3, 1, 2, @PaymentMethodID, @Amount, @Amount, @Amount, @TextoCobro, GETDATE(),
                                @CreatedBy, @DateOperation, @DateOperation, 1, dbo.FNCANTIDADCONLETRA(@Amount), @OfficialNumber, @OfficialName,
                                @BancoID, @Afiliacion)

        """, (parametros))

    def integrar_cobro_documento(self, parametros):
        
        self.command("""
            DECLARE @DocumentID INT = ?
            DECLARE @DateOperation DATETIME2 = ?
            DECLARE @Amount FLOAT = ?
            DECLARE @FinancialOperationID BIGINT = ?
            DECLARE @PartialityNumber INT

            SET @PartialityNumber = ( SELECT COUNT(DocumentPaymentID) 
                                    FROM docDocumentPayment
                                    WHERE DocumentID = @DocumentID 
                                        AND DeletedOn IS NULL)

            INSERT INTO docDocumentPayment (DocumentID, FinancialOperationID, DateOperation, Amount, Rate, AmountPaidCurrency, PartialityNumber)
                    VALUES (@DocumentID, @FinancialOperationID, @DateOperation, @Amount, 1, @Amount, @PartialityNumber+1)
            """, (parametros))

    def buscar_rutas_cayal(self):
        return self.fetchall("""
                            SELECT ZoneID, ZoneName, TipoRuta,
                                   TipoRutaID, SubTipoRuta, SubTipoRutaID, 
                                    ISNULL(CargoEnvio,0) CargoEnvio
                            FROM orgZone
                            WHERE DeletedOn IS NULL AND ZoneID NOT IN (1048, 1049, 1009)
                            ORDER BY ZoneName
                            """, ())
    
    def crear_pedido_cayal(self, parametros_pedido):

        return self.exec_stored_procedure('zvwCrearDocumentoPedidoCayal', parametros_pedido)
    
    def crear_pedido_cayal2(self, parametros_pedido):

        return self.exec_stored_procedure('zvwCrearDocumentoPedidoCayal2', parametros_pedido)
    
    def buscar_monto_cartera(self, business_entity_id):
        return self.fetchone("""
                    SELECT FORMAT(SUM(Balance), 'C', 'es-MX') Cartera
                    FROM docDocument D
                    WHERE D.CancelledOn IS NULL AND D.StatusPaidID<>1 
                        AND D.BusinessEntityID= ? AND D.ModuleID IN (21,1400,1319) AND D.Balance<>0 
                """, (business_entity_id,))

    def buscar_documentos_con_saldo(self, business_entity_id):
        return self.fetchall("""
                SELECT
                    ROW_NUMBER() OVER(ORDER BY D.DocumentID ASC) AS N,
                    CAST(D.CreatedOn AS date) AS Fecha,
                    CASE WHEN D.chkCustom1 = 1 THEN 'Remisión' ELSE 'Factura' END AS TipoDocto,
                    ISNULL(D.FolioPrefix,'') + ISNULL(D.Folio,'')         AS Folio,
                    CFD.FormaPago                                        AS FP,
                    FORMAT(D.Total,    'C','es-MX')                      AS Total,
                    FORMAT(D.TotalPaid,'C','es-MX')                      AS Pagado,
                    FORMAT(D.Balance,  'C','es-MX')                      AS Saldo,
                    ISNULL(A.DepotName,'')                               AS Sucursal,
                    D.DocumentID,
                    ISNULL(D.OrderDocumentID,0)                         AS OrderDocumentID,
                    D.BusinessEntityID,
                    ISNULL(LDC.LiquidationID,0)                         AS LiquidationID,
                    LQ.Status                                           AS LiquidationStatus
                    FROM docDocument D
                    INNER JOIN docDocumentExtra      X   ON D.DocumentID = X.DocumentID
                    LEFT  JOIN orgDepot              A   ON X.BusinessEntityDepotID = A.DepotID
                    INNER JOIN docDocumentCFD        CFD ON D.DocumentID = CFD.DocumentID
                    INNER JOIN vwcboAnexo20v33_FormaPago FP ON CFD.FormaPago = FP.Clave
                    /* aquí extraemos UNA SOLA LiquidationID por documento */
                    LEFT JOIN (
                        SELECT DocumentID,
                            MAX(LiquidationID) AS LiquidationID
                        FROM DetailLiquitationOrdersCayal
                        GROUP BY DocumentID
                    ) LDC ON D.DocumentID = LDC.DocumentID
                    LEFT JOIN LiquidationOrdersCayal LQ  ON LQ.LiquidationID = LDC.LiquidationID
                    WHERE D.CancelledOn   IS NULL
                    AND D.StatusPaidID <> 1
                    AND D.BusinessEntityID = ?
                    AND D.ModuleID      IN (21,1400,1319)
                    AND D.Balance      <> 0
                    ORDER BY CAST(D.CreatedOn AS date);
                    """, (business_entity_id,))
    
    def buscar_clientes_por_nombre(self, termino_buscado):
     
        return  self.fetchall("""
                            DECLARE @Valor NVARCHAR(255) = ?
                            SELECT E.BusinessEntityID,E.OfficialName
                            FROM orgCustomer C INNER JOIN
                                orgBusinessEntity E ON C.BusinessEntityID=E.BusinessEntityID
                            WHERE E.OfficialName LIKE '%'+@Valor+'%' AND C.DeletedOn IS NULL
                                AND E.DeletedOn IS NULL AND E.BusinessEntityID NOT IN(1,8179,9277)
                        """, (termino_buscado,))
    
    def buscar_clientes_por_nombre_similar(self, termino_buscado):
        # Dividir el término en palabras clave
        palabras = termino_buscado.split()

        # Construir dinámicamente la condición WHERE para incluir todas las palabras
        condiciones = " AND ".join([f"E.OfficialName LIKE '%' + ? + '%'" for _ in palabras])

        # Crear el query dinámico
        query = f"""
            SELECT E.BusinessEntityID, E.OfficialName
            FROM orgCustomer C
            INNER JOIN orgBusinessEntity E ON C.BusinessEntityID = E.BusinessEntityID
            WHERE {condiciones}
            AND C.DeletedOn IS NULL
            AND E.DeletedOn IS NULL
            AND E.BusinessEntityID NOT IN (1, 8179, 9277)
        """

        # Imprimir para depurar
        #print(f"Consulta generada:\n{query}")
        #print(f"Parámetros: {palabras}")

        # Ejecutar el query pasando las palabras como parámetros
        return self.fetchall(query, palabras)
    
    def buscar_siguiente_folio_pedido_cayal(self):
        return self.fetchone('SELECT * from [dbo].[zvwBuscarFolioSiguientePedidoCayal-ModuloID](1687)',())

    def buscar_costo_servicio_domicilio(self, address_detail_id):
        return self.fetchone('SELECT * FROM [dbo].[zvwBuscarCargoEnvio-AddressDetailID](?)',
                             (address_detail_id))

    def buscar_nombre_de_usuario(self, user_id):
        return self.fetchone('SELECT UserName  FROM engUser WHERE UserID = ?', (user_id,))
    
    def buscar_formas_pago_pedido_cayal(self):
        return self.fetchall('select PaymentTermID, PaymentTermName from OrdersPaymentTermCayal',())
    
    def buscar_horarios_pedido_cayal(self):
        return self.fetchall('select ScheduleID, Value, Quantity, Status from OrderSchedulesCayal',())
    
    def buscar_tipos_entrega_pedido_cayal(self):
        return self.fetchall('select DeliveryTypesID, DeliveryTypesName from OrdersDeliveryTypesCayal',())
    
    def buscar_tipos_produccion_pedido_cayal(self):
        return self.fetchall('select ProductionTypesID, OrdersProductionTypesName, Value from OrdersProductionTypesCayal',())
    
    def buscar_status_pedido_cayal(self):
        return self.fetchall('select TypeStatusID, TypeStatusName from OrderStatusTypesCayal',())
    
    def buscar_tipos_prioridad_pedidos_cayal(self):
        return self.fetchall('select  ID, Value from OrderTypesPriorityCayal',())
    
    def buscar_tipo_origen_pedidos_cayal(self):
        return self.fetchall('select ID, Value from OrderTypesOriginsCayal',())
    
    def buscar_tipos_pedidos_cayal(self):
        return self.fetchall('select ID, Value from OrderTypesCayal',())
    
    def buscar_tipos_confirmacion_pago_pedidos_cayal(self):
        return self.fetchall('select ID, Value from OrderPaymentConfirmedOptions',())
    
    def relacionar_documentos(self, documento, origen = 0, destino = 0):
        
        self.command("""
                        DECLARE @Origen INT = ?
                        DECLARE @Destino INT = ?
                        DECLARE @Documento INT = ?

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
                        """, (origen, destino, documento))

    def buscar_pedidos_relacionables(self, business_entity_id):
        return self.fetchall("""
                            SELECT  ISNULL(P.FolioPrefix,'')+ ISNULL(P.Folio,'') Folio,
                                    T.Value Tipo,
                                    Cast(P.DeliveryPromise as date) Entrega, 
                                    E.Value Hora,
                                    S.TypeStatusName Status,
                                    P.OrderDocumentID,
                                    CASE 
                                    WHEN CAST(P.CreatedOn AS date) = CAST(GETDATE() AS date) 
                                        THEN DATEDIFF(MINUTE, P.CreatedOn, GETDATE())
                                    ELSE -1 
                                    END AS MinutosTranscurridos
                            FROM docDocumentOrderCayal P INNER JOIN                       
								OrderSchedulesCayal E ON P.ScheduleID = E.ScheduleID INNER JOIN
								OrderTypesCayal T ON P.OrderTypeID = T.ID INNER JOIN
                                OrderStatusTypesCayal S ON P.StatusID = S.TypeStatusID
                            WHERE P.CancelledOn IS NULL 
                            AND  CAST( GETDATE() - 7 as date) < CAST(P.CreatedOn as date)
                            AND P.BusinessEntityID = ?
                            AND P.OrderTypeID = 1
                            ORDER BY OrderDocumentID DESC
                            """,(business_entity_id,))
    
    def buscar_parametros_pedido(self, order_document_id):

        return self.fetchall("""
                            SELECT 
                                OrderTypeID,
                                OrderTypeOriginID,
                                ScheduleID,
                                OrderDeliveryTypeID,
                                PriorityID,
                                WayToPayID,
                                CreatedBy,
                                DeliveryPromise,
                                CreatedOn,
                                CommentsOrder,
                                BusinessEntityID,
                                RelatedOrderID,
                                ZoneID,
                                SubTotal,
                                TotalTax,
                                Total,
                                HostName,
                                AddressDetailID,
                                DocumentTypeID,
                                OrderDeliveryCost,
                                PaymentConfirmedID
                            FROM 
                                docDocumentOrderCayal
                            WHERE OrderDocumentID = ?
                            """,(order_document_id))

    def buscar_numero_pedidos_por_horario(self, fecha):
        return self.fetchall("""
							SELECT H.ScheduleID, H.Value, H.Quantity, H.Status,
                                ISNULL(ORI.OrdersNumber, 0) AS OrdersNumber
                            FROM OrderSchedulesCayal H
                            LEFT OUTER JOIN (
                                SELECT COUNT(P.OrderDocumentID) AS OrdersNumber,
                                    E.ScheduleID,
                                    E.Value
                                FROM docDocumentOrderCayal P
                                INNER JOIN OrderSchedulesCayal E ON P.ScheduleID = E.ScheduleID
                                INNER JOIN OrderTypesCayal T ON P.OrderTypeID = T.ID
                                INNER JOIN OrderStatusTypesCayal S ON P.StatusID = S.TypeStatusID
                                WHERE P.CancelledOn IS NULL 
                                AND CAST( ?  AS date) = CAST(P.DeliveryPromise AS date)
                                AND P.OrderTypeID = 1
                                GROUP BY E.ScheduleID, E.Value
                            ) AS ORI ON H.ScheduleID = ORI.ScheduleID
                    """,(fecha))

    def insertar_registro_bitacora_pedidos(self, order_document_id, change_type_id, user_id, comments = None):
        
        change_type = self.fetchone('SELECT ChangeType FROM CayalOrdersReasonsLog WHERE ChangeTypeID = ?',
                                    (change_type_id,))
        
        self.command("""
                    INSERT INTO CayalOrdersChangeLog (
                        OrderDocumentID,
                        ChangeTypeID,
                        ChangeType,
                        ChangeDetails,
                        CreatedBy,
                        CreatedOn
                        )
                     VALUES(?, ?, ?, ?, ?, GETDATE())
                    """,(order_document_id,
                        change_type_id,
                        change_type,
                        comments,
                        user_id))
	
    def actualizar_totales_pedido_cayal(self, order_document_id, sub_total, total_tax, total):
        self.command("""
                    UPDATE docDocumentOrderCayal SET SubTotal = ?,
                                                     TotalTax = ?,
                                                     Total = ?
                    WHERE OrderDocumentID = ?
                    """,(sub_total, total_tax, total, order_document_id))
        
    def obtener_info_liquidacion(self, liquidation_id):
        return self.fetchall("""
            SELECT  'LQ-' + CAST(LQ.LiquidationID AS VARCHAR) AS Folio, U.UserName VendorName, LQ.[Status], U.UserID VendorUserID
            FROM LiquidationOrdersCayal LQ INNER JOIN
                engUser U ON LQ.VendorUserID = U.UserID
            WHERE LQ.LiquidationID  = ?
                      """,(liquidation_id,))
    
    def obtener_acumulado_contra_recibos_liquidacion(self, liquidation_id):
        return self.fetchall("""
            SELECT
                COALESCE(SUM(CAST(Balance AS DECIMAL(18,2))), 0) AS Total,
                COUNT(*) AS Numero
            FROM docContraReceiptsOrders
            WHERE LiquidationID = ? AND DeletedOn IS NULL
        """,(liquidation_id,))
    
    def obtener_acumulado_pedidos_del_dia(self, liquidation_id, user_id):
        filas = self.fetchall(
            """
            EXEC dbo.pedidosdeldiausuario ?, ?
            """,
            (liquidation_id, user_id)
        )

        total = sum((fila.get("Total") or 0) for fila in filas)
        numero = len(filas)

        return {
            "Total": total,
            "Numero": numero
        }
    
    def obtener_contra_recibos_liquidacion(self, liquidation_id):
        return self.fetchall("""
                SELECT 
                    CR.ID ItemID,
                    D.DocumentID,
                    D.Folio,
                    CAST(CR.Total AS DECIMAL(18,2)) AS Total,
                    CAST(CR.TotalPaid AS DECIMAL(18,2)) AS Pagado,
                    CAST(CR.Balance AS DECIMAL(18,2)) AS Saldo,
                    CR.OfficialName AS Cliente,
                    CAST(GETDATE() as date) AS Fecha,
                    CR.LiquidationID,
                    FP.[Value] AS FP,
                    ISNULL(DP.DepotName, '') AS Sucursal,
                    CASE
                        WHEN X.AddressDetailID = 0 THEN ADTF.City
                        ELSE ADT.City
                    END AS Colonia,
                    CAST(D.CreatedOn as date) AS FechaDoc
                FROM docContraReceiptsOrders CR
                INNER JOIN docDocument D ON CR.DocumentID = D.DocumentID
                INNER JOIN docDocumentCFD CFD ON D.DocumentID = CFD.DocumentID
                INNER JOIN vwcboAnexo20v33_FormaPago FP ON CFD.FormaPago = FP.Clave
                INNER JOIN docDocumentExtra X ON D.DocumentID = X.DocumentID
                LEFT OUTER JOIN orgDepot DP ON X.BusinessEntityDepotID = DP.DepotID
                INNER JOIN orgBusinessEntityMainInfo EM ON CR.BusinessEntityID = EM.BusinessEntityID
                INNER JOIN orgAddressDetail ADTF ON EM.AddressFiscalDetailID = ADTF.AddressDetailID
                LEFT OUTER JOIN orgAddressDetail ADT ON X.AddressDetailID = ADT.AddressDetailID
                WHERE CR.DeletedON IS NULL AND D.CancelledOn IS NULL AND CR.LiquidationID = ?
            """, (liquidation_id,))

    def obtener_items_liquidacion(self, liquidation_id):
        return self.fetchall('EXEC sp_DetalleDocumentosLiquidacion ?', (liquidation_id,))
        
    def obtener_acumulado_cartera_liquidacion(self, liquidation_id):
        return self.fetchall("""
            SELECT
                COALESCE(SUM(CAST(Balance AS DECIMAL(18,2))), 0) AS Total,
                COUNT(*) AS Numero
            FROM OrderReceivableDocuments
            WHERE LiquidationID = ? AND DeletedOn IS NULL
        """,(liquidation_id,))
        
    def actualizar_totales_liquidacion(self, liquidacion_id):
        def _calcular_morralla(n):
            residuo = n % 50  # Obtiene el residuo respecto a 100
            base_ajustada = n - residuo  # Resta el residuo para obtener el múltiplo de 100 más cercano hacia abajo
            return residuo, base_ajustada

        info_liquidacion  = self.obtener_info_liquidacion(liquidacion_id,)

        usuario = info_liquidacion[0]['VendorName']
        user_id = info_liquidacion[0]['VendorUserID']
        liquidation_status_id = info_liquidacion[0]['Status']
        folio = info_liquidacion[0]['Folio']

        formas_pago = {
            1: "01 - Efectivo",
            2: "02 - Cheque nominativo",
            3: "03 - Transferencia electrónica de fondos",
            4: "04 - Tarjeta de crédito",
            28: "28 - Tarjeta de débito"
        }

        elementos_liquidacion = self.fetchall('EXEC sp_ResumenCobrosPorLiquidacion ?;',(liquidacion_id,))

        configuracion_cobros = {
            1: ("TotalCash", "NumberPaymentsCash"),
            2: ("TotalCheck", "NumberPaymentsCheck"),
            3: ("TotalTransfer", "NumberPaymentsTransfer"),
            4: ("TotalCreditCard", "NumberPaymentsCreditCard"),
            28: ("TotalDebitCard", "NumberPaymentsDebitCard"),
            99: ("TotalCash", "NumberPaymentsCash"),
        }
        # Inicializar acumuladores
        acumulados_totales = {v[0]: 0 for v in configuracion_cobros.values()}
        acumulados_conteos = {v[1]: 0 for v in configuracion_cobros.values()}
        # Contadores por tipo de item
        conteo_items = {
            "NumberOrders": 0,
            "NumberDocuments": 0,
        }
        # Acumula el total de los cobros
        total_balance = 0
        total_orders = 0
        total_documents = 0
        total_pendientes = 0
        tipos_cobro = [1, 2, 3, 4, 99, 28]
        cobros_agrupados = {tipo: [] for tipo in tipos_cobro}

        for elemento in elementos_liquidacion:
            elemento['StatusID'] = 1 if elemento['StatusID'] == 5 else elemento['StatusID']
            status = elemento['StatusID']

            monto = elemento['Monto']
            metodo_pago = int(elemento.get('PaymentMethodID', 1))
            tipo_item = elemento['ItemTypeID']
            # Acumuladores por método de pago

            if status in (0,2):



                if tipo_item == 0:
                    total_pendientes += 1
                else:
                    total_pendientes += elemento['Num']

            if metodo_pago in configuracion_cobros:
                col_total, col_conteo = configuracion_cobros[metodo_pago]
                acumulados_totales[col_total] += monto
                acumulados_conteos[col_conteo] += 1
                total_balance += monto

            # Contadores por tipo de ítem
            if tipo_item == 0:
                conteo_items["NumberOrders"] += 1
                total_orders += monto
            elif tipo_item == 1:
                conteo_items["NumberDocuments"] += elemento['Num']
                total_documents += monto

            cobros_agrupados[elemento['PaymentMethodID']].append({
                "cliente": elemento.get("Cliente", ""),
                "total": float(elemento.get("Total", 0)),
                "pagado": float(elemento.get("Pagado", 0)),
                "saldo": float(elemento.get("Balance", 0)),
                "colonia": elemento.get("Colonia", ""),
                "ruta": elemento.get("Ruta", ""),
                "fecha": str(elemento.get("FechaDocumento", "")),
                "salida": int(elemento.get("Salida", 0)),
                "folio": str(elemento.get("FolioItem", "")),
                "cobro": float(elemento.get("Monto", 0)),
                "forma_pago": formas_pago.get(elemento.get("PaymentMethodID",1), ''),
                "liquidation_item_id": int(elemento.get("LiquidationItemID", 0)),
                "status_id": int(elemento.get("StatusID", 0)),
            })

        # Obtener depósitos
        depositos = self.obtener_acumulado_depositos_liquidacion(liquidacion_id,)[0]
        

        # Obtener depósitos
        depositos_pendientes = self.obtener_acumulado_depositos_no_aceptados_liquidacion(liquidacion_id,)[0]

        # Obtener gastos
        gastos = self.obtener_acumulado_gastos_liquidacion(liquidacion_id,)[0]
        # Obtener documentos en cartera
        cartera =  self.obtener_acumulado_cartera_liquidacion(liquidacion_id,)[0]

        # Obtener documentos de contra recibos
        contra_recibos = self.obtener_acumulado_contra_recibos_liquidacion(liquidacion_id,)[0]

        pedidos_del_dia = self.obtener_acumulado_pedidos_del_dia(liquidation_id=liquidacion_id, user_id=user_id)

        # Consolidar todos los datos
        valores_actualizar = {
            **acumulados_totales,
            **acumulados_conteos,
            **conteo_items,
            "TotalDeposits": depositos["Total"],
            "NumberDeposits": depositos["Numero"],
            "TotalOtherExpenses": gastos["Total"],
            "NumberOtherExpenses": gastos["Numero"],
            "TotalOrders": total_orders,
            "TotalDocuments": total_documents,
            "NumberDocumentsAccountsReceivable": cartera["Numero"],
            "TotalAccountsReceivable": cartera["Total"],
            "TotalAmountContraReceipts": contra_recibos["Total"],
            "NumberContraReceiptDocuments": contra_recibos["Numero"],
        }

        # Calcular totales de liquidacion
        deducibles = ['TotalCheck', 'TotalTransfer', 'TotalOtherExpenses', 'TotalCreditCard', 'TotalDebitCard',
                    'TotalDeposits']

        total_deducible = sum(float(valores_actualizar.get(deducible, 0)) for deducible in deducibles)
        deposito_final = float(total_balance) - float(total_deducible)
        morralla, deposito_final = _calcular_morralla(deposito_final)

        # valores de entrega de liquidacion
        valores_actualizar['FinalDeposit'] = deposito_final
        valores_actualizar['TotalDifference'] = morralla

        # Actualizar solo si hay algo que cambiar
        set_clause = ", ".join(f"{col} = ?" for col in valores_actualizar)
        valores = list(valores_actualizar.values()) + [liquidacion_id]


        if any(valores_actualizar.values()):
            self.command(
                f"UPDATE LiquidationOrdersCayal SET {set_clause} WHERE LiquidationID = ?",
                valores
            )

        valores_actualizar.update({
            "VendorName": usuario,
            "VendorUserID": user_id,
            "Status": liquidation_status_id,
            "Folio": folio,
            "LiquidationID": liquidacion_id,
            "TotalPendientes": total_pendientes,
            "PendientesDeposito": depositos_pendientes['Numero'],
            "MontoPendientesDeposito": depositos_pendientes['Total'],
            "PedidosDelDia": pedidos_del_dia['Numero'],
            "MontoPedidosDelDia": pedidos_del_dia['Total']

        })

        return {
            "valores_actualizar": valores_actualizar,
            "cobros_por_tipo": cobros_agrupados
        }
    
    def obtener_acumulado_gastos_liquidacion(self, liquidation_id):
        return self.fetchall("""
            SELECT
                COALESCE(SUM(CAST(Amount AS DECIMAL(18,2))), 0) AS Total,
                COUNT(*) AS Numero
            FROM LiquidationOrderExpenses
            WHERE LiquidationID = ? AND DeletedOn IS NULL
        """,(liquidation_id,))
    
    def obtener_acumulado_depositos_no_aceptados_liquidacion(self, liquidation_id):
        return self.fetchall("""
                SELECT
                    COALESCE(SUM(CAST(Total AS DECIMAL(18,2))), 0) AS Total,
                    COUNT(*) AS Numero
                FROM zvwDepositosDiariosCayalNoAceptados
                WHERE LiquidationID = ? AND StatusAceptado = 0
            """,(liquidation_id,))

    def obtener_acumulado_depositos_liquidacion(self, liquidation_id):
            return self.fetchall("""
                DECLARE @LiquidationID INT = ?
            
            SELECT
            SUM(Total) AS Total,
            SUM(Numero) AS Numero
            FROM (
            SELECT
                COALESCE(SUM(CAST(Total AS DECIMAL(18,2))), 0) AS Total,
                COUNT(*) AS Numero
            FROM zvwDepositosDiariosCayal
            WHERE LiquidationID = @LiquidationID
            
            UNION ALL
            
            SELECT
                COALESCE(SUM(CAST(Total AS DECIMAL(18,2))), 0),
                COUNT(*)
            FROM zvwDepositosDiariosCayalNoAceptados
            WHERE LiquidationID = @LiquidationID AND DepositoFinal = 1
            ) AS resumen;
            """, (liquidation_id,))

    def actualizar_direcciones_panel_direcciones(self, direcciones, business_entity_id, user_id):
            
        for direccion in direcciones:

            accion = direccion.get('Accion', 'ninguna')
            
            if accion == 'ninguna':
                continue
            
            if accion == 'editar':
                self.actualizar_direcciones_cliente(direccion,
                                                    business_entity_id,
                                                    user_id,
                                                    'editar')
            if accion == 'agregar':
                self.actualizar_direcciones_cliente(direccion,
                                                    business_entity_id,
                                                    user_id)
            if accion == 'borrar':
                self.borrar_direccion(direccion['AddressDetailID'], user_id)

        return self.fetchone(
            'SELECT COUNT(AddressID) from orgAddress WHERE BusinessEntityID = ? AND DeletedOn IS NULL',
        (business_entity_id,))
    
    def obtener_valores_de_puntualidad_pedidos_cayal(self, estacion):
        if estacion == 'produccion':
            sql = """
            SELECT 
                (SELECT SUM(ParameterValue) 
                FROM OrdersConfigurationCayal 
                WHERE ID IN (4, 5, 6, 7, 8)) AS EnTiempo,
                (SELECT SUM(ParameterValue) 
                FROM OrdersConfigurationCayal 
                WHERE ID IN (5, 6, 7, 8)) AS ATiempo
                """
        if estacion == 'logistica':
            sql = """
            SELECT 
                (SELECT SUM(ParameterValue) 
                FROM OrdersConfigurationCayal 
                WHERE ID IN (6, 7, 8)) AS EnTiempo,
                (SELECT SUM(ParameterValue) 
                FROM OrdersConfigurationCayal 
                WHERE ID IN (7, 8)) AS ATiempo
                """
            
        if estacion == 'timbrado':
            sql =  """
                    SELECT 
                    (SELECT SUM(ParameterValue) 
                    FROM OrdersConfigurationCayal 
                    WHERE ID IN (3,4, 5, 6, 7, 8)) AS EnTiempo,
                    (SELECT SUM(ParameterValue) 
                    FROM OrdersConfigurationCayal 
                    WHERE ID IN (4,5, 6, 7, 8)) AS ATiempo
                """

        return self.fetchall(sql)

    def buscar_pedidos_cliente_sin_fecha_panel_pedidos(self, criteria):
        
        return self.fetchall("""
            DECLARE @Valor NVARCHAR(255) = ?
            SELECT         
                    
                    ISNULL(P.FolioPrefix, '') + ISNULL(P.Folio, '') AS FolioPedido, 
                    ISNULL(P2.FolioPrefix, '') + ISNULL(P2.Folio, '') AS Relacionado, 
                    ISNULL(D.FolioPrefix, '') + ISNULL(D.Folio, '') AS FolioFactura, 
                    E.OfficialName AS Cliente, 
                    FORMAT(P.CreatedOn, 'dd-MM-yy') AS FechaCaptura, 
                    dbo.FORMAT(P.CreatedOn, N'HH:mm') AS HoraCaptura, 
                    UC.UserName AS CapturadoPor, 
                    FORMAT(P.DeliveryPromise, 'dd-MM-yy')  AS FechaEntrega,                        
                    H.Value AS HoraEntrega, 
                    ad.AddressName AS Direccion, 
                    H.ScheduleID AS HoraID, 
                    P.WayToPayID, 
                    TFP.PaymentTermName AS FormaPago, 
                    S.TypeStatusName AS Status, 
                    SUBSTRING(Z.ZoneName, 1, 3) AS Ruta, 
                    P.OrderTypeID, 
                    TDP.Value AS Tipo, 
                    P.OrderDeliveryTypeID, 
                    TDE.DeliveryTypesName AS TipoEntrega, 
                    P.OrderTypeOriginID, 
                    TDO.Value AS OrigenPedido, 
                    P.ProductionTypeID, 
                    TS.Value AS TipoProduccion, 
                    P.PriorityID, 
                        CASE 
                        WHEN P.StorePrintedOn IS NOT NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NULL THEN 'M' 
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NOT NULL AND P.WarehousePrintedOn IS NULL THEN 'P' 
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NOT NULL THEN 'A' 
                        ELSE COALESCE (CASE WHEN P.StorePrintedOn IS NOT NULL THEN 'M' ELSE NULL END, '') + 
                            COALESCE (CASE WHEN P.ProductionPrintedOn IS NOT NULL THEN 'P' ELSE NULL END, '') + 
                            COALESCE (CASE WHEN P.WarehousePrintedOn IS NOT NULL THEN 'A' ELSE NULL END, '') 
                    END AS PrintedStatus, 
                    TDR.Value AS Prioridad, 
                    P.DocumentTypeID, 
                    CASE 
                        WHEN P.DocumentTypeID = 1 THEN 'Remisión' 
                        ELSE 'Factura' 
                    END AS TipoDocto, 
                    P.NumberAdditionalOrders AS Adicionales, 
                    P.PaymentConfirmedID, 
                    TCPO.Value AS StatusPago, 
                    P.SubTotal, 
                    P.TotalTax AS Impuestos, 
                    CASE 
                        WHEN P.CancelledOn IS NULL THEN 0 
                        ELSE 1 
                    END AS Cancelado, 
                    FORMAT(P.Total, 'C', 'es-MX') Total,
                    FORMAT(ISNULL(P.FinalTotal,0), 'C', 'es-MX') TotalFactura,                                            
                    P.WithMessage AS Mensajes, 
                    S.TypeStatusID, 
                    CASE 
                        WHEN CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME) < GETDATE() THEN 0 
                        WHEN CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME) > GETDATE() 
                            AND DATEDIFF(MINUTE, GETDATE(), CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME)) < 90 THEN 1 
                        WHEN CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME) > GETDATE() 
                            AND DATEDIFF(MINUTE, GETDATE(), CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME)) >= 90 THEN 2 
                        ELSE 2 
                    END AS StatusScheduleID, 
                    
                    P.CommentsOrder AS Comentarios,
                    P.OrderDocumentID,
                    P.BusinessEntityID,
                    P.DepotID,
                    P.AddressDetailID,
                    UC.UserID CaptureBy
            FROM            dbo.docDocumentOrderCayal AS P INNER JOIN
                                    dbo.orgBusinessEntity AS E ON P.BusinessEntityID = E.BusinessEntityID INNER JOIN
                                    dbo.engUser AS UC ON P.CreatedBy = UC.UserID LEFT OUTER JOIN
                                    dbo.orgAddressDetail AS ADT ON P.AddressDetailID = ADT.AddressDetailID LEFT OUTER JOIN
                                    dbo.orgAddress AS ad ON ADT.AddressDetailID = ad.AddressDetailID LEFT OUTER JOIN
                                    dbo.OrderSchedulesCayal AS H ON P.ScheduleID = H.ScheduleID LEFT OUTER JOIN
                                    dbo.OrderTypesCayal AS TDP ON P.OrderTypeID = TDP.ID LEFT OUTER JOIN
                                    dbo.OrdersDeliveryTypesCayal AS TDE ON P.OrderDeliveryTypeID = TDE.DeliveryTypesID LEFT OUTER JOIN
                                    dbo.OrderTypesOriginsCayal AS TDO ON P.OrderTypeOriginID = TDO.ID LEFT OUTER JOIN
                                    dbo.OrdersProductionTypesCayal AS TS ON P.ProductionTypeID = TS.ProductionTypesID LEFT OUTER JOIN
                                    dbo.OrderTypesPriorityCayal AS TDR ON P.PriorityID = TDR.ID LEFT OUTER JOIN
                                    dbo.OrderPaymentConfirmedOptions AS TCPO ON P.PaymentConfirmedID = TCPO.ID  LEFT OUTER JOIN
                                    dbo.OrdersPaymentTermCayal AS TFP ON P.WayToPayID = TFP.PaymentTermID INNER JOIN
                                    dbo.OrderStatusTypesCayal AS S ON P.StatusID = S.TypeStatusID INNER JOIN
                                    dbo.orgZone AS Z ON P.ZoneID = Z.ZoneID LEFT OUTER JOIN
                                    dbo.docDocumentOrderCayal AS P2 ON P.RelatedOrderID = P2.OrderDocumentID LEFT OUTER JOIN
                                    dbo.docDocument AS D ON P.DocumentID = D.DocumentID
            WHERE E.OfficialName LIKE '%'+@Valor+'%' AND E.DeletedOn IS NULL AND E.BusinessEntityID NOT IN(1,8179,9277)
                        
            ORDER BY P.DeliveryPromise
        """,(criteria,))


    def pedidos_sin_procesar(self, panel):
        if panel == 'pedidos':
            return self.fetchall(""" 
            SELECT         
                    
                    ISNULL(P.FolioPrefix, '') + ISNULL(P.Folio, '') AS FolioPedido, 
                    ISNULL(P2.FolioPrefix, '') + ISNULL(P2.Folio, '') AS Relacionado, 
                    ISNULL(D.FolioPrefix, '') + ISNULL(D.Folio, '') AS FolioFactura, 
                    E.OfficialName AS Cliente, 
                    FORMAT(P.CreatedOn, 'dd-MM-yy') AS FechaCaptura, 
                    dbo.FORMAT(P.CreatedOn, N'HH:mm') AS HoraCaptura, 
                    UC.UserName AS CapturadoPor, 
                    FORMAT(P.DeliveryPromise, 'dd-MM-yy')  AS FechaEntrega,                        
                    H.Value AS HoraEntrega, 
                    ad.AddressName AS Direccion, 
                    H.ScheduleID AS HoraID, 
                    P.WayToPayID, 
                    TFP.PaymentTermName AS FormaPago, 
                    S.TypeStatusName AS Status, 
                    SUBSTRING(Z.ZoneName, 1, 3) AS Ruta, 
                    P.OrderTypeID, 
                    TDP.Value AS Tipo, 
                    P.OrderDeliveryTypeID, 
                    TDE.DeliveryTypesName AS TipoEntrega, 
                    P.OrderTypeOriginID, 
                    TDO.Value AS OrigenPedido, 
                    P.ProductionTypeID, 
                    TS.Value AS TipoProduccion, 
                    P.PriorityID, 
                        CASE 
                        WHEN P.StorePrintedOn IS NOT NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NULL THEN 'M' 
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NOT NULL AND P.WarehousePrintedOn IS NULL THEN 'P' 
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NOT NULL THEN 'A' 
                        ELSE COALESCE (CASE WHEN P.StorePrintedOn IS NOT NULL THEN 'M' ELSE NULL END, '') + 
                            COALESCE (CASE WHEN P.ProductionPrintedOn IS NOT NULL THEN 'P' ELSE NULL END, '') + 
                            COALESCE (CASE WHEN P.WarehousePrintedOn IS NOT NULL THEN 'A' ELSE NULL END, '') 
                    END AS PrintedStatus, 
                    TDR.Value AS Prioridad, 
                    P.DocumentTypeID, 
                    CASE 
                        WHEN P.DocumentTypeID = 1 THEN 'Remisión' 
                        ELSE 'Factura' 
                    END AS TipoDocto, 
                    P.NumberAdditionalOrders AS Adicionales, 
                    P.PaymentConfirmedID, 
                    TCPO.Value AS StatusPago, 
                    P.SubTotal, 
                    P.TotalTax AS Impuestos, 
                    CASE 
                        WHEN P.CancelledOn IS NULL THEN 0 
                        ELSE 1 
                    END AS Cancelado, 
                    FORMAT(P.Total, 'C', 'es-MX') Total,
                    FORMAT(ISNULL(P.FinalTotal,0), 'C', 'es-MX') TotalFactura,                                            
                    P.WithMessage AS Mensajes, 
                    S.TypeStatusID, 
                    CASE 
                        WHEN CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME) < GETDATE() THEN 0 
                        WHEN CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME) > GETDATE() 
                            AND DATEDIFF(MINUTE, GETDATE(), CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME)) < 90 THEN 1 
                        WHEN CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME) > GETDATE() 
                            AND DATEDIFF(MINUTE, GETDATE(), CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME)) >= 90 THEN 2 
                        ELSE 2 
                    END AS StatusScheduleID, 
                    
                    P.CommentsOrder AS Comentarios,
                    P.OrderDocumentID,
                    P.BusinessEntityID,
                    P.DepotID,
                    P.AddressDetailID,
                    UC.UserID CaptureBy
            FROM            dbo.docDocumentOrderCayal AS P INNER JOIN
                                    dbo.orgBusinessEntity AS E ON P.BusinessEntityID = E.BusinessEntityID INNER JOIN
                                    dbo.engUser AS UC ON P.CreatedBy = UC.UserID LEFT OUTER JOIN
                                    dbo.orgAddressDetail AS ADT ON P.AddressDetailID = ADT.AddressDetailID LEFT OUTER JOIN
                                    dbo.orgAddress AS ad ON ADT.AddressDetailID = ad.AddressDetailID LEFT OUTER JOIN
                                    dbo.OrderSchedulesCayal AS H ON P.ScheduleID = H.ScheduleID LEFT OUTER JOIN
                                    dbo.OrderTypesCayal AS TDP ON P.OrderTypeID = TDP.ID LEFT OUTER JOIN
                                    dbo.OrdersDeliveryTypesCayal AS TDE ON P.OrderDeliveryTypeID = TDE.DeliveryTypesID LEFT OUTER JOIN
                                    dbo.OrderTypesOriginsCayal AS TDO ON P.OrderTypeOriginID = TDO.ID LEFT OUTER JOIN
                                    dbo.OrdersProductionTypesCayal AS TS ON P.ProductionTypeID = TS.ProductionTypesID LEFT OUTER JOIN
                                    dbo.OrderTypesPriorityCayal AS TDR ON P.PriorityID = TDR.ID LEFT OUTER JOIN
                                    dbo.OrderPaymentConfirmedOptions AS TCPO ON P.PaymentConfirmedID = TCPO.ID  LEFT OUTER JOIN
                                    dbo.OrdersPaymentTermCayal AS TFP ON P.WayToPayID = TFP.PaymentTermID INNER JOIN
                                    dbo.OrderStatusTypesCayal AS S ON P.StatusID = S.TypeStatusID INNER JOIN
                                    dbo.orgZone AS Z ON P.ZoneID = Z.ZoneID LEFT OUTER JOIN
                                    dbo.docDocumentOrderCayal AS P2 ON P.RelatedOrderID = P2.OrderDocumentID LEFT OUTER JOIN
                                    dbo.docDocument AS D ON P.DocumentID = D.DocumentID
            WHERE  p.CancelledOn IS NULL 
                    AND p.DeliveryPromise < cast(getdate()+1 AS date)
                    AND p.OrderTypeID = 1 
                    AND p.DocumentID = 0
                        
            ORDER BY H.Value
        """,())

        if panel == 'produccion':
            return self.fetchall("""
                                    SELECT       
                    ISNULL(P.FolioPrefix, '') + ISNULL(P.Folio, '') AS FolioPedido,            
                    ISNULL(P2.FolioPrefix, '') + ISNULL(P2.Folio, '') AS Relacionado,          
                    TDP.Value AS Tipo,                                                         
                    FORMAT(P.CreatedOn, 'dd-MM-yy') AS FechaCaptura,             
                    dbo.FORMAT(P.CreatedOn, N'HH:mm') AS HoraCaptura, 
                    FORMAT(P.DeliveryPromise, 'dd-MM-yy')  AS FechaEntrega,                        
                    H.Value AS HoraEntrega,                                                    
                    E.OfficialName AS Cliente,                                                 
                    SUBSTRING(Z.ZoneName, 1, 3) AS Ruta,                                       
                    FORMAT(P.Total, 'C', 'es-MX') Total,                                               
                    UC.UserName AS CapturadoPor,                                               
                    TDR.Value AS Prioridad,                                                    
                    TDE.DeliveryTypesName AS TipoEntrega,
                    CASE
                        WHEN P.StorePrintedOn IS NOT NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NULL THEN 'M'
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NOT NULL AND P.WarehousePrintedOn IS NULL THEN 'P'
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NOT NULL THEN 'A'
                        ELSE
                            COALESCE(
                                CASE WHEN P.StorePrintedOn IS NOT NULL THEN 'M' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.ProductionPrintedOn IS NOT NULL THEN 'P' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.WarehousePrintedOn IS NOT NULL THEN 'A' ELSE NULL END, ''
                            )
                    END AS  PrintedStatus,                                       
                    TS.Value AS TipoProduccion,         
                    CASE
                        WHEN P.StoreAssignedDate IS NOT NULL AND P.AssignedUserProductionDate IS NULL AND P.WarehouseAssignedDate IS NULL THEN 'M'
                        WHEN P.StoreAssignedDate IS NULL AND P.AssignedUserProductionDate IS NOT NULL AND P.WarehouseAssignedDate IS NULL THEN 'P'
                        WHEN P.StoreAssignedDate IS NULL AND P.AssignedUserProductionDate IS NULL AND P.WarehouseAssignedDate IS NOT NULL THEN 'A'
                        ELSE
                            COALESCE(
                                CASE WHEN P.StoreAssignedDate IS NOT NULL THEN 'M' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.AssignedUserProductionDate IS NOT NULL THEN 'P' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.WarehouseAssignedDate IS NOT NULL THEN 'A' ELSE NULL END, ''
                            )
                    END AS AssignedArea,

                    CASE
                        WHEN P.FinishedPreparingStore IS NOT NULL AND P.FinishedPreparingProduction IS NULL AND P.FinishedPreparingWarehouse IS NULL THEN 'M'
                        WHEN P.FinishedPreparingStore IS NULL AND P.FinishedPreparingProduction IS NOT NULL AND P.FinishedPreparingWarehouse IS NULL THEN 'P'
                        WHEN P.FinishedPreparingStore IS NULL AND P.FinishedPreparingProduction IS NULL AND P.FinishedPreparingWarehouse IS NOT NULL THEN 'A'
                        ELSE
                            COALESCE(
                                CASE WHEN P.FinishedPreparingStore IS NOT NULL THEN 'M' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.FinishedPreparingProduction IS NOT NULL THEN 'P' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.FinishedPreparingWarehouse IS NOT NULL THEN 'A' ELSE NULL END, ''
                            )
                    END AS  FinalizationTypeOrderFulfillment, 
                    
                    
                    
                    P.OrderDocumentID,                                                         
                    P.CommentsOrder AS Comentarios,                                            
                    H.ScheduleID,                                                              
                    P.PriorityID,                                                              
                    TS.ProductionTypesID,                                                      
                    CASE WHEN P.CancelledOn IS NOT NULL THEN 1 ELSE 0 END Cancelled, 
                    C.CustomerTypeID,
                    P.StatusID,
                    P.OrderDeliveryTypeID
                    
                FROM    
                    dbo.docDocumentOrderCayal AS P INNER JOIN
                    dbo.orgBusinessEntity AS E ON P.BusinessEntityID = E.BusinessEntityID INNER JOIN
                    dbo.engUser AS UC ON P.CreatedBy = UC.UserID INNER JOIN
                    dbo.OrderSchedulesCayal AS H ON P.ScheduleID = H.ScheduleID INNER JOIN
                    dbo.OrderTypesCayal AS TDP ON P.OrderTypeID = TDP.ID INNER JOIN
                    dbo.OrdersDeliveryTypesCayal AS TDE ON P.OrderDeliveryTypeID = TDE.DeliveryTypesID INNER JOIN
                    dbo.OrderTypesOriginsCayal AS TDO ON P.OrderTypeOriginID = TDO.ID INNER JOIN
                    dbo.OrdersProductionTypesCayal AS TS ON P.ProductionTypeID = TS.ProductionTypesID INNER JOIN
                    dbo.OrderTypesPriorityCayal AS TDR ON P.PriorityID = TDR.ID INNER JOIN
                    dbo.OrderPaymentConfirmedOptions AS TCPO ON P.PaymentConfirmedID = TCPO.ID  LEFT OUTER JOIN
                    dbo.OrdersPaymentTermCayal AS TFP ON P.WayToPayID = TFP.PaymentTermID  LEFT OUTER JOIN
                    dbo.OrderStatusTypesCayal AS S ON P.StatusID = S.TypeStatusID LEFT OUTER JOIN
                    dbo.orgZone AS Z ON P.ZoneID = Z.ZoneID LEFT OUTER JOIN
                    dbo.docDocumentOrderCayal AS P2 ON P.OrderDocumentID = P2.RelatedOrderID INNER JOIN
                    dbo.orgCustomer C ON P.BusinessEntityID = C.BusinessEntityID
                
                WHERE  p.CancelledOn IS NULL 
                        AND P.StatusID in (2, 10, 16, 17, 18)
                         AND p.DeliveryPromise < cast(getdate()+1 AS date)
            ORDER BY H.Value

            """,())

        if panel == 'logistica':
            return self.fetchall("""
                    SELECT       
                    ISNULL(P.FolioPrefix, '') + ISNULL(P.Folio, '') AS FolioPedido,            
                    ISNULL(P2.FolioPrefix, '') + ISNULL(P2.Folio, '') AS Relacionado,          
                    TDP.Value AS Tipo,                                                         
                    LTRIM(dbo.FORMAT(P.CreatedOn, N'YYYY-MM-DD')) AS FechaCaptura,             
                    dbo.FORMAT(P.CreatedOn, N'HH:mm') AS HoraCaptura,                          
                    LTRIM(dbo.FORMAT(P.DeliveryPromise, N'YYYY-MM-DD')) AS FechaEntrega,       
                    H.Value AS HoraEntrega,                                                    
                    E.OfficialName AS Cliente,                                                 
                    SUBSTRING(Z.ZoneName, 1, 3) AS Ruta,                                       
                    ad.AddressName AS Direccion,
                    ADT.City AS Colonia,                                             
                    UC.UserName AS CapturadoPor,                                               
                    TDR.Value AS Prioridad,                                                    
                    TDE.DeliveryTypesName AS TipoEntrega,                                      
                    ISNULL(UA.UserName,'') AssignedDeliveryUser,
                    ISNULL(dbo.FORMAT(P.Assigned, N'HH:mm'),'') AS HoraAsignado,                          
                    ISNULL(dbo.FORMAT(P.OutputToDelivery, N'HH:mm'),'') AS HoraReparto,  
                    P.OrderDocumentID,                                                         
                    P.CommentsOrder AS Comentarios,                                            
                    P.Total,                                                                   
                    P.AssignedDeliveryUser AS AssignedDeliveryUserID,                                                
                    H.ScheduleID,                                                              
                    P.PriorityID,                                                                                                                 
                    CASE WHEN P.CancelledOn IS NOT NULL THEN 1 ELSE 0 END Cancelled            
                    
                FROM    
                    dbo.docDocumentOrderCayal AS P INNER JOIN
                    dbo.orgBusinessEntity AS E ON P.BusinessEntityID = E.BusinessEntityID INNER JOIN
                    dbo.engUser AS UC ON P.CreatedBy = UC.UserID INNER JOIN
                    dbo.orgAddressDetail AS ADT ON P.AddressDetailID = ADT.AddressDetailID INNER JOIN
                    dbo.orgAddress AS ad ON ADT.AddressDetailID = ad.AddressDetailID INNER JOIN
                    dbo.OrderSchedulesCayal AS H ON P.ScheduleID = H.ScheduleID INNER JOIN
                    dbo.OrderTypesCayal AS TDP ON P.OrderTypeID = TDP.ID INNER JOIN
                    dbo.OrdersDeliveryTypesCayal AS TDE ON P.OrderDeliveryTypeID = TDE.DeliveryTypesID INNER JOIN
                    dbo.OrderTypesOriginsCayal AS TDO ON P.OrderTypeOriginID = TDO.ID INNER JOIN
                    dbo.OrdersProductionTypesCayal AS TS ON P.ProductionTypeID = TS.ProductionTypesID INNER JOIN
                    dbo.OrderTypesPriorityCayal AS TDR ON P.PriorityID = TDR.ID INNER JOIN
                    dbo.OrderPaymentConfirmedOptions AS TCPO ON P.PaymentConfirmedID = TCPO.ID INNER JOIN
                    dbo.OrdersPaymentTermCayal AS TFP ON P.WayToPayID = TFP.PaymentTermID INNER JOIN
                    dbo.OrderStatusTypesCayal AS S ON P.StatusID = S.TypeStatusID INNER JOIN
                    dbo.orgZone AS Z ON P.ZoneID = Z.ZoneID LEFT OUTER JOIN
                    dbo.docDocumentOrderCayal AS P2 ON P.OrderDocumentID = P2.RelatedOrderID LEFT OUTER JOIN
                    dbo.engUser AS UA ON P.AssignedDeliveryUser = UA.UserID 
                WHERE CAST(P.DeliveryPromise as date) = CAST( ? as date) AND P.StatusID IN (5, 6 , 7, 8, 9)
                ORDER BY H.ScheduleID, TDR.Value
                """)

    def buscar_pedidos_panel_captura_cayal(self, fecha_entrega):
        return self.fetchall(""" 
            DECLARE @DeliveryPromise DATETIME2 = ?
            SELECT         
                    
                    ISNULL(P.FolioPrefix, '') + ISNULL(P.Folio, '') AS FolioPedido, 
                    ISNULL(P2.FolioPrefix, '') + ISNULL(P2.Folio, '') AS Relacionado, 
                    ISNULL(D.FolioPrefix, '') + ISNULL(D.Folio, '') AS FolioFactura, 
                    E.OfficialName AS Cliente, 
                    FORMAT(P.CreatedOn, 'dd-MM-yy') AS FechaCaptura, 
                    dbo.FORMAT(P.CreatedOn, N'HH:mm') AS HoraCaptura, 
                    UC.UserName AS CapturadoPor, 
                    FORMAT(P.DeliveryPromise, 'dd-MM-yy')  AS FechaEntrega,                        
                    H.Value AS HoraEntrega, 
                    CASE WHEN P.DepotID != 0  THEN AL.DepotName ELSE ad.AddressName END AS Direccion, 
                    H.ScheduleID AS HoraID, 
                    P.WayToPayID, 
                    TFP.PaymentTermName AS FormaPago, 
                    S.TypeStatusName AS Status, 
                    SUBSTRING(Z.ZoneName, 1, 3) AS Ruta, 
                    P.OrderTypeID, 
                    TDP.Value AS Tipo, 
                    P.OrderDeliveryTypeID, 
                    TDE.DeliveryTypesName AS TipoEntrega, 
                    P.OrderTypeOriginID, 
                    TDO.Value AS OrigenPedido, 
                    P.ProductionTypeID, 
                    TS.Value AS TipoProduccion, 
                    P.PriorityID, 
                        CASE 
                        WHEN P.StorePrintedOn IS NOT NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NULL THEN 'M' 
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NOT NULL AND P.WarehousePrintedOn IS NULL THEN 'P' 
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NOT NULL THEN 'A' 
                        ELSE COALESCE (CASE WHEN P.StorePrintedOn IS NOT NULL THEN 'M' ELSE NULL END, '') + 
                            COALESCE (CASE WHEN P.ProductionPrintedOn IS NOT NULL THEN 'P' ELSE NULL END, '') + 
                            COALESCE (CASE WHEN P.WarehousePrintedOn IS NOT NULL THEN 'A' ELSE NULL END, '') 
                    END AS PrintedStatus, 
                    TDR.Value AS Prioridad, 
                    P.DocumentTypeID, 
                    CASE 
                        WHEN P.DocumentTypeID = 1 THEN 'Remisión' 
                        ELSE 'Factura' 
                    END AS TipoDocto, 
                    P.NumberAdditionalOrders AS Adicionales, 
                    P.PaymentConfirmedID, 
                    TCPO.Value AS StatusPago, 
                    P.SubTotal, 
                    P.TotalTax AS Impuestos, 
                    CASE 
                        WHEN P.CancelledOn IS NULL THEN 0 
                        ELSE 1 
                    END AS Cancelado, 
                    FORMAT(P.Total, 'C', 'es-MX') Total,
                    FORMAT(ISNULL(P.FinalTotal,0), 'C', 'es-MX') TotalFactura,                                            
                    P.WithMessage AS Mensajes, 
                    S.TypeStatusID, 
                    CASE 
                        WHEN CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME) < GETDATE() THEN 0 
                        WHEN CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME) > GETDATE() 
                            AND DATEDIFF(MINUTE, GETDATE(), CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME)) < 90 THEN 1 
                        WHEN CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME) > GETDATE() 
                            AND DATEDIFF(MINUTE, GETDATE(), CAST(LTRIM(FORMAT(P.DeliveryPromise, 'yyyy-MM-dd')) + ' ' + H.Value AS DATETIME)) >= 90 THEN 2 
                        ELSE 2 
                    END AS StatusScheduleID, 
                    
                    P.CommentsOrder AS Comentarios,
                    P.OrderDocumentID,
                    P.BusinessEntityID,
                    P.DepotID,
                    P.AddressDetailID,
                    UC.UserID CaptureBy
            FROM            dbo.docDocumentOrderCayal AS P INNER JOIN
                                    dbo.orgBusinessEntity AS E ON P.BusinessEntityID = E.BusinessEntityID INNER JOIN
                                    dbo.engUser AS UC ON P.CreatedBy = UC.UserID LEFT OUTER JOIN
                                    dbo.orgAddressDetail AS ADT ON P.AddressDetailID = ADT.AddressDetailID LEFT OUTER JOIN
                                    dbo.orgAddress AS ad ON ADT.AddressDetailID = ad.AddressDetailID LEFT OUTER JOIN
                                    dbo.OrderSchedulesCayal AS H ON P.ScheduleID = H.ScheduleID LEFT OUTER JOIN
                                    dbo.OrderTypesCayal AS TDP ON P.OrderTypeID = TDP.ID LEFT OUTER JOIN
                                    dbo.OrdersDeliveryTypesCayal AS TDE ON P.OrderDeliveryTypeID = TDE.DeliveryTypesID LEFT OUTER JOIN
                                    dbo.OrderTypesOriginsCayal AS TDO ON P.OrderTypeOriginID = TDO.ID LEFT OUTER JOIN
                                    dbo.OrdersProductionTypesCayal AS TS ON P.ProductionTypeID = TS.ProductionTypesID LEFT OUTER JOIN
                                    dbo.OrderTypesPriorityCayal AS TDR ON P.PriorityID = TDR.ID LEFT OUTER JOIN
                                    dbo.OrderPaymentConfirmedOptions AS TCPO ON P.PaymentConfirmedID = TCPO.ID  LEFT OUTER JOIN
                                    dbo.OrdersPaymentTermCayal AS TFP ON P.WayToPayID = TFP.PaymentTermID INNER JOIN
                                    dbo.OrderStatusTypesCayal AS S ON P.StatusID = S.TypeStatusID INNER JOIN
                                    dbo.orgZone AS Z ON P.ZoneID = Z.ZoneID LEFT OUTER JOIN
                                    dbo.docDocumentOrderCayal AS P2 ON P.RelatedOrderID = P2.OrderDocumentID LEFT OUTER JOIN
                                    dbo.docDocument AS D ON P.DocumentID = D.DocumentID LEFT JOIN
                                    dbo.orgDepot AL ON P.DepotID = AL.DepotID
            WHERE P.DeliveryPromise = @DeliveryPromise OR (P.DeliveryPromise IS NULL AND CAST(P.CreatedON as date) = @DeliveryPromise)
            ORDER BY H.Value
        """, (fecha_entrega,))

    def buscar_pedidos_panel_logistica_cayal(self, fecha_entrega):
        return self.fetchall("""
            DECLARE @DeliveryTime DATETIME2 = CAST(? as date)
            
            SELECT               
                    ISNULL(P.FolioPrefix, '') + ISNULL(P.Folio, '') AS FolioPedido,            
                    ISNULL(P2.FolioPrefix, '') + ISNULL(P2.Folio, '') AS Relacionado,          
                    TDP.Value AS Tipo,                                                         
                    FORMAT(P.CreatedOn, 'dd-MM-yy') AS FechaCaptura, 
                    dbo.FORMAT(P.CreatedOn, N'HH:mm') AS HoraCaptura,  
                    UC.UserName AS CapturadoPor,                               
                    FORMAT(P.DeliveryPromise, 'dd-MM-yy')  AS FechaEntrega,       
                    H.Value AS HoraEntrega,                                                    
                    E.OfficialName AS Cliente,                                                 
                    SUBSTRING(Z.ZoneName, 1, 3) AS Ruta,                                       
                    ad.AddressName AS Direccion,
                    ADT.City AS Colonia,                                                                                                              
                    TFP.PaymentTermName AS FormaPago,                                                     
                    TDE.DeliveryTypesName AS TipoEntrega,                                      
                    ISNULL(UA.UserName,'') AssignedDeliveryUser,
                    ISNULL(dbo.FORMAT(P.Assigned, N'HH:mm'),'') AS HoraAsignado,                          
                    ISNULL(dbo.FORMAT(P.OutputToDelivery, N'HH:mm'),'') AS HoraReparto,  
                    P.OrderDocumentID,                                                         
                    P.CommentsOrder AS Comentarios,                                            
                    IOD.Total, 
                    IOD.Num Doctos,
                     S.TypeStatusName,        
                    IOD.TotalPaid,
                    S.TypeStatusName,
                    IOD.Balance,                                                             
                    P.AssignedDeliveryUser AS AssignedDeliveryUserID,                                                
                    H.ScheduleID,                                                              
                    P.PriorityID,                                                                                                                 
                    CASE WHEN P.CancelledOn IS NOT NULL THEN 1 ELSE 0 END Cancelled,            
                    P.OrderDeliveryTypeID,
                    P.StatusID,
                    Z.ZoneName NombreRuta,
                    P.BusinessEntityID,
                    TFP.PaymentTermID,
                    P.PaymentConfirmedID
                FROM    
                    dbo.docDocumentOrderCayal AS P INNER JOIN
                    dbo.orgBusinessEntity AS E ON P.BusinessEntityID = E.BusinessEntityID INNER JOIN
                    dbo.engUser AS UC ON P.CreatedBy = UC.UserID INNER JOIN
                    dbo.orgAddressDetail AS ADT ON P.AddressDetailID = ADT.AddressDetailID INNER JOIN
                    dbo.orgAddress AS ad ON ADT.AddressDetailID = ad.AddressDetailID INNER JOIN
                    dbo.OrderSchedulesCayal AS H ON P.ScheduleID = H.ScheduleID INNER JOIN
                    dbo.OrderTypesCayal AS TDP ON P.OrderTypeID = TDP.ID INNER JOIN
                    dbo.OrdersDeliveryTypesCayal AS TDE ON P.OrderDeliveryTypeID = TDE.DeliveryTypesID INNER JOIN
                    dbo.OrderTypesOriginsCayal AS TDO ON P.OrderTypeOriginID = TDO.ID INNER JOIN
                    dbo.OrdersProductionTypesCayal AS TS ON P.ProductionTypeID = TS.ProductionTypesID INNER JOIN
                    dbo.OrderTypesPriorityCayal AS TDR ON P.PriorityID = TDR.ID INNER JOIN
                    dbo.OrderPaymentConfirmedOptions AS TCPO ON P.PaymentConfirmedID = TCPO.ID INNER JOIN
                    dbo.OrdersPaymentTermCayal AS TFP ON P.WayToPayID = TFP.PaymentTermID INNER JOIN
                    dbo.OrderStatusTypesCayal AS S ON P.StatusID = S.TypeStatusID INNER JOIN
                    dbo.orgZone AS Z ON P.ZoneID = Z.ZoneID LEFT OUTER JOIN
                    dbo.docDocumentOrderCayal AS P2 ON P.OrderDocumentID = P2.RelatedOrderID LEFT OUTER JOIN
                    dbo.engUser AS UA ON P.AssignedDeliveryUser = UA.UserID INNER JOIN
                    (
                        SELECT 
                            D.OrderDocumentID,
                            FORMAT(SUM( D.Total ), 'C', 'es-MX') Total,
                            FORMAT(SUM( D.TotalPaid ), 'C', 'es-MX') TotalPaid,
                            FORMAT(SUM( D.Balance ), 'C', 'es-MX') Balance, 
                            COUNT(D.DocumentID) Num
                        FROM docDocument D 
                        WHERE D.CancelledOn IS NULL AND CAST(D.CreatedOn as date) = @DeliveryTime 
                        GROUP BY D.OrderDocumentID
                    ) IOD ON P.OrderDocumentID = IOD.OrderDocumentID
                WHERE  P.StatusID IN (4,13) AND P.DeliveryPromise = @DeliveryTime AND ISNULL(P2.StatusID,0) IN (0,4,13)
                
                ORDER BY H.Value, Z.ZoneName

            
            """,(fecha_entrega))

    def buscar_pedidos_panel_produccion_cayal(self, fecha_entrega, schedule_id):


        return self.fetchall("""
                SELECT       
                    ISNULL(P.FolioPrefix, '') + ISNULL(P.Folio, '') AS FolioPedido,            
                    ISNULL(P2.FolioPrefix, '') + ISNULL(P2.Folio, '') AS Relacionado,          
                    TDP.Value AS Tipo,                                                         
                    FORMAT(P.CreatedOn, 'dd-MM-yy') AS FechaCaptura,             
                    dbo.FORMAT(P.CreatedOn, N'HH:mm') AS HoraCaptura, 
                    FORMAT(P.DeliveryPromise, 'dd-MM-yy')  AS FechaEntrega,                        
                    H.Value AS HoraEntrega,                                                    
                    E.OfficialName AS Cliente,                                                 
                    SUBSTRING(Z.ZoneName, 1, 3) AS Ruta,                                       
                    FORMAT(P.Total, 'C', 'es-MX') Total,                                               
                    UC.UserName AS CapturadoPor,                                               
                    TDR.Value AS Prioridad,                                                    
                    TDE.DeliveryTypesName AS TipoEntrega,
                    CASE
                        WHEN P.StorePrintedOn IS NOT NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NULL THEN 'M'
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NOT NULL AND P.WarehousePrintedOn IS NULL THEN 'P'
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NOT NULL THEN 'A'
                        ELSE
                            COALESCE(
                                CASE WHEN P.StorePrintedOn IS NOT NULL THEN 'M' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.ProductionPrintedOn IS NOT NULL THEN 'P' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.WarehousePrintedOn IS NOT NULL THEN 'A' ELSE NULL END, ''
                            )
                    END AS  PrintedStatus,                                       
                    TS.Value AS TipoProduccion,         
                    CASE
                        WHEN P.StoreAssignedDate IS NOT NULL AND P.AssignedUserProductionDate IS NULL AND P.WarehouseAssignedDate IS NULL THEN 'M'
                        WHEN P.StoreAssignedDate IS NULL AND P.AssignedUserProductionDate IS NOT NULL AND P.WarehouseAssignedDate IS NULL THEN 'P'
                        WHEN P.StoreAssignedDate IS NULL AND P.AssignedUserProductionDate IS NULL AND P.WarehouseAssignedDate IS NOT NULL THEN 'A'
                        ELSE
                            COALESCE(
                                CASE WHEN P.StoreAssignedDate IS NOT NULL THEN 'M' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.AssignedUserProductionDate IS NOT NULL THEN 'P' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.WarehouseAssignedDate IS NOT NULL THEN 'A' ELSE NULL END, ''
                            )
                    END AS AssignedArea,

                    CASE
                        WHEN P.FinishedPreparingStore IS NOT NULL AND P.FinishedPreparingProduction IS NULL AND P.FinishedPreparingWarehouse IS NULL THEN 'M'
                        WHEN P.FinishedPreparingStore IS NULL AND P.FinishedPreparingProduction IS NOT NULL AND P.FinishedPreparingWarehouse IS NULL THEN 'P'
                        WHEN P.FinishedPreparingStore IS NULL AND P.FinishedPreparingProduction IS NULL AND P.FinishedPreparingWarehouse IS NOT NULL THEN 'A'
                        ELSE
                            COALESCE(
                                CASE WHEN P.FinishedPreparingStore IS NOT NULL THEN 'M' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.FinishedPreparingProduction IS NOT NULL THEN 'P' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.FinishedPreparingWarehouse IS NOT NULL THEN 'A' ELSE NULL END, ''
                            )
                    END AS  FinalizationTypeOrderFulfillment, 
                    
                    
                    
                    P.OrderDocumentID,                                                         
                    P.CommentsOrder AS Comentarios,                                            
                    H.ScheduleID,                                                              
                    P.PriorityID,                                                              
                    TS.ProductionTypesID,                                                      
                    CASE WHEN P.CancelledOn IS NOT NULL THEN 1 ELSE 0 END Cancelled, 
                    C.CustomerTypeID,
                    P.StatusID,
                    P.OrderDeliveryTypeID
                    
                FROM    
                    dbo.docDocumentOrderCayal AS P INNER JOIN
                    dbo.orgBusinessEntity AS E ON P.BusinessEntityID = E.BusinessEntityID INNER JOIN
                    dbo.engUser AS UC ON P.CreatedBy = UC.UserID INNER JOIN
                    dbo.OrderSchedulesCayal AS H ON P.ScheduleID = H.ScheduleID INNER JOIN
                    dbo.OrderTypesCayal AS TDP ON P.OrderTypeID = TDP.ID INNER JOIN
                    dbo.OrdersDeliveryTypesCayal AS TDE ON P.OrderDeliveryTypeID = TDE.DeliveryTypesID INNER JOIN
                    dbo.OrderTypesOriginsCayal AS TDO ON P.OrderTypeOriginID = TDO.ID INNER JOIN
                    dbo.OrdersProductionTypesCayal AS TS ON P.ProductionTypeID = TS.ProductionTypesID INNER JOIN
                    dbo.OrderTypesPriorityCayal AS TDR ON P.PriorityID = TDR.ID INNER JOIN
                    dbo.OrderPaymentConfirmedOptions AS TCPO ON P.PaymentConfirmedID = TCPO.ID  LEFT OUTER JOIN
                    dbo.OrdersPaymentTermCayal AS TFP ON P.WayToPayID = TFP.PaymentTermID  LEFT OUTER JOIN
                    dbo.OrderStatusTypesCayal AS S ON P.StatusID = S.TypeStatusID LEFT OUTER JOIN
                    dbo.orgZone AS Z ON P.ZoneID = Z.ZoneID LEFT OUTER JOIN
                    dbo.docDocumentOrderCayal AS P2 ON P.OrderDocumentID = P2.RelatedOrderID INNER JOIN
                    dbo.orgCustomer C ON P.BusinessEntityID = C.BusinessEntityID
                WHERE CAST(P.DeliveryPromise as date) = CAST( ? as date) AND P.StatusID in (2, 10, 16, 17, 18) AND H.ScheduleID = ? --Pedidos en proceso y surtido parcial
                --ORDER BY H.ScheduleID, TDR.Value
                """, (fecha_entrega, schedule_id))
    
    def buscar_partidas_pedidos_produccion_cayal(self, order_document_id, partidas_eliminadas = None, partidas_producidas = None):

        def buscar_partida_extra(partidas_extra, document_item_id):
            return [partida for partida in partidas_extra if partida['DocumentItemID'] == document_item_id]
        
        def buscar_status_partidas(partidas_respaldadas):
            # si la partida agregada tiene mas de un registro respaldado
            status_partidas = [reg['ItemProductionStatusModified'] for reg in partidas_respaldadas]
            # obten solo un registro por cada tipo de registro que exista en la tabla respaldo para ese item 
            return list(set(status_partidas))

            
        partidas = self.fetchall("""
                    DECLARE @OrderDocumentID INT = ?
                    SELECT * FROM [dbo].[zvwBuscarPartidasPedidoCayal-DocumentID](@OrderDocumentID)
                    """,(order_document_id))
    
        
        partidas_extra = self.fetchall("""
                    DECLARE @OrderDocumentID INT = ?
                    SELECT * FROM [dbo].[zvwBuscarPartidasPedidoCayalExtra-DocumentID](@OrderDocumentID)
                    """,(order_document_id))
        
        partidas_finalizadas = self.fetchall("""
                    DECLARE @OrderDocumentID INT = ?
                    SELECT * FROM [dbo].[zvwBuscarPartidasFinalizadasPedidoCayal-DocumentID](@OrderDocumentID)
                    """,(order_document_id))
        
        # las partidas agregadas en produccion tienen item_id = 0 y no se encuentran en las partidas previas del proceso por ello deben agregarse primero
        nuevas_partidas = [partida_finalizada for partida_finalizada in partidas_finalizadas if partida_finalizada['DocumentItemID'] == 0]
        
        for partida in partidas:
            document_item_id = partida['DocumentItemID']
            item_production_status_modified = partida['ItemProductionStatusModified']

            # si la partida ha finalizado su produccion solo estas deben recuperarse
            if item_production_status_modified == 4 and partidas_producidas:
                # busca la partida en las partidas finalizadas
                partida_finalizada = [partida_surtida for partida_surtida in partidas_finalizadas if partida_surtida['DocumentItemID'] == document_item_id][0]
                nuevas_partidas.append(partida_finalizada)
                continue
            
            # si no existe algun status para la partida no es necesario el procesamiento
            if item_production_status_modified == 0:
                nuevas_partidas.append(partida)
                continue

            # para el caso de las partidas agregadas
            if item_production_status_modified in (1,2):
                partidas_respaldadas = buscar_partida_extra(partidas_extra, document_item_id)

                # si solo fueron agregadas o editadas una vez
                if len(partidas_respaldadas) == 1:
                    nuevas_partidas.append(partida)
                    continue

                # en caso de que existan multiples ediciones de la partida agregada o editada
                status_partidas = buscar_status_partidas(partidas_respaldadas)

                # si la partida fue editada y agregada el status que tiene prioridad es agregada
                if 2 in status_partidas and item_production_status_modified == 1:
                    partida['ItemProductionStatusModified'] == 1

                nuevas_partidas.append(partida)
                continue
        
        # agrega las partidas eliminadas a las nuevas partidas
        if partidas_eliminadas:
            partidas_eliminadas = [partida for partida in partidas_extra if partida['ItemProductionStatusModified'] == 3]
            nuevas_partidas.extend(partidas_eliminadas)

        return nuevas_partidas
    
    def obtener_bitacora_pedido_cayal(self, order_document_id):
        self.fetchall("""
                    SELECT L.ChangeType, ISNULL(L.ChangeDetails,'') ChangeDetails, U.UserName
                    FROM CayalOrdersChangeLog L INNER JOIN
                        engUser U ON L.CreatedBy = U.UserID
                    WHERE OrderDocumentID = ?
                    """, (order_document_id,))
        
    def buscar_tipos_taras_pedidos_cayal(self):
        return self.fetchall('SELECT TaraTypeID, TaraType, Prefix FROM OrderTarasCayal', ())
    
    def marcar_documento_en_uso(self, document_id, user_id, pedido=False, hostname=None):
        if pedido:
            sql = """
            UPDATE docDocumentOrderCayal
            SET UserID = ?, HostName = ?
            WHERE OrderDocumentID = ?
            AND (UserID IS NULL OR UserID = 0 OR UserID = ?)
            """
            self.command(sql, (user_id, hostname, document_id, user_id))
            return  # ideal: regresar filas afectadas si tu wrapper lo soporta

        sql = """
        UPDATE docDocument
        SET UserID = ?
        WHERE DocumentID = ?
        AND (UserID IS NULL OR UserID = 0 OR UserID = ?)
        """
        self.command(sql, (user_id, document_id, user_id))


    def desmarcar_documento_en_uso(self, document_id, user_id, pedido=False):
        if pedido:
            sql = """
            UPDATE docDocumentOrderCayal
            SET UserID = NULL, HostName = NULL
            WHERE OrderDocumentID = ?
            AND UserID = ?
            """
            self.command(sql, (document_id, user_id))
            return

        sql = """
        UPDATE docDocument
        SET UserID = NULL
        WHERE DocumentID = ?
        AND UserID = ?
        """
        self.command(sql, (document_id, user_id))

    def obtener_status_bloqueo_pedido(self, order_document_id, user_id):
        consulta = self.fetchall(
            """
            SELECT
                ISNULL(d.UserID, 0) AS LockedUserID,
                u.UserName          AS LockedUserName,
                ISNULL(d.StatusID, 0) AS StatusID,
                st.TypeStatusName     AS StatusName,
                d.FinishedPreparingProduction,
                d.FinishedPreparingStore,
                d.FinishedPreparingWarehouse,

                CASE
                    WHEN d.FinishedPreparingProduction IS NOT NULL
                    OR d.FinishedPreparingStore      IS NOT NULL
                    OR d.FinishedPreparingWarehouse  IS NOT NULL
                    THEN 'Bloqueado'

                    WHEN ISNULL(d.StatusID, 0) >= 4
                    THEN 'Bloqueado'

                    WHEN d.CancelledOn IS NOT NULL
                    THEN 'Bloqueado'

                    WHEN ISNULL(d.UserID, 0) <> 0 AND ISNULL(d.UserID, 0) <> ?
                    THEN 'Bloqueado'

                    ELSE 'Desbloqueado'
                END AS [Status],

                CASE
                    WHEN ISNULL(d.UserID, 0) <> 0 AND ISNULL(d.UserID, 0) <> ?
                        THEN CONCAT('En uso por otro usuario: ', ISNULL(u.UserName,'(desconocido)'))

                    WHEN d.FinishedPreparingProduction IS NOT NULL
                        THEN 'Preparación de PRODUCCIÓN finalizada.'
                    WHEN d.FinishedPreparingStore IS NOT NULL
                        THEN 'Preparación de TIENDA finalizada.'
                    WHEN d.FinishedPreparingWarehouse IS NOT NULL
                        THEN 'Preparación de ALMACÉN finalizada.'

                    WHEN ISNULL(d.StatusID, 0) >= 4
                        THEN CONCAT('Bloqueado por Status: ', ISNULL(st.TypeStatusName,'(sin nombre)'))

                    WHEN ISNULL(d.UserID, 0) = ?
                        THEN 'En uso por ti (permitido).'

                    ELSE 'Sin motivo (cumple reglas de edición).'
                END AS MotivoBloqueo
            FROM docDocumentOrderCayal d
            LEFT JOIN engUser u ON d.UserID = u.UserID
            LEFT JOIN OrderStatusTypesCayal st ON d.StatusID = st.TypeStatusID
            WHERE d.OrderDocumentID = ?
            """,
            (user_id, user_id, user_id, order_document_id)
        )

        if not consulta:
            return 'Bloqueado', 'Pedido no encontrado', 0

        row = consulta[0]
        return row['Status'], row['MotivoBloqueo'], int(row.get('LockedUserID', 0) or 0)

    def intentar_marcar_en_uso_pedido_atomico(self, order_document_id, user_id):
        # Solo marca si NO está tomado por otro (UserID NULL/0) o si ya era mío (idempotente)
        # y además si tu regla de status/preparación lo permite (opcional reforzar aquí)
        self.command(
            """
            UPDATE d
            SET d.UserID = ?
            FROM docDocumentOrderCayal d
            WHERE d.OrderDocumentID = ?
            AND (
                    ISNULL(d.UserID, 0) = 0
                    OR ISNULL(d.UserID, 0) = ?
                )
            """,
            (user_id, order_document_id, user_id)
        )

        # Verificar si quedó marcado por mí
        row = self.fetchall(
            "SELECT ISNULL(UserID,0) AS UserID FROM docDocumentOrderCayal WHERE OrderDocumentID = ?",
            (order_document_id,)
        )
        if not row:
            return False

        return int(row[0].get('UserID', 0) or 0) == int(user_id)

    def esta_documento_en_uso(self, document_id, pedido=False):
        sql = """
                    SELECT U.UserName
                    FROM docDocument P INNER JOIN
                        engUser U ON P.UserID = U.UserID
                    WHERE P.DocumentID = ?
                """

        if pedido:
            sql = """
                    SELECT U.UserName
                    FROM docDocumentOrderCayal P INNER JOIN
                        engUser U ON P.UserID = U.UserID
                    WHERE P.OrderDocumentID = ?
                """

        return self.fetchone(sql, (document_id,))

    def buscar_business_entity_id_documento(self, document_id, module_id):
        sql = 'SELECT BusinessEntityID FROM docDocumet WHERE DocumentID = ?'

        if module_id == 1687:
            sql = 'SELECT BusinessEntityID FROM docDocumentOrderCayal WHERE OrderDocumentID = ?'

        return self.fetchone(sql, (document_id))

    def buscar_info_documento_pedido_cayal(self, order_document_id):
        return self.fetchall(
            'SELECT * FROM [dbo].[zvwBuscarInfoDocumentoCayal_OrderDocumentID](?)',
             (order_document_id,))
    
    def buscar_liquidacion_vendedor(self, vendor_user_id):
        return self.fetchone('SELECT LiquidationID FROM LiquidationOrdersCayal WHERE VendorUserID = ? AND Status = 0 AND CAST(GETDATE() as date) = CAST(CreatedOn as date)',(vendor_user_id,))

    def crear_liquidacion_vendedor(self, parametros):
        return self.command("""
                INSERT INTO [dbo].[LiquidationOrdersCayal] (
                    [VendorUserID],
                    [CreatedOn],
                    [CreatedBy],
                    [Status],
                    [TotalDeposits],
                    [TotalCreditCard],
                    [TotalDebitCard],
                    [TotalTransfer],
                    [TotalCheck],
                    [TotalCash],
                    [TotalOtherExpenses],
                    [TotalDifference],
                    [TotalLiquidated]
                ) 
                VALUES (
                        ?,           -- VendorUserID (int)
                        GETDATE(),   -- CreatedOn (datetime2)
                        ?,           -- CreatedBy (int)
                        0,           -- Status (smallint)
                        ?,           -- TotalDeposits (float)
                        ?,           -- TotalCreditCard (float)
                        ?,           -- TotalDebitCard (float)
                        ?,           -- TotalTransfer (float)
                        ?,           -- TotalCheck (float)
                        ?,           -- TotalCash (float)
                        ?,           -- TotalOtherExpenses (float)
                        ?,           -- TotalDifference (float)
                        ?            -- TotalLiquidated (float)
                )
            """,(parametros[0],
                 parametros[1],
                 parametros[2],
                 parametros[3],
                 parametros[4],
                 parametros[5],
                 parametros[6],
                 parametros[7],
                 parametros[8],
                 parametros[9],
                 parametros[10]
                 ))
    
    def insertar_item_liquidacion(self, parametros):
        # parametros debe tener 12 valores:
        # [LiquidationID, OrderDocumentID, DocumentID, BusinesEntityID,
        #  ItemTypeID, Status, CreatedBy, Total, TotalPaid, Balance,
        #  PaymentMethodIDAssigned, GroupID] BusinessEntityID
        self.command("""
            DECLARE @LiquidationID           INT       = ?;
            DECLARE @OrderDocumentID         INT       = ?;
            DECLARE @DocumentID              INT       = ?;
            DECLARE @BusinesEntityID         INT       = ?;
            DECLARE @ItemTypeID              INT       = ?;
            DECLARE @Status                  SMALLINT  = ?;
            DECLARE @CreatedBy               INT       = ?;
            DECLARE @Total                   FLOAT     = ?;
            DECLARE @TotalPaid               FLOAT     = ?;
            DECLARE @Balance                 FLOAT     = ?;
            DECLARE @PaymentMethodIDAssigned INT       = ?;

            DECLARE @LiquidationItemID       INT;

            -- 1) Inserta el detalle
            INSERT INTO [dbo].[DetailLiquitationOrdersCayal] (
                [LiquidationID],
                [OrderDocumentID],
                [DocumentID],
                [BusinesEntityID],
                [ItemTypeID],
                [Status],
                [CreatedOn],
                [CreatedBy],
                [Total],
                [TotalPaid],
                [Balance],
                [PaymentMethodIDAssigned]
            )
            VALUES (
                @LiquidationID,
                @OrderDocumentID,
                @DocumentID,
                @BusinesEntityID,
                @ItemTypeID,
                @Status,
                GETDATE(),
                @CreatedBy,
                @Total,
                @TotalPaid,
                @Balance,
                @PaymentMethodIDAssigned
            );

            -- 2) Capturamos el ID del detalle recién insertado
            SET @LiquidationItemID = SCOPE_IDENTITY();

            -- 3) Si es un pedido (ItemTypeID = 0), insertamos todos los documentos del pedido
            IF @ItemTypeID = 0
            BEGIN
                INSERT INTO [dbo].[docDocumentGroupItemsOrders] (
                    [LiquidationID],
                    [LiquidationItemID],
                    [DocumentID],
                    [OrderDocumentID],
                    [GroupID],
                    [Total],
                    [Balance],
                    [TotalPaid],
                    [FolioItem],
                    [CreatedOn],
                     [BusinessEntityID],
                     [ZoneID],
                     [AddressDetailID],
                     [ItemTypeID]
                )
                SELECT
                    @LiquidationID,
                    @LiquidationItemID,
                    DocumentID,         -- viene de la función
                    @OrderDocumentID,
                    @OrderDocumentID,   -- lo usas como GroupID para pedidos
                    Total,
                    Balance,
                    TotalPaid,
                    OrderFolio,
                     CreatedOn,
                     BusinessEntityID,
                     ZoneID,
                     AddressDetailID,
                     @ItemTypeID
                FROM zvwObtenerDocumentosPedidos(@OrderDocumentID);
            END
            ELSE
            BEGIN
                -- 4) Si es un documento suelto, sólo ese documento y generamos GroupID con entidad+fecha
                INSERT INTO [dbo].[docDocumentGroupItemsOrders] (
                    [LiquidationID],
                    [LiquidationItemID],
                    [DocumentID],
                    [OrderDocumentID],
                    [GroupID],
                    [Total],
                    [Balance],
                    [TotalPaid],
                    [FolioItem],
                     [CreatedOn],
                     [BusinessEntityID],
                     [ZoneID],
                     [AddressDetailID],
                     [ItemTypeID]
                     )
                SELECT
                    @LiquidationID,
                    @LiquidationItemID,
                    D.DocumentID,  -- ahora tomamos la columna, no el parámetro
                    @OrderDocumentID,
                    -- concatenamos BusinessEntityID + fecha YYYYMMDD
                    CAST(@BusinesEntityID AS VARCHAR(10))
                    + CONVERT(VARCHAR(8), D.CreatedOn, 112) AS GroupID,
                    CAST(D.Total     AS DECIMAL(18,2)),
                    CAST(D.Balance   AS DECIMAL(18,2)),
                    CAST(D.TotalPaid AS DECIMAL(18,2)),
                    ISNULL(D.FolioPrefix,'')+ISNULL(D.Folio,'') DocFolio,
                    D.CreatedOn,
                     D.BusinessEntityID,
                      ISNULL(D.custom3,0),
                     CASE WHEN X.AddressDetailID = 0 THEN EM.AddressFiscalDetailID ELSE X.AddressDetailID END,
                     @ItemTypeID 

                FROM docDocument D 
                    INNER JOIN docDocumentExtra X ON D.DocumentID = X.DocumentID
                    INNER JOIN orgBusinessEntity E ON D.BusinessEntityID = E.BusinessEntityID
                    INNER JOIN orgBusinessEntityMainInfo EM ON EM.BusinessEntityID = E.BusinessEntityID
                WHERE D.DocumentID = @DocumentID;
            END
        """, (
            parametros[0],  # @LiquidationID
            parametros[1],  # @OrderDocumentID
            parametros[2],  # @DocumentID
            parametros[3],  # @BusinesEntityID
            parametros[4],  # @ItemTypeID
            parametros[5],  # @Status
            parametros[6],  # @CreatedBy
            parametros[7],  # @Total
            parametros[8],  # @TotalPaid
            parametros[9],  # @Balance
            parametros[10], # @PaymentMethodIDAssigned
            
        ))
        # si es pedido marca el pedido como asignado
        if parametros[4] == 0:
            self.command('UPDATE docDocumentOrderCayal SET StatusID = 7, Assigned = GETDATE(), AssignedBy = ?, AssignedDeliveryUser=?  WHERE OrderDocumentID = ?',(parametros[6], parametros[11], parametros[1]))
            
            
    
    def buscar_asignaciones_liquidacion(self, liquidation_id):
        return self.fetchall("""

                            SELECT 
                                LQ.LiquidationID, 
                                ULQ.UserName AS Asignado, 
                                UV.UserName AS Vendedor, 
                                ISNULL(D.FolioPrefix, '') + ISNULL(D.Folio, '') AS DocFolio,
                                ISNULL(P.FolioPrefix, '') + ISNULL(P.Folio, '') AS PedFolio,
                                CASE 
                                    WHEN A.DepotName IS NULL THEN '' 
                                    ELSE A.DepotName 
                                END AS Sucursal,
                                CASE WHEN X.AddressDetailID = 0 THEN ADTE.City ELSE ADTX.City END AS Colonia,
                                CFD.FormaPago AS FP,
                                FORMAT(D.Total, 'C', 'es-MX') AS Total,
                                FORMAT(D.TotalPaid, 'C', 'es-MX') AS Pagado,
                                FORMAT(D.Balance, 'C', 'es-MX') AS Saldo

                            FROM 
                                LiquidationOrdersCayal LQ
                                INNER JOIN DetailLiquitationOrdersCayal LQD 
                                    ON LQ.LiquidationID = LQD.LiquidationID
                                INNER JOIN engUser ULQ 
                                    ON LQ.CreatedBy = ULQ.UserID
                                INNER JOIN docDocument D 
                                    ON LQD.DocumentID = D.DocumentID
                                INNER JOIN docDocumentExtra X 
                                    ON D.DocumentID = X.DocumentID
                                LEFT OUTER JOIN orgDepot A 
                                    ON X.BusinessEntityDepotID = A.DepotID
                                INNER JOIN docDocumentCFD CFD 
                                    ON D.DocumentID = CFD.DocumentID
                                INNER JOIN vwcboAnexo20v33_FormaPago FP 
                                    ON CFD.FormaPago = FP.Clave
                                INNER JOIN engUser UV 
                                    ON LQ.VendorUserID = UV.UserID
                                INNER JOIN orgBusinessEntity E 
                                    ON D.BusinessEntityID = E.BusinessEntityID
                                LEFT OUTER JOIN docDocument P 
                                    ON D.OrderDocumentID = P.OrderDocumentID
                                INNER JOIN orgBusinessEntityMainInfo EM 
                                    ON E.BusinessEntityID = EM.BusinessEntityID
                                INNER JOIN orgAddressDetail ADTE
                                    ON EM.AddressFiscalDetailID = ADTE.AddressDetailID
                                LEFT OUTER JOIN orgAddressDetail ADTX
                                    ON X.AddressDetailID = ADTX.AddressDetailID

                            WHERE 
                                LQD.Status = 0 
                                AND D.CancelledOn IS NULL 
                                AND LQ.LiquidationID = ?
                            """,(liquidation_id,))
    
    def buscar_asignaciones_pedido_produccion(self, order_documnet_id):
        return self.fetchall("""
                    SELECT
                        CASE
                            WHEN P.StoreAssignedDate IS NOT NULL AND P.AssignedUserProductionDate IS NULL AND P.WarehouseAssignedDate IS NULL THEN 'M'
                            WHEN P.StoreAssignedDate IS NULL AND P.AssignedUserProductionDate IS NOT NULL AND P.WarehouseAssignedDate IS NULL THEN 'P'
                            WHEN P.StoreAssignedDate IS NULL AND P.AssignedUserProductionDate IS NULL AND P.WarehouseAssignedDate IS NOT NULL THEN 'A'
                            ELSE
                                COALESCE(
                                    CASE WHEN P.StoreAssignedDate IS NOT NULL THEN 'M' ELSE NULL END, ''
                                ) +
                                COALESCE(
                                    CASE WHEN P.AssignedUserProductionDate IS NOT NULL THEN 'P' ELSE NULL END, ''
                                ) +
                                COALESCE(
                                    CASE WHEN P.WarehouseAssignedDate IS NOT NULL THEN 'A' ELSE NULL END, ''
                                )
                        END AS AssignedArea,
                        
                        UP.UserName UsuarioProduccion,
                        UA.UserName UsuarioAlmacen,
                        UM.UserName UsuarioMinisuper
                        
                    FROM docDocumentOrderCayal P LEFT OUTER JOIN
                        engUser UP ON P.AssignedProductionUser = UP.UserID  LEFT OUTER JOIN
                        engUSer UA ON P.WarehouseAssignedUser = UA.UserID LEFT OUTER JOIN
                        engUser UM ON P.StoreAssignedUser = UM.UserID
                    WHERE OrderDocumentID = ?
                """,(order_documnet_id,))

    def buscar_surtidos_pedido_produccion(self, order_document_id):
        return self.fetchall("""
                    SELECT
                        CASE
                        WHEN P.FinishedPreparingStore IS NOT NULL AND P.FinishedPreparingProduction IS NULL AND P.FinishedPreparingWarehouse IS NULL THEN 'M'
                        WHEN P.FinishedPreparingStore IS NULL AND P.FinishedPreparingProduction IS NOT NULL AND P.FinishedPreparingWarehouse IS NULL THEN 'P'
                        WHEN P.FinishedPreparingStore IS NULL AND P.FinishedPreparingProduction IS NULL AND P.FinishedPreparingWarehouse IS NOT NULL THEN 'A'
                        ELSE
                            COALESCE(
                                CASE WHEN P.FinishedPreparingStore IS NOT NULL THEN 'M' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.FinishedPreparingProduction IS NOT NULL THEN 'P' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.FinishedPreparingWarehouse IS NOT NULL THEN 'A' ELSE NULL END, ''
                            )
                    END AS  FinalizationTypeOrderFulfillment,
                    
                    UP.UserName UsuarioProduccion,
                    UA.UserName UsuarioAlmacen,
                    UM.UserName UsuarioMinisuper
                             
                    FROM docDocumentOrderCayal P LEFT OUTER JOIN
                        engUser UP ON P.FinishedPreparingProductionBy = UP.UserID  LEFT OUTER JOIN
                        engUSer UA ON P.FinishedPreparingWarehouseBy = UA.UserID LEFT OUTER JOIN
                        engUser UM ON P.FinishedPreparingStoreBy = UM.UserID
                    WHERE OrderDocumentID = ?

                        """,(order_document_id,))
    

    def determinar_tipo_de_orden_produccion(self, order_document_id):

        partidas = self.buscar_partidas_pedidos_produccion_cayal(order_document_id)
        tipos_productos = [partida['ProductTypeIDCayal'] for partida in partidas
                           if partida['ProductID'] != 5606]

        tipos_productos = list(set(tipos_productos))

        if tipos_productos:
            if len(tipos_productos) == 1:
                tipo_producto = tipos_productos[0]

                # tipos de producto segun orgproduct
                orden_type_id = {
                    0: 2,  # 0 tipo minisuper
                    1: 1,  # 1 tipo produccion
                    2: 3  # 2 tipo almacen
                }
                return orden_type_id[tipo_producto]

            if len(tipos_productos) == 2:
                suma = sum(tipos_productos)

                orden_type_id = {
                    1: 4,  # produccion y minisuper
                    3: 5,  # produccion y almacen
                    2: 6  # minisuper y almacen
                }
                return orden_type_id[suma]

            if len(tipos_productos) == 3:
                return 7

        return 1

    def buscar_impresos_pedido_produccion(self, order_document_id):

        return self.fetchall("""
                   SELECT
                        CASE
                        WHEN P.StorePrintedOn IS NOT NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NULL THEN 'M'
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NOT NULL AND P.WarehousePrintedOn IS NULL THEN 'P'
                        WHEN P.StorePrintedOn IS NULL AND P.ProductionPrintedOn IS NULL AND P.WarehousePrintedOn IS NOT NULL THEN 'A'
                        ELSE
                            COALESCE(
                                CASE WHEN P.StorePrintedOn IS NOT NULL THEN 'M' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.ProductionPrintedOn IS NOT NULL THEN 'P' ELSE NULL END, ''
                            ) +
                            COALESCE(
                                CASE WHEN P.WarehousePrintedOn IS NOT NULL THEN 'A' ELSE NULL END, ''
                            )
                    END AS  PrintedOn,
                    
                    UP.UserName UsuarioProduccion,
                    UA.UserName UsuarioAlmacen,
                    UM.UserName UsuarioMinisuper
                             
                    FROM docDocumentOrderCayal P LEFT OUTER JOIN
                        engUser UP ON P.ProductionPrintedBy = UP.UserID  LEFT OUTER JOIN
                        engUSer UA ON P.WarehousePrintedBy = UA.UserID LEFT OUTER JOIN
                        engUser UM ON P.StorePrintedBy = UM.UserID
                    WHERE OrderDocumentID = ?

                        """,(order_document_id,))
    

    def actualizar_precios_pedido(self, order_document_id):
        sql = """
                DECLARE @OrderDocumentID INT = ?
                DECLARE @StatusID INT = (SELECT TOP 1 StatusID FROM docDocumentOrderCayal WHERE OrderDocumentID = @OrderDocumentID)
                
                IF @StatusID < 4
                    BEGIN
                        UPDATE DT SET DT.UnitPrice=P.SalePrice, DT.Total=DT.Quantity*P.SalePrice, DT.TaxPerc=ROUND(PRO.TaxPerc,2,0),DT.ClaveUnidad=PRO.ClaveUnidad
                        FROM docDocumentOrderCayal D INNER JOIN
                            orgCustomer C ON D.BusinessEntityID=C.BusinessEntityID INNER JOIN
                            docDocumentItemOrderCayal DT ON D.OrderDocumentID=DT.DocumentID INNER JOIN
                            orgProductCustomerTypeSalePrice P ON DT.ProductID=P.ProductID INNER JOIN
                            orgProduct PRO on DT.ProductID=PRO.ProductID
                        WHERE P.CustomerTypeID=C.CustomerTypeID 
                            AND D.OrderDocumentID = @OrderDocumentID

                        UPDATE DT SET DT.UnitPrice=P.SalePrice, DT.Total=DT.Quantity*P.SalePrice, DT.TaxPerc=ROUND(PRO.TaxPerc,2,0),DT.ClaveUnidad=PRO.ClaveUnidad
                        FROM docDocumentOrderCayal D INNER JOIN
                            orgCustomer C ON D.BusinessEntityID=C.BusinessEntityID INNER JOIN
                            docDocumentItemOrderCayalFinalProduction DT ON D.OrderDocumentID=DT.DocumentID INNER JOIN
                            orgProductCustomerTypeSalePrice P ON DT.ProductID=P.ProductID INNER JOIN
                            orgProduct PRO on DT.ProductID=PRO.ProductID
                        WHERE P.CustomerTypeID=C.CustomerTypeID 
                            AND D.OrderDocumentID = @OrderDocumentID
                        
                        UPDATE DT SET DT.UnitPrice=P.SalePrice, DT.Total=DT.Quantity*P.SalePrice, DT.TaxPerc=ROUND(PRO.TaxPerc,2,0),DT.ClaveUnidad=PRO.ClaveUnidad
                        FROM docDocumentOrderCayal D INNER JOIN
                            orgCustomer C ON D.BusinessEntityID=C.BusinessEntityID INNER JOIN
                            docDocumentItemOrderCayalExtra DT ON D.OrderDocumentID=DT.DocumentID INNER JOIN
                            orgProductCustomerTypeSalePrice P ON DT.ProductID=P.ProductID INNER JOIN
                            orgProduct PRO on DT.ProductID=PRO.ProductID
                        WHERE P.CustomerTypeID=C.CustomerTypeID 
                            AND D.OrderDocumentID = @OrderDocumentID
                    END
                """
        self.command(sql, (order_document_id,))