from cayal.datos import BaseDatos


class BaseDatosSistemaPedidos(BaseDatos):
    def __init__(
        self,
        cadena_de_conexion: str = None,
        base_de_datos: str = None,
        usar_localdb: bool = False,
        localdb_instance: str = r"(localdb)\MSSQLLocalDB",
        servidor: str = None,
    ):
        super().__init__(
            cadena_de_conexion=cadena_de_conexion,
            base_de_datos=base_de_datos,
            usar_localdb=usar_localdb,
            localdb_instance=localdb_instance,
            servidor=servidor,
        )

    def eliminar_cobro_liquidacion(self, liquidation_item_id, user_id, document_id, order_document_id, type_id, liquidation_id):
        self.command("""
            -- esto debe eliminar todos los cobros aplicados a la liquidacion relacionado con el pedido afectado
            DECLARE @LiquidationItemID INT = ?
            DECLARE @UserID INT = ?
            DECLARE @DocumentID INT = ?
            DECLARE @OrderDocumentID INT = ?
            DECLARE @ItemTypeID INT = ?
            DECLARE @LiquidationID INT = ?

            -- Marcar cobro como eliminado
            UPDATE PaymentLiquidationOrderDetails 
            SET DeletedOn = GETDATE(),
                DeletedBy = @UserID
            WHERE LiquidationItemID = @LiquidationItemID;

            -- Resetear datos del item de liquidación
            UPDATE DetailLiquitationOrdersCayal
            SET Status = 0, AmountPaid = NULL, PaymentMethodID = NULL
            WHERE LiquidationItemID = @LiquidationItemID;
            
            UPDATE docDocumentGroupItemsOrders
                SET StatusID = 0
                WHERE LiquidationItemID = @LiquidationItemID;

            -- Si es pedido, limpiar también en la tabla de pedidos y se pone  entregado
            IF @ItemTypeID = 0 
            BEGIN
                UPDATE docDocumentOrderCayal 
                SET PaymentReceivedDate = NULL, PaymentReceivedBy = 0, StatusID = 13
                WHERE OrderDocumentID = @OrderDocumentID;
            END
        """, (
            liquidation_item_id, user_id, document_id, order_document_id, type_id, liquidation_id
        ))
    
    def eliminar_de_cartera(self, liquidation_item_id, user_id, document_id, order_document_id, type_id, liquidation_id):
        self.command("""
            DECLARE @LiquidationItemID INT = ?
                DECLARE @UserID INT = ?
                DECLARE @DocumentID INT = ?
                DECLARE @OrderDocumentID INT = ?
                DECLARE @ItemTypeID INT = ?
                DECLARE @LiquidationID INT = ?

                -- Marcar documento como eliminado
                UPDATE OrderReceivableDocuments 
                SET DeletedOn = GETDATE(),
                    DeletedBy = @UserID
                WHERE LiquidationItemID = @LiquidationItemID;
                
                -- Resetear datos del item de liquidación
                UPDATE DetailLiquitationOrdersCayal
                SET Status = 0, AmountPaid = NULL, PaymentMethodID = NULL
                WHERE LiquidationItemID = @LiquidationItemID;
                
                UPDATE docDocumentGroupItemsOrders
                SET StatusID = 0
                WHERE LiquidationItemID = @LiquidationItemID;
                
                UPDATE PaymentLiquidationOrderDetails
                SET 
                DeletedOn = GETDATE(),
                DeletedBy = @UserID
                WHERE LiquidationItemID = @LiquidationItemID;
                
                
                -- Si es pedido, limpiar también en la tabla de pedidos
                IF @ItemTypeID = 0 
                BEGIN
                    UPDATE docDocumentOrderCayal 
                    SET MovedToAccountsReceivableDate = NULL, SentToAccountsReceivableBy = 0
                    WHERE OrderDocumentID = @OrderDocumentID;
                END
                     """,(
            liquidation_item_id, user_id, document_id, order_document_id, type_id, liquidation_id
        ))
    
    def eliminar_gasto_liquidacion(self,user_id, gasto_id):
        self.command('UPDATE LiquidationOrderExpenses SET DeletedOn = GETDATE(), DeletedBy = ? WHERE ID = ?',
               (user_id, gasto_id))
        
    def crear_gasto_liquidacion(self,liquidation_id, user_id, monto, recibe_user_id, comentario):
        return self.command("""
        INSERT INTO LiquidationOrderExpenses (LiquidationID,
                                                VendorUserID,
                                                Amount,
                                                ReceptorUserID,
                                                Comments)
                                        VALUES(?,?,?,?,?)
    """,(liquidation_id, user_id, monto, recibe_user_id, comentario))

    def insertar_registro_bitacora(self, order_document_id=0, document_id=0, change_type_id=0, user_id=0, comments=None):
        change_type = self.fetchone('SELECT ChangeType FROM CayalOrdersReasonsLog WHERE ChangeTypeID = ?',
                                (change_type_id,))
        self.command("""
            DECLARE @OrderDocumentID INT;
            DECLARE @DocumentID INT;
            DECLARE @ChangeTypeID INT;
            DECLARE @ChangeType NVARCHAR(100);
            DECLARE @Comments NVARCHAR(MAX);
            DECLARE @UserID INT;
            
            SET @OrderDocumentID = ?;
            SET @DocumentID = ?;
            SET @ChangeTypeID = ?;
            SET @ChangeType = ?;
            SET @Comments = ?;
            SET @UserID = ?;

            IF @OrderDocumentID <> 0
            BEGIN
                INSERT INTO CayalOrdersChangeLog (
                    OrderDocumentID,
                    ChangeTypeID,
                    ChangeType,
                    ChangeDetails,
                    CreatedBy,
                    CreatedOn
                )
                VALUES (@OrderDocumentID, @ChangeTypeID, @ChangeType, @Comments, @UserID, GETDATE())
            END
            ELSE
            BEGIN
                INSERT INTO CayalDocumentOrdersChangeLog (
                    DocumentID,
                    ChangeTypeID,
                    ChangeType,
                    ChangeDetails,
                    CreatedBy,
                    CreatedOn
                )
                VALUES (@DocumentID, @ChangeTypeID, @ChangeType, @Comments, @UserID, GETDATE())
            END
        """, (
            order_document_id,
            document_id,
            change_type_id,
            change_type,
            comments,
            user_id
        ))

    def obtener_info_liquidacion(self, liquidation_id):
        return self.fetchall("""
            SELECT  'LQ-' + CAST(LQ.LiquidationID AS VARCHAR) AS Folio, U.UserName VendorName, LQ.[Status], U.UserID VendorUserID
            FROM LiquidationOrdersCayal LQ INNER JOIN
                engUser U ON LQ.VendorUserID = U.UserID
            WHERE LQ.LiquidationID  = ?
                      """,(liquidation_id,))
    
    def obtener_info_detalle_liquidacion(self, liquidation_id):
        return self.fetchall("""
                            SELECT 
                                LQ.LiquidationID,
                                CAST(ISNULL(LQ.TotalDeposits, 0) AS DECIMAL(18, 2)) AS TotalDeposits,
                                CAST(ISNULL(LQ.TotalCreditCard, 0) AS DECIMAL(18, 2)) AS TotalCreditCard,
                                CAST(ISNULL(LQ.TotalDebitCard, 0) AS DECIMAL(18, 2)) AS TotalDebitCard,
                                CAST(ISNULL(LQ.TotalTransfer, 0) AS DECIMAL(18, 2)) AS TotalTransfer,
                                CAST(ISNULL(LQ.TotalCash, 0) AS DECIMAL(18, 2)) AS TotalCash,
                                CAST(ISNULL(LQ.TotalCheck, 0) AS DECIMAL(18, 2)) AS TotalCheck,
                                CAST(ISNULL(LQ.TotalOtherExpenses, 0) AS DECIMAL(18, 2)) AS TotalOtherExpenses,
                                CAST(ISNULL(LQ.FinalDeposit, 0) AS DECIMAL(18, 2)) AS FinalDeposit,
                                CAST(ISNULL(LQ.TotalDifference, 0) AS DECIMAL(18, 2)) AS TotalDifference,
                                CAST(ISNULL(LQ.TotalAccountsReceivable, 0) AS DECIMAL(18, 2)) AS TotalAccountsReceivable,
                                'LQ' + CAST(LQ.LiquidationID AS VARCHAR) AS Folio,
                                ISNULL(LQ.NumberPaymentsCash, 0) AS NumberPaymentsCash,
                                ISNULL(LQ.NumberPaymentsCheck, 0) AS NumberPaymentsCheck,
                                ISNULL(LQ.NumberPaymentsTransfer, 0) AS NumberPaymentsTransfer,
                                ISNULL(LQ.NumberPaymentsDebitCard, 0) AS NumberPaymentsDebitCard,
                                ISNULL(LQ.NumberPaymentsCreditCard, 0) AS NumberPaymentsCreditCard,
                                ISNULL(LQ.NumberDeposits, 0) AS NumberDeposits,
                                ISNULL(LQ.NumberDocumentsAccountsReceivable, 0) AS NumberDocumentsAccountsReceivable,
                                ISNULL(LQ.NumberOtherExpenses, 0) AS NumberOtherExpenses,
                                ISNULL(LQ.TotalAmountContraReceipts, 0) AS TotalAmountContraReceipts,
                                ISNULL(LQ.NumberContraReceiptDocuments, 0) AS NumberContraReceiptDocuments
                            FROM LiquidationOrdersCayal LQ
                            WHERE LQ.LiquidationID = ? AND LQ.Status = 1
                             """,(liquidation_id,))
    
    def obtener_info_detalle_liquidacion_imprimible(self, liquidation_id):
        return self.fetchall("""
                SELECT 
                    LQ.LiquidationID,
                    'LQ' + CAST(LQ.LiquidationID AS VARCHAR) AS folio_liquidacion,
                    V.UserName AS vendedor,
                    FORMAT(LQ.CreatedOn, 'yyyy-MM-dd') AS fecha,
                    FORMAT(ISNULL(LQ.TotalCash, 0), 'C', 'es-MX') AS monto_efectivo,
                    FORMAT(ISNULL(LQ.FinalDeposit, 0), 'C', 'es-MX') AS monto_deposito,
                    FORMAT(ISNULL(LQ.TotalCreditCard + LQ.TotalDebitCard, 0), 'C', 'es-MX') AS monto_tarjetas,
                    FORMAT(ISNULL(LQ.TotalTransfer, 0), 'C', 'es-MX') AS monto_transferencias,
                    FORMAT(ISNULL(LQ.TotalCheck, 0), 'C', 'es-MX') AS monto_cheques,
                    FORMAT(ISNULL(LQ.TotalOrders, 0), 'C', 'es-MX') AS total_pedidos,
                    FORMAT(ISNULL(LQ.TotalDocuments, 0), 'C', 'es-MX') AS total_doctos,
                    FORMAT(ISNULL(LQ.TotalOtherExpenses, 0), 'C', 'es-MX') AS gastos,
                    FORMAT(
                        ISNULL(LQ.TotalCash, 0) + 
                        ISNULL(LQ.TotalCreditCard, 0) + 
                        ISNULL(LQ.TotalDebitCard, 0) + 
                        ISNULL(LQ.TotalTransfer, 0) + 
                        ISNULL(LQ.TotalCheck, 0), 
                        'C', 'es-MX'
                    ) AS total,
                    FORMAT(ISNULL(LQ.TotalDifference, 0), 'C', 'es-MX') AS morralla,
                    FORMAT(ISNULL(LQ.TotalDeposits, 0), 'C', 'es-MX') AS depositos,
                    ISNULL(NumberDocumentsAccountsReceivable,0) AS numero_docs_cartera,
                    ISNULL(NumberOrders,0) AS numero_pedidos,
                    ISNULL(NumberDocuments,0) AS numero_documentos,
                    ISNULL(NumberPaymentsCash,0) AS numero_docs_efectivo,
                    ISNULL(NumberPaymentsCheck,0) AS numero_docs_cheque,
                    ISNULL(NumberPaymentsTransfer,0) AS numero_docs_transferencia,
                    ISNULL(NumberPaymentsDebitCard,0)	AS numero_docs_t_debito,
                    ISNULL(NumberPaymentsCreditCard,0) AS numero_docs_t_credito,
                    ISNULL(NumberDeposits,0) AS numero_depositos,
                    ISNULL(NumberPaymentsDebitCard,0) + ISNULL(NumberPaymentsCreditCard,0) AS numero_docs_tarjeta,
                    FORMAT(ISNULL(LQ.TotalAccountsReceivable, 0), 'C', 'es-MX') AS total_cartera,
                    FORMAT(ISNULL(LQ.TotalAmountContraReceipts, 0), 'C', 'es-MX') AS total_contra_recibos,
                    ISNULL(LQ.NumberContraReceiptDocuments, 0) AS numero_docs_contra_recibo,
                    ISNULL(NumberOtherExpenses,0) num_gastos

                FROM LiquidationOrdersCayal LQ
                INNER JOIN engUser V ON V.UserID = LQ.VendorUserID
                WHERE LQ.LiquidationID = ?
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

    def obtener_depositos_liquidacion(self, liquidation_id):
        return self.fetchall("""
                    SELECT
                        ID,
                        CAST(Fecha AS DATE) AS Fecha,
                        FORMAT(Fecha, 'HH:mm') AS Hora, 
                        FORMAT(Total, 'C', 'es-MX') AS Total, 
                        Receptor,
                        FORMAT(Cheques, 'C', 'es-MX') AS Cheques, 
                        ISNULL(Billetes50, 0) AS Billetes50,
                        ISNULL(Billetes100, 0) AS Billetes100,
                        ISNULL(Billetes200, 0) AS Billetes200,
                        ISNULL(Billetes500, 0) AS Billetes500,
                        ISNULL(Billetes1000, 0) AS Billetes1000,
                            ISNULL(Billetes50, 0) + 
                            ISNULL(Billetes100, 0) + 
                            ISNULL(Billetes200, 0) + 
                            ISNULL(Billetes500, 0) + 
                            ISNULL(Billetes1000, 0) AS TotalBilletes
                    FROM zvwDepositosDiariosCayal
                    WHERE LiquidationID = ?
                """,(liquidation_id,))

    def obtener_acumulado_depositos_no_aceptados_liquidacion(self, liquidation_id):
        return self.fetchall("""
                SELECT
                    COALESCE(SUM(CAST(Total AS DECIMAL(18,2))), 0) AS Total,
                    COUNT(*) AS Numero
                FROM zvwDepositosDiariosCayalNoAceptados
                WHERE LiquidationID = ? AND StatusAceptado = 0
            """,(liquidation_id,))
        
    def obtener_acumulado_gastos_liquidacion(self, liquidation_id):
        return self.fetchall("""
            SELECT
                COALESCE(SUM(CAST(Amount AS DECIMAL(18,2))), 0) AS Total,
                COUNT(*) AS Numero
            FROM LiquidationOrderExpenses
            WHERE LiquidationID = ? AND DeletedOn IS NULL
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

    def obtener_detalle_cartera_liquidacion(self, liquidation_id):
        return self.fetchall("""
                    SELECT
                        C.LiquidationItemID AS liquidation_item_id, 
                        E.OfficialName AS cliente,
                        ISNULL(D.FolioPrefix,'') + ISNULL(D.Folio,'') AS folio,
                        D.TotalPaid AS pagado,
                        D.Balance AS saldo,
                        D.Total AS total
                    FROM OrderReceivableDocuments C 
                    INNER JOIN docDocument D ON C.DocumentID = D.DocumentID
                    INNER JOIN orgBusinessEntity E ON D.BusinessEntityID = E.BusinessEntityID
                    WHERE D.CancelledOn IS NULL 
                    AND C.DeletedOn IS NULL
                    AND C.LiquidationID = ?
                             """,(liquidation_id,))

    def obtener_info_pedido_liquidacion(self, order_document_id):
        return self.fetchall("""
                    SELECT 
                    ISNULL(P.FolioPrefix, '') + ISNULL(P.Folio, '') AS FolioPedido, 
                    ISNULL(P2.FolioPrefix, '') + ISNULL(P2.Folio, '') AS Relacionado, 
                    ISNULL(D.FolioPrefix, '') + ISNULL(D.Folio, '') AS FolioFactura, 
                    E.OfficialName AS Cliente, 
                    FORMAT(P.CreatedOn, 'dd-MM-yy') AS FechaCaptura, 
                    dbo.FORMAT(P.CreatedOn, N'HH:mm') AS HoraCaptura, 
                    UC.UserName AS CapturadoPor, 
                    FORMAT(P.DeliveryPromise, 'dd-MM-yy') AS FechaEntrega,                        
                    H.Value AS HoraEntrega, 
                    ISNULL(RTRIM(LTRIM(AD.AddressName)), '') + ': Calle ' +
                    ISNULL(RTRIM(LTRIM(ADT.Street)), '') + ' ' +
                    ISNULL(RTRIM(LTRIM(ADT.ExtNumber)), '') + ', ' +
                    ISNULL(RTRIM(LTRIM(ADT.City)), '') AS Direccion,
                    TFP.PaymentTermName AS FormaPago, 
                    SUBSTRING(Z.ZoneName, 1, 3) AS Ruta, 
                    TDP.Value AS Tipo, 
                    TS.Value AS TipoProduccion, 
                    TDR.Value AS Prioridad, 
                    CASE 
                        WHEN P.DocumentTypeID = 1 THEN 'Remisión' 
                        ELSE 'Factura' 
                    END AS TipoDocto, 
                    P.NumberAdditionalOrders AS Adicionales, 
                    P.PaymentConfirmedID, 
                    TCPO.Value AS StatusPago, 
                    P.Total, 
                    P.CommentsOrder AS Comentarios
                FROM dbo.docDocumentOrderCayal AS P 
                    INNER JOIN dbo.orgBusinessEntity AS E ON P.BusinessEntityID = E.BusinessEntityID 
                    INNER JOIN dbo.engUser AS UC ON P.CreatedBy = UC.UserID 
                    LEFT JOIN dbo.orgAddressDetail AS ADT ON P.AddressDetailID = ADT.AddressDetailID 
                    LEFT JOIN dbo.orgAddress AS ad ON ADT.AddressDetailID = ad.AddressDetailID 
                    LEFT JOIN dbo.OrderSchedulesCayal AS H ON P.ScheduleID = H.ScheduleID 
                    LEFT JOIN dbo.OrderTypesCayal AS TDP ON P.OrderTypeID = TDP.ID 
                    LEFT JOIN dbo.OrdersDeliveryTypesCayal AS TDE ON P.OrderDeliveryTypeID = TDE.DeliveryTypesID 
                    LEFT JOIN dbo.OrderTypesOriginsCayal AS TDO ON P.OrderTypeOriginID = TDO.ID 
                    LEFT JOIN dbo.OrdersProductionTypesCayal AS TS ON P.ProductionTypeID = TS.ProductionTypesID 
                    LEFT JOIN dbo.OrderTypesPriorityCayal AS TDR ON P.PriorityID = TDR.ID 
                    LEFT JOIN dbo.OrderPaymentConfirmedOptions AS TCPO ON P.PaymentConfirmedID = TCPO.ID  
                    LEFT JOIN dbo.OrdersPaymentTermCayal AS TFP ON P.WayToPayID = TFP.PaymentTermID 
                    INNER JOIN dbo.OrderStatusTypesCayal AS S ON P.StatusID = S.TypeStatusID 
                    INNER JOIN dbo.orgZone AS Z ON P.ZoneID = Z.ZoneID 
                    LEFT JOIN dbo.docDocumentOrderCayal AS P2 ON P.RelatedOrderID = P2.OrderDocumentID 
                    LEFT JOIN dbo.docDocument AS D ON P.DocumentID = D.DocumentID
                WHERE P.OrderDocumentID = ?
                """,(order_document_id,))

    def obtener_info_documento_liquidacion(self, document_id):
        return self.fetchall("""
                    SELECT 
            D.DocumentID,
            ISNULL(P.FolioPrefix, '') + ISNULL(P.Folio, '') AS FolioPedido, 
            ISNULL(D.FolioPrefix, '') + ISNULL(D.Folio, '') AS FolioFactura, 
            E.OfficialName AS Cliente, 
            FORMAT(D.CreatedOn, 'dd-MM-yy') AS FechaCaptura, 
            FORMAT(D.CreatedOn, 'HH:mm') AS HoraCaptura, 
            UC.UserName AS CapturadoPor, 
            UT.UserName AS TimbradoPor,
            CASE 
                WHEN X.AddressDetailID != 0 THEN
                    ISNULL(RTRIM(LTRIM(AD.AddressName)), '') + ': Calle ' +
                    ISNULL(RTRIM(LTRIM(ADT.Street)), '') + ' ' +
                    ISNULL(RTRIM(LTRIM(ADT.ExtNumber)), '') + ', ' +
                    ISNULL(RTRIM(LTRIM(ADT.City)), '') 
                ELSE
                    ISNULL(RTRIM(LTRIM(AD2.AddressName)), '') + ': Calle ' +
                    ISNULL(RTRIM(LTRIM(ADT2.Street)), '') + ' ' +
                    ISNULL(RTRIM(LTRIM(ADT2.ExtNumber)), '') + ', ' +
                    ISNULL(RTRIM(LTRIM(ADT2.City)), '') 
            END AS Direccion,
            FP.[Value] AS FormaPago, 
            SUBSTRING(Z.ZoneName, 1, 3) AS Ruta, 
            CASE 
                WHEN D.chkCustom1 = 0 THEN 'Remisión' 
                ELSE 'Factura' 
            END AS TipoDocto, 
            ISNULL(CAST(D.TotalPaid AS DECIMAL(18,2)), 0) AS Pagado,
            ISNULL(CAST(D.Total AS DECIMAL(18,2)), 0) AS Total,
            ISNULL(CAST(D.Balance AS DECIMAL(18,2)), 0) AS Saldo,
            D.Comments AS Comentarios
        
        FROM dbo.docDocument AS D 
            LEFT JOIN dbo.docDocumentOrderCayal AS P ON D.DocumentID = P.DocumentID
            INNER JOIN dbo.orgBusinessEntity AS E ON D.BusinessEntityID = E.BusinessEntityID
            INNER JOIN orgBusinessEntityMainInfo EM ON E.BusinessEntityID = EM.BusinessEntityID
            INNER JOIN dbo.engUser AS UC ON D.CreatedBy = UC.UserID 
            
            INNER JOIN docDocumentExtra X ON D.DocumentID = X.DocumentID
            LEFT JOIN dbo.orgAddressDetail AS ADT ON X.AddressDetailID = ADT.AddressDetailID 
            LEFT JOIN dbo.orgAddress AS AD ON ADT.AddressDetailID = AD.AddressDetailID 
            LEFT JOIN dbo.orgAddressDetail AS ADT2 ON EM.AddressFiscalDetailID = ADT2.AddressDetailID 
            LEFT JOIN dbo.orgAddress AS AD2 ON ADT2.AddressDetailID = AD2.AddressDetailID 
            INNER JOIN docDocumentCFD CFD ON D.DocumentID = CFD.DocumentID
            LEFT OUTER JOIN engUser UT ON CFD.UserID = UT.UserID
            INNER JOIN vwcboAnexo20v33_FormaPago FP ON CFD.FormaPago = FP.Clave
            LEFT JOIN dbo.orgZone AS Z ON D.Custom3 = Z.ZoneID 
        WHERE D.DocumentID = ?
                             """,(document_id,))

    def obtener_info_terminales_bancarias(self):
        return self.fetchall("""
             SELECT ID Numero from zvwTerminalesBancariasCayal
                             """)
    
    def existe_documento_en_liquidacion(self, document_id, liquidation_id):
        return self.fetchone("""
                SELECT TOP 1 OrderDocumentID
                FROM dbo.docDocumentGroupItemsOrders
                WHERE DocumentID = ?
                AND LiquidationID = ?
                AND DeletedOn IS NULL
                             """,(document_id, liquidation_id))

    def obtener_usuarios_ventas(self):
        return self.fetchall("""
                SELECT UserID, UserName, OfficialName
           FROM zvwEmpleadosCayalMenu
           WHERE EmployeeTypeID IN (5,2,22,31,20)
           ORDER BY UserName
        """)

    def obtener_detalle_documento_liquidacion(self, document_id):
        return self.fetchall("""
            SELECT
            D.DocumentID,
            ROW_NUMBER() OVER (PARTITION BY D.DocumentID ORDER BY DT.LineNumber, DT.DocumentItemID) AS N,
            DT.Quantity,
            DT.ProductID,
            DT.Description AS ProductName,
            DT.UnitPrice,
            ISNULL(CAST(DT.Total AS DECIMAL(18,2)), 0) AS Subtotal,
            DT.ProductKey,
            DT.Unit,
            ISNULL(DT.Comments, '') AS CommentsItem
        FROM docDocument D  
        INNER JOIN docDocumentItem DT ON D.DocumentID = DT.DocumentID
        WHERE D.DocumentID = ? AND DT.DeletedOn IS NULL AND D.CancelledOn IS NULL
                             """, (document_id,))
    
    def obtener_doctos_relacionados_pedido_liquidacion(self, order_document_id):
        return self.fetchall("""
                SELECT
            D.DocumentID,
            CAST(D.CreatedOn AS date) AS Fecha,
            ISNULL(D.FolioPrefix, '') + ISNULL(D.Folio, '') AS DocFolio,
            CASE WHEN D.chkCustom1 = 1 THEN 'Remisión' ELSE 'Factura' END AS Tipo,
            FORMAT(ISNULL(D.Balance, 0), 'C', 'es-MX') AS Balance,
            FORMAT(ISNULL(D.TotalPaid, 0), 'C', 'es-MX') AS TotalPaid,
            FORMAT(ISNULL(D.Total, 0), 'C', 'es-MX') AS Total,
            D.Comments AS CommentsDocto,
            ROW_NUMBER() OVER (PARTITION BY D.DocumentID ORDER BY DT.LineNumber, DT.DocumentItemID) AS N,
            DT.Quantity,
            DT.ProductID,
            DT.Description AS ProductName,
            DT.UnitPrice,
            DT.Total AS Subtotal,
            DT.ProductKey,
            DT.Unit,
            ISNULL(DT.Comments, '') AS CommentsItem
        FROM docDocument D  
        INNER JOIN docDocumentItem DT ON D.DocumentID = DT.DocumentID
        WHERE D.OrderDocumentID = ? AND DT.DeletedOn IS NULL AND D.CancelledOn IS NULL
            """, (order_document_id,))

    def marcar_pedido_o_grupo_en_cartera(self, liquidation_item_id, group_id, liquidation_id, user_id, uuid_transaccion=None):
        # 1) Rama legacy (sin UUID explícito) -> la mantenemos igual por compatibilidad
        if uuid_transaccion is None:
            return self.command(""" ... TU BLOQUE LEGACY COMPLETO ... """,
                                (liquidation_item_id, group_id, liquidation_id, user_id))

        # 2) Rama con UUID (idempotencia específica por cartera)
        return self.command("""
            SET XACT_ABORT ON;
            BEGIN TRAN;

            DECLARE
                @LiquidationItemID INT           = ?,
                @GroupID           BIGINT        = ?,
                @LiquidationID     INT           = ?,
                @VendorUserID      INT           = ?,
                @UUIDTransaccion   NVARCHAR(250) = ?,
                @ItemTypeID        INT,
                @OrderDocumentID   INT,
                @aplicado          INT           = 0;

            -------------------------------------------------------------------
            -- 0) Idempotencia específica de CARTERA
            --    Solo salir si YA está realmente en cartera.
            -------------------------------------------------------------------
            IF @LiquidationItemID IS NOT NULL
            AND @UUIDTransaccion IS NOT NULL
            AND EXISTS (
                    SELECT 1
                    FROM dbo.DetailLiquitationOrdersCayal
                    WHERE LiquidationItemID = @LiquidationItemID
                    AND UUID = @UUIDTransaccion
                    AND Status = 5
            )
            BEGIN
                COMMIT;
                SELECT 0 AS Aplicado;
                RETURN;
            END;

            -------------------------------------------------------------------
            -- 1) Leo ItemType y OrderDocument asociado
            -------------------------------------------------------------------
            SELECT
                @ItemTypeID      = ItemTypeID,
                @OrderDocumentID = OrderDocumentID
            FROM dbo.DetailLiquitationOrdersCayal
            WHERE LiquidationItemID = @LiquidationItemID;

            -------------------------------------------------------------------
            -- 2) Pedido completo
            -------------------------------------------------------------------
            IF @ItemTypeID = 0
            BEGIN
                -- Si ya está en cartera por status, no repetimos
                IF EXISTS (
                    SELECT 1
                    FROM dbo.DetailLiquitationOrdersCayal
                    WHERE LiquidationItemID = @LiquidationItemID
                    AND Status = 5
                )
                BEGIN
                    COMMIT;
                    SELECT 0 AS Aplicado;
                    RETURN;
                END;

                UPDATE dbo.docDocumentOrderCayal
                SET
                    MovedToAccountsReceivableDate = GETDATE(),
                    SentToAccountsReceivableBy    = @VendorUserID,
                    StatusID                      = 15
                WHERE OrderDocumentID = @OrderDocumentID;

                -- Detalle: status + UUID (sin pisar UUID previo)
                UPDATE dbo.DetailLiquitationOrdersCayal
                SET
                    Status = 5,
                    UUID   = COALESCE(UUID, @UUIDTransaccion)
                WHERE LiquidationItemID = @LiquidationItemID;

                UPDATE dbo.docDocumentGroupItemsOrders
                SET StatusID = 5
                WHERE OrderDocumentID = @OrderDocumentID
                AND LiquidationID   = @LiquidationID
                AND DeletedOn IS NULL;

                SET @aplicado = 1;
            END
            ELSE IF @ItemTypeID = 1
            BEGIN
                -- Si ya hay filas del grupo en cartera, no repetir
                IF EXISTS (
                    SELECT 1
                    FROM dbo.docDocumentGroupItemsOrders IT
                    WHERE IT.LiquidationID = @LiquidationID
                    AND IT.GroupID       = @GroupID
                    AND IT.StatusID      = 5
                    AND IT.DeletedOn     IS NULL
                )
                BEGIN
                    COMMIT;
                    SELECT 0 AS Aplicado;
                    RETURN;
                END;

                -- Detalles del grupo: status + UUID (sin pisar UUID previo)
                UPDATE DT
                SET
                    DT.Status = 5,
                    DT.UUID   = COALESCE(DT.UUID, @UUIDTransaccion)
                FROM dbo.DetailLiquitationOrdersCayal DT
                INNER JOIN dbo.docDocumentGroupItemsOrders IT
                    ON DT.DocumentID = IT.DocumentID
                WHERE IT.LiquidationID = @LiquidationID
                AND IT.GroupID       = @GroupID
                AND IT.DeletedOn     IS NULL;

                -- Agrupación
                UPDATE GIO
                SET GIO.StatusID = 5
                FROM dbo.docDocumentGroupItemsOrders GIO
                WHERE GIO.LiquidationID = @LiquidationID
                AND GIO.GroupID       = @GroupID
                AND GIO.DeletedOn     IS NULL;

                SET @aplicado = 1;
            END

            -------------------------------------------------------------------
            -- 3) Inserta en OrderReceivableDocuments evitando duplicados
            -------------------------------------------------------------------
            ;WITH IT_DISTINCT AS (
                SELECT
                    IT.DocumentID,
                    IT.OrderDocumentID,
                    MIN(IT.LiquidationItemID) AS LiquidationItemID
                FROM dbo.docDocumentGroupItemsOrders IT
                WHERE IT.LiquidationID = @LiquidationID
                AND IT.GroupID       = @GroupID
                AND IT.StatusID      = 5
                AND IT.DeletedOn     IS NULL
                GROUP BY IT.DocumentID, IT.OrderDocumentID
            )
            MERGE dbo.OrderReceivableDocuments WITH (HOLDLOCK) AS T
            USING (
                SELECT
                    @LiquidationID                                        AS LiquidationID,
                    D.DocumentID                                          AS DocumentID,
                    E.OfficialName                                        AS OfficialName,
                    ISNULL(D.FolioPrefix,'') + ISNULL(D.Folio,'')         AS Folio,
                    D.TotalPaid,
                    D.Balance,
                    D.Total,
                    CASE WHEN D.ChkCustom1 = 1 THEN 'Remisión' ELSE 'Factura' END AS Tipo,
                    ITD.OrderDocumentID,
                    ITD.LiquidationItemID
                FROM dbo.docDocument D
                JOIN dbo.orgBusinessEntity E
                    ON D.BusinessEntityID = E.BusinessEntityID
                JOIN IT_DISTINCT ITD
                    ON D.DocumentID = ITD.DocumentID
                WHERE D.CancelledOn IS NULL
            ) AS S
            ON (
                T.LiquidationID = S.LiquidationID
                AND T.DocumentID = S.DocumentID
                AND T.DeletedOn IS NULL
            )
            WHEN NOT MATCHED THEN
                INSERT (
                    LiquidationID, DocumentID, CreatedOn, CreatedBy,
                    OfficialName, Folio, TotalPaid, Balance, Total,
                    Tipo, OrderDocumentID, LiquidationItemID
                )
                VALUES (
                    S.LiquidationID, S.DocumentID, GETDATE(), @VendorUserID,
                    S.OfficialName, S.Folio, S.TotalPaid, S.Balance, S.Total,
                    S.Tipo, S.OrderDocumentID, S.LiquidationItemID
                );

            COMMIT;
            SELECT @aplicado AS Aplicado;
        """, (liquidation_item_id, group_id, liquidation_id, user_id, uuid_transaccion))
    
    def buscar_uuid_transaccion(self, liquidation_item_id=None, order_document_id=None):
        """
        Busca el UUID de la transacción según el tipo de afectación.

        - Si se pasa `liquidation_item_id`, busca en DetailLiquitationOrdersCayal.
        - Si se pasa `order_document_id`, busca en docDocumentOrderCayal.
        - No permite que se pasen ambos a la vez.
        Devuelve:
          - str con el UUID si existe y no es NULL
          - None si no hay registro o si el UUID es NULL
        """
        # Validación de uso incorrecto
        if liquidation_item_id is not None and order_document_id is not None:
            raise ValueError(
                "Solo se debe proporcionar liquidation_item_id o order_document_id, no ambos."
            )

        if liquidation_item_id is not None:
            fila = self.fetchone(
                'SELECT UUID FROM DetailLiquitationOrdersCayal WHERE LiquidationItemID = ?',
                (liquidation_item_id,)
            )
        elif order_document_id is not None:
            fila = self.fetchone(
                'SELECT UUID FROM docDocumentOrderCayal WHERE OrderDocumentID = ?',
                (order_document_id,)
            )
        else:
            raise ValueError(
                "Debes proporcionar al menos liquidation_item_id o order_document_id."
            )

        if fila is None:
            return None

        # Ajusta según lo que devuelva self.fetchone
        # Si devuelve tupla:
        uuid = fila[0]
        # Si devuelve dict, usa:
        # uuid = fila["UUID"]

        return uuid if uuid not in (None, "",) else None

    def marcar_documento_en_cartera(self, liquidation_item_id, document_id, liquidation_id, user_id, uuid=None):
        return self.command("""
            DECLARE
                @LiquidationItemID INT           = ?,
                @DocumentID        INT           = ?,
                @LiquidationID     INT           = ?,
                @VendorUserID      INT           = ?,
                @UUID              NVARCHAR(250) = ?,
                @aplicado          INT           = 0;

            -------------------------------------------------------------------
            -- 0) Idempotencia fuerte: si ya existe ese UUID en el DETAIL, salimos
            -------------------------------------------------------------------
            IF @UUID IS NOT NULL
            AND @LiquidationItemID IS NOT NULL
            AND EXISTS (
                SELECT 1
                FROM dbo.DetailLiquitationOrdersCayal
                WHERE LiquidationItemID = @LiquidationItemID
                AND UUID = @UUID
            )
            BEGIN
                SELECT 0 AS Aplicado;
                RETURN;
            END;

            -------------------------------------------------------------------
            -- 0.1) (Tu check existente) Idempotencia por OrderReceivableDocuments.UUID
            -------------------------------------------------------------------
            IF @UUID IS NOT NULL
            AND EXISTS (
                SELECT 1
                FROM dbo.OrderReceivableDocuments
                WHERE UUID = @UUID
                AND DeletedOn IS NULL
            )
            BEGIN
                SELECT 0 AS Aplicado;
                RETURN;
            END;

            ------------------------------------------------------------
            -- 1) Marca SOLO esa fila del grupo como cartera + UUID
            ------------------------------------------------------------
            UPDATE dbo.docDocumentGroupItemsOrders
            SET StatusID = 5, UUID = @UUID
            WHERE DocumentID        = @DocumentID
            AND LiquidationItemID = @LiquidationItemID;

            ------------------------------------------------------------
            -- 1.1) Marca el DETAIL también (esto es lo que te faltaba para “uuid desde back”)
            ------------------------------------------------------------
            IF @LiquidationItemID IS NOT NULL
            BEGIN
                UPDATE dbo.DetailLiquitationOrdersCayal
                SET
                    Status = 5,
                    UUID   = COALESCE(UUID, @UUID)
                WHERE LiquidationItemID = @LiquidationItemID;
            END

            SET @aplicado = 1;

            /* 2) Elegimos una fila representativa en la liquidación para ese doc */
            ;WITH IT_PICK AS (
                SELECT TOP (1)
                    IT.DocumentID,
                    IT.OrderDocumentID,
                    IT.LiquidationItemID
                FROM dbo.docDocumentGroupItemsOrders IT
                WHERE IT.LiquidationID   = @LiquidationID
                AND IT.DocumentID      = @DocumentID
                AND IT.DeletedOn       IS NULL
                ORDER BY
                    CASE WHEN IT.LiquidationItemID = @LiquidationItemID THEN 0 ELSE 1 END,
                    IT.LiquidationItemID
            )
            MERGE dbo.OrderReceivableDocuments WITH (HOLDLOCK) AS T
            USING (
                SELECT
                    @LiquidationID                                         AS LiquidationID,
                    D.DocumentID                                           AS DocumentID,
                    E.OfficialName                                         AS OfficialName,
                    ISNULL(D.FolioPrefix,'') + ISNULL(D.Folio,'')          AS Folio,
                    D.TotalPaid, D.Balance, D.Total,
                    CASE WHEN D.ChkCustom1 = 1 THEN 'Remisión' ELSE 'Factura' END AS Tipo,
                    P.OrderDocumentID,
                    P.LiquidationItemID
                FROM dbo.docDocument D
                JOIN dbo.orgBusinessEntity E
                ON D.BusinessEntityID = E.BusinessEntityID
                JOIN IT_PICK P
                ON D.DocumentID = P.DocumentID
                WHERE D.CancelledOn IS NULL
            ) AS S
            ON ( T.LiquidationID = S.LiquidationID
                AND T.DocumentID = S.DocumentID
                AND T.DeletedOn IS NULL )
            WHEN MATCHED THEN
                UPDATE SET
                    T.UUID = COALESCE(T.UUID, @UUID)
            WHEN NOT MATCHED THEN
                INSERT (
                    LiquidationID, DocumentID, CreatedOn, CreatedBy,
                    OfficialName, Folio, TotalPaid, Balance, Total,
                    Tipo, OrderDocumentID, LiquidationItemID, UUID
                )
                VALUES (
                    S.LiquidationID, S.DocumentID, GETDATE(), @VendorUserID,
                    S.OfficialName, S.Folio, S.TotalPaid, S.Balance, S.Total,
                    S.Tipo, S.OrderDocumentID, S.LiquidationItemID, @UUID
                );

            SELECT @aplicado AS Aplicado;
        """, (liquidation_item_id, document_id, liquidation_id, user_id, uuid))
    
    def obtener_payment_method_id(self, forma_pago):
        formas = {
            'EFECTIVO': 1,
            'CHEQUE': 2,
            'TRANSFERENCIA': 3,
            'TARJETA_CREDITO': 4,
            'TARJETA_DEBITO': 28,
            'TARJETA DE CREDITO': 4,
            'TARJETA DE DEBITO': 28
        }
        return formas.get(forma_pago.upper(), 0)
    
    def obtener_way_to_pay_id(self, forma_pago):
        formas = {
            'EFECTIVO': 2,
            'CHEQUE': 7,
            'TRANSFERENCIA': 6,
            'TARJETA_CREDITO': 4,
            'TARJETA_DEBITO': 3,
            'TARJETA DE CREDITO': 4,
            'TARJETA DE DEBITO': 3,
            'POR DEFINIR': 1
        }
        return formas.get(forma_pago.upper(), 2)

    def insertar_parcialidad(self, info_documento, info_terminal, parcialidad, user_id):

        parametros = (
            parcialidad['liquidation_id'],           # 1
            parcialidad['document_id'],              # 2
            info_documento['order_document_id'],     # 3
            info_documento['date_document'],         # 4
            user_id,                                 # 5
            info_terminal['barcode'],                # 6
            self.obtener_payment_method_id(parcialidad['forma_pago']),  # 7
            info_terminal['banco_id'],               # 8
            info_terminal['afiliacion'],             # 9
            info_documento['total_paid'],            # 10
            parcialidad['monto'],                    # 11
            parcialidad['monto'],                    # 12
            info_documento['business_entity_id'],    # 13
            info_documento['official_number'],       # 14
            info_documento['total'],                 # 15
            parcialidad['liquidation_item_id'],      # 16
            info_documento['official_name'],         # 17
            parcialidad.get('uuid')                  # 18  ← nuevo
        )

        self.command("""
            DECLARE @LiquidationID     INT           = ?;
            DECLARE @DocumentID        INT           = ?;
            DECLARE @OrderDocumentID   INT           = ?;
            DECLARE @CreatedOn         DATETIME2     = ?;
            DECLARE @CreatedBy         INT           = ?;
            DECLARE @Barcode           NVARCHAR(100) = ?;
            DECLARE @PaymentMethodID   INT           = ?;
            DECLARE @FinancialEntityID INT           = ?;
            DECLARE @Afiliacion        NVARCHAR(100) = ?;
            DECLARE @Modality          INT           = 1;
            DECLARE @TotalPaid         FLOAT         = ?;
            DECLARE @Monto             FLOAT         = ?;
            DECLARE @TotalAmount       FLOAT         = ?;
            DECLARE @BusinessEntityID  INT           = ?;
            DECLARE @OfficialNumber    NVARCHAR(25)  = ?;
            DECLARE @DateOperation     DATETIME2     = GETDATE();
            DECLARE @Total             FLOAT         = ?;
            DECLARE @Status            INT           = 0;
            DECLARE @LiquidationItemID INT           = ?;
            DECLARE @OfficialName      NVARCHAR(255) = ?;
            DECLARE @UUID              NVARCHAR(250) = ?;
            DECLARE @ItemTypeID        INT;

            -------------------------------------------------------
            -- 0) Idempotencia por UUID: si ya existe, no hacer nada
            -------------------------------------------------------
            IF @UUID IS NOT NULL
            AND EXISTS (
                    SELECT 1
                    FROM PaymentLiquidationOrderDetails
                    WHERE UUID = @UUID
            )
            BEGIN
                RETURN;
            END;

            ---------------------------------------------
            -- 1) Insertamos el detalle del pago (único)
            ---------------------------------------------
            INSERT INTO PaymentLiquidationOrderDetails (
                LiquidationID, DocumentID, OrderDocumentID, CreatedOn, CreatedBy,
                Barcode, PaymentMethodID, FinancialEntityID, Afiliacion, Modality,
                TotalPaid, Monto, TotalAmount, BusinessEntityID, OfficialNumber,
                DateOperation, Total, Status, LiquidationItemID, OfficialName, UUID
            )
            VALUES (
                @LiquidationID, @DocumentID, @OrderDocumentID, @CreatedOn, @CreatedBy,
                @Barcode, @PaymentMethodID, @FinancialEntityID, @Afiliacion, @Modality,
                @TotalPaid, @Monto, @TotalAmount, @BusinessEntityID, @OfficialNumber,
                @DateOperation, @Total, @Status, @LiquidationItemID, @OfficialName, @UUID
            );

            ---------------------------------------------
            -- 2) Actualizamos el detalle de la liquidación
            ---------------------------------------------
            UPDATE DetailLiquitationOrdersCayal
            SET AmountPaid = @Monto,
                PaymentMethodID = @PaymentMethodID,
                Status = 1
            WHERE LiquidationItemID = @LiquidationItemID;

            ---------------------------------------------
            -- 3) Actualizar el documento en group items
            ---------------------------------------------
            UPDATE dbo.docDocumentGroupItemsOrders 
            SET StatusID = 1
            WHERE DocumentID    = @DocumentID
            AND LiquidationID = @LiquidationID
            AND DeletedOn IS NULL;

            ---------------------------------------------
            -- 4) Si es pedido, actualizamos docDocumentOrderCayal
            ---------------------------------------------
            SET @ItemTypeID = (
                SELECT ItemTypeID
                FROM DetailLiquitationOrdersCayal
                WHERE LiquidationItemID = @LiquidationItemID
            );

            IF @ItemTypeID = 0
            BEGIN
                UPDATE docDocumentOrderCayal
                SET PaymentReceivedDate = GETDATE(),
                    PaymentReceivedBy   = @CreatedBy,
                    StatusID            = 14
                WHERE OrderDocumentID   = @OrderDocumentID;
            END;
        """, parametros)
    
    def buscar_informacion_terminal(self, terminal_id):
        if terminal_id != 0:
            info_terminal = self.fetchall("""
                SELECT
                    FinancialEntityID banco_id, Afiliacion afiliacion, Barcode barcode
                FROM zvwTerminalesBancariasCayal
                WHERE ID = ?    
            """,(terminal_id,))
            if info_terminal:
                return info_terminal[0]
        return {'banco_id':0, 'afiliacion':0, 'barcode':0, }
    
    def buscar_informacion_documento_liquidacion(self, document_id):
        # 🔹 4. Consultamos los datos del documento a cobrar
        consulta = self.fetchall("""
                SELECT 
                    D.DocumentID AS document_id,
                    ISNULL(D.OrderDocumentID, 0) AS order_document_id,
                    D.CreatedOn AS date_document,
                    D.CreatedBy AS created_by,
                    CASE WHEN D.BusinessEntityID = 8179 THEN X.CustomerID
					ELSE D.BusinessEntityID END AS business_entity_id,
                    D.TotalPaid AS total_paid,
                    D.Total AS total,
                    D.Balance AS total_amount,
                    CASE WHEN D.BusinessEntityID = 8179 THEN E.OfficialName
					ELSE BE.OfficialName END AS official_name,
                    CASE WHEN  D.BusinessEntityID = 8179 THEN EM.OfficialNumber
					ELSE BEE.OfficialNumber END AS official_number,
                    ISNULL(D.FolioPrefix,'')+ISNULL(D.Folio,'') doc_folio
                FROM docDocument D
                    LEFT JOIN docDocumentExt X ON D.DocumentID= X.IDExtra
                    INNER JOIN orgBusinessEntity BE ON D.BusinessEntityID = BE.BusinessEntityID
                    LEFT JOIN orgBusinessEntity E ON X.CustomerID = E.BusinessEntityID
                    INNER JOIN orgBusinessEntityMainInfo BEE ON BE.BusinessEntityID = BEE.BusinessEntityID
                    LEFT JOIN orgBusinessEntityMainInfo EM ON E.BusinessEntityID = EM.BusinessEntityID
                WHERE D.DocumentID = ?
            """, (document_id,))
        return consulta[0]
    
    def buscar_log_pedido(self,order_document_id):
        return self.fetchall("""
                                SELECT
                                    LO.ID,
                                    LO.ChangeType,
                                    LO.ChangeDetails,
                                    CAST(LO.CreatedOn as date) CreatedOn,
                                    dbo.FORMAT(LO.CreatedOn, N'HH:mm') AS Hora,
                                    U.UserName
                                FROM CayalOrdersChangeLog LO INNER JOIN
                                    engUser U ON LO.CreatedBy = U.UserID
                                WHERE LO.OrderDocumentID = ?
                                ORDER BY LO.ID Desc
                            """, (order_document_id,))
    
    def obtener_pedidos_del_dia(self, liquidation_id, user_id = 0):
        return self.fetchall('exec dbo.pedidosdeldiausuario ?, ?', (liquidation_id, user_id))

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
    
    def crear_deposito_no_aceptado(self, parametros):
        """
        Inserta un depósito NO aceptado.
        """

        self.command("""
            INSERT INTO [dbo].[zvwDepositosDiariosCayalNoAceptados]
            (
                [Total],
                [Billetes20],
                [Billetes50],
                [Billetes100],
                [Billetes200],
                [Billetes500],
                [Billetes1000],
                [Status],
                [Fecha],
                [Emisor],
                [EmployeeTypeID],
                [LiquidationID],
                [EmisorUserID],
                [UUID]            
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, GETDATE(), ?, ?, ?, ?, ?
            )
        """, parametros)
        
    def hay_items_cancelados_liquidacion(self, liquidation_id):
        consulta = self.fetchall("""
            SELECT
                GI.FolioItem,  
                DT.LiquidationItemID,
                E.OfficialName,
                GI.LiquidationID,
                GI.GroupID,
                GI.ItemTypeID,
                GI.DocumentID
            FROM docDocumentGroupItemsOrders GI 
            INNER JOIN DetailLiquitationOrdersCayal DT ON GI.LiquidationItemID = DT.LiquidationItemID
            INNER JOIN docDocument D ON GI.DocumentID = D.DocumentID
            INNER JOIN orgBusinessEntity E ON D.BusinessEntityID = E.BusinessEntityID
            WHERE 
                D.CancelledOn IS NOT NULL
                AND DT.DeletedOn IS NULL
                AND DT.LiquidationID = ?
        """, (liquidation_id,))

        return consulta if consulta else False
    
    def rechazar_items_cancelados_liquidacion(self, consulta, user_id, usuario):
        items = []

        for reg in consulta:
            folio_item = reg['FolioItem']
            liquidation_item_id = reg['LiquidationItemID']
            official_name = reg['OfficialName']
            liquidation_id = reg['LiquidationID']
            group_id = reg['GroupID']
            item_type_id = reg['ItemTypeID']
            document_id = reg['DocumentID']

            tipo = 'Pedido' if item_type_id == 0 else 'Documento'

            item = f'{official_name} - {folio_item}'
            items.append(item)

            comentario_bitacora = f"{tipo} rechazado por {usuario}"
            self.rechazar_pedido_o_grupo_liquidacion(liquidation_item_id, group_id, liquidation_id, user_id)

            if tipo == 'Pedido':
                self.insertar_registro_bitacora(order_document_id=group_id, document_id=0, change_type_id=50,
                                        user_id=user_id, comments=comentario_bitacora)
            else:
                self.insertar_registro_bitacora(order_document_id=0, document_id=document_id, change_type_id=50,
                                        user_id=user_id, comments=comentario_bitacora)

        items.sort()
        lista = ', '.join(items)
        mensaje = f'Los siguientes elementos fueron rechazados debido a que alguno de sus documentos fue cancelado: {lista}'
        return mensaje
    
    def rechazar_pedido_o_grupo_liquidacion(self, liquidation_item_id, group_id, liquidation_id, user_id, uuid_transaccion=None):
        """
        Rechaza un pedido completo o un grupo, con soporte de idempotencia vía UUID.
        """

        # -------------------------------
        # 1) Rama legacy (sin UUID)
        # -------------------------------
        if uuid_transaccion is None:
            return self.command("""
                SET XACT_ABORT ON;
                BEGIN TRAN;

                DECLARE 
                    @LiquidationItemID INT = ?,
                    @GroupID           BIGINT = ?,
                    @LiquidationID     INT = ?,
                    @VendorUserID      INT = ?,
                    @ItemTypeID        INT,
                    @OrderDocumentID   INT;

                IF EXISTS (
                    SELECT 1
                    FROM dbo.DetailLiquitationOrdersCayal
                    WHERE LiquidationItemID = @LiquidationItemID
                    AND (Status = 3 OR DeletedOn IS NOT NULL)
                )
                BEGIN
                    COMMIT;
                    RETURN;
                END;

                SELECT
                    @ItemTypeID      = ItemTypeID,
                    @OrderDocumentID = OrderDocumentID
                FROM dbo.DetailLiquitationOrdersCayal
                WHERE LiquidationItemID = @LiquidationItemID;

                UPDATE dbo.docDocumentGroupItemsOrders
                SET DeletedOn = GETDATE(),
                    DeletedBy = @VendorUserID,
                    StatusID  = 3
                WHERE GroupID       = @GroupID
                AND LiquidationID = @LiquidationID
                AND DeletedOn IS NULL
                AND StatusID NOT IN (1,3);

                IF @ItemTypeID = 0
                BEGIN
                    UPDATE dbo.DetailLiquitationOrdersCayal
                    SET Status    = 3,
                        DeletedOn = GETDATE(),
                        DeletedBy = @VendorUserID
                    WHERE LiquidationItemID = @LiquidationItemID
                    AND (Status <> 3 OR Status IS NULL);

                    UPDATE D WITH (ROWLOCK, UPDLOCK)
                        SET D.StatusID     = 4,
                            D.RejectedBy   = COALESCE(D.RejectedBy, @VendorUserID),
                            D.RejectedDate = COALESCE(D.RejectedDate, GETDATE())
                    FROM dbo.docDocumentOrderCayal AS D
                    WHERE D.OrderDocumentID = @OrderDocumentID;
                END
                ELSE IF @ItemTypeID = 1
                BEGIN
                    ;WITH GroupItems AS (
                        SELECT DT.LiquidationItemID
                        FROM dbo.DetailLiquitationOrdersCayal DT
                        INNER JOIN dbo.docDocumentGroupItemsOrders IT 
                            ON DT.DocumentID = IT.DocumentID
                        WHERE DT.LiquidationID = @LiquidationID
                        AND IT.GroupID       = @GroupID
                        AND DT.DeletedOn IS NULL
                    )
                    UPDATE DT
                    SET Status    = 3,
                        DeletedOn = GETDATE(),
                        DeletedBy = @VendorUserID
                    FROM dbo.DetailLiquitationOrdersCayal DT
                    INNER JOIN GroupItems GI
                        ON DT.LiquidationItemID = GI.LiquidationItemID
                    WHERE (DT.Status <> 3 OR DT.Status IS NULL);
                END;

                COMMIT;
            """, (liquidation_item_id, group_id, liquidation_id, user_id))

        # -------------------------------
        # 2) Rama UUID (misma lógica + idempotencia + UUID)
        # -------------------------------
        return self.command("""
            SET XACT_ABORT ON;
            BEGIN TRAN;

            DECLARE 
                @LiquidationItemID INT           = ?,
                @GroupID           BIGINT        = ?,
                @LiquidationID     INT           = ?,
                @VendorUserID      INT           = ?,
                @UUIDTransaccion   NVARCHAR(250) = ?,
                @ItemTypeID        INT,
                @OrderDocumentID   INT;

            -- 0) Idempotencia fuerte por UUID a nivel DETAIL
            IF @LiquidationItemID IS NOT NULL
            AND @UUIDTransaccion IS NOT NULL
            AND EXISTS (
                SELECT 1
                FROM dbo.DetailLiquitationOrdersCayal
                WHERE LiquidationItemID = @LiquidationItemID
                AND UUID = @UUIDTransaccion
            )
            BEGIN
                COMMIT;
                SELECT 0 AS Aplicado;
                RETURN;
            END;

            -- 0.1) Idempotencia por status/deleted
            IF EXISTS (
                SELECT 1
                FROM dbo.DetailLiquitationOrdersCayal
                WHERE LiquidationItemID = @LiquidationItemID
                AND (Status = 3 OR DeletedOn IS NOT NULL)
            )
            BEGIN
                COMMIT;
                SELECT 0 AS Aplicado;
                RETURN;
            END;

            -- 1) Resolver tipo/relación
            SELECT
                @ItemTypeID      = ItemTypeID,
                @OrderDocumentID = OrderDocumentID
            FROM dbo.DetailLiquitationOrdersCayal
            WHERE LiquidationItemID = @LiquidationItemID;

            -- 2) Marcar eliminados vínculos del grupo (solo activos) + UUID (sin pisar)
            UPDATE dbo.docDocumentGroupItemsOrders
            SET DeletedOn = GETDATE(),
                DeletedBy = @VendorUserID,
                StatusID  = 3,
                UUID      = COALESCE(UUID, @UUIDTransaccion)
            WHERE GroupID       = @GroupID
            AND LiquidationID = @LiquidationID
            AND DeletedOn IS NULL
            AND StatusID NOT IN (1,3);

            -- 3) Pedido completo
            IF @ItemTypeID = 0
            BEGIN
                UPDATE dbo.DetailLiquitationOrdersCayal
                SET Status    = 3,
                    DeletedOn = GETDATE(),
                    DeletedBy = @VendorUserID,
                    UUID      = COALESCE(UUID, @UUIDTransaccion)
                WHERE LiquidationItemID = @LiquidationItemID
                AND (Status <> 3 OR Status IS NULL);

                UPDATE D WITH (ROWLOCK, UPDLOCK)
                SET D.StatusID     = 4,
                    D.RejectedBy   = COALESCE(D.RejectedBy, @VendorUserID),
                    D.RejectedDate = COALESCE(D.RejectedDate, GETDATE())
                FROM dbo.docDocumentOrderCayal AS D
                WHERE D.OrderDocumentID = @OrderDocumentID;
            END
            ELSE IF @ItemTypeID = 1
            BEGIN
                ;WITH GroupItems AS (
                    SELECT DT.LiquidationItemID
                    FROM dbo.DetailLiquitationOrdersCayal DT
                    INNER JOIN dbo.docDocumentGroupItemsOrders IT 
                        ON DT.DocumentID = IT.DocumentID
                    WHERE DT.LiquidationID = @LiquidationID
                    AND IT.GroupID       = @GroupID
                    AND DT.DeletedOn IS NULL
                )
                UPDATE DT
                SET Status    = 3,
                    DeletedOn = GETDATE(),
                    DeletedBy = @VendorUserID,
                    UUID      = COALESCE(DT.UUID, @UUIDTransaccion)
                FROM dbo.DetailLiquitationOrdersCayal DT
                INNER JOIN GroupItems GI
                    ON DT.LiquidationItemID = GI.LiquidationItemID
                WHERE (DT.Status <> 3 OR DT.Status IS NULL);
            END;

            COMMIT;
            SELECT 1 AS Aplicado;
        """, (liquidation_item_id, group_id, liquidation_id, user_id, uuid_transaccion))
    
    def rechazar_documento_liquidacion(self, liquidation_item_id, document_id, user_id, uuid_transaccion=None):

        if uuid_transaccion is None:
            self.command("""
                SET XACT_ABORT ON;
                BEGIN TRAN;

                DECLARE @LiquidationItemID INT = ?;
                DECLARE @DocumentID        INT = ?;
                DECLARE @VendorUserID      INT = ?;

                DECLARE @ItemTypeID  INT;
                DECLARE @OrderDocumentID INT;

                IF EXISTS (
                    SELECT 1
                    FROM dbo.DetailLiquitationOrdersCayal
                    WHERE LiquidationItemID = @LiquidationItemID
                    AND (Status = 3 OR DeletedOn IS NOT NULL)
                )
                BEGIN
                    COMMIT;
                    RETURN;
                END;

                SELECT
                    @ItemTypeID      = ItemTypeID,
                    @OrderDocumentID = OrderDocumentID
                FROM dbo.DetailLiquitationOrdersCayal
                WHERE LiquidationItemID = @LiquidationItemID;

                UPDATE PaymentLiquidationOrderDetails
                SET DeletedOn = GETDATE(),
                    DeletedBy = @VendorUserID
                WHERE LiquidationItemID = @LiquidationItemID;

                IF @ItemTypeID = 0
                BEGIN
                    UPDATE dbo.docDocumentGroupItemsOrders
                    SET DeletedOn = GETDATE(),
                        DeletedBy = @VendorUserID,
                        StatusID  = 3
                    WHERE LiquidationItemID = @LiquidationItemID
                    AND DocumentID        = @DocumentID
                    AND OrderDocumentID   = @OrderDocumentID
                    AND DeletedOn IS NULL;
                END;

                IF @ItemTypeID = 1
                BEGIN
                    UPDATE dbo.DetailLiquitationOrdersCayal
                    SET Status    = 3,
                        DeletedOn = GETDATE(),
                        DeletedBy = @VendorUserID
                    WHERE LiquidationItemID = @LiquidationItemID
                    AND (Status <> 3 OR Status IS NULL);

                    UPDATE dbo.docDocumentGroupItemsOrders
                    SET DeletedOn = GETDATE(),
                        DeletedBy = @VendorUserID,
                        StatusID  = 3
                    WHERE LiquidationItemID = @LiquidationItemID
                    AND DocumentID        = @DocumentID
                    AND DeletedOn IS NULL;
                END;

                COMMIT;
            """, (liquidation_item_id, document_id, user_id))
            return

        # --- UUID ---
        self.command("""
            SET XACT_ABORT ON;
            BEGIN TRAN;

            DECLARE @LiquidationItemID INT           = ?;
            DECLARE @DocumentID        INT           = ?;
            DECLARE @VendorUserID      INT           = ?;
            DECLARE @UUID              NVARCHAR(250) = ?;

            DECLARE @ItemTypeID  INT;
            DECLARE @OrderDocumentID INT;

            -- 0) Idempotencia por UUID en detail
            IF @UUID IS NOT NULL
            AND EXISTS (
                SELECT 1
                FROM dbo.DetailLiquitationOrdersCayal
                WHERE LiquidationItemID = @LiquidationItemID
                AND UUID = @UUID
            )
            BEGIN
                COMMIT;
                RETURN;
            END;

            -- 0.1) Idempotencia por status/deleted
            IF EXISTS (
                SELECT 1
                FROM dbo.DetailLiquitationOrdersCayal
                WHERE LiquidationItemID = @LiquidationItemID
                AND (Status = 3 OR DeletedOn IS NOT NULL)
            )
            BEGIN
                COMMIT;
                RETURN;
            END;

            -- B) Obtener tipo/relación
            SELECT
                @ItemTypeID      = ItemTypeID,
                @OrderDocumentID = OrderDocumentID
            FROM dbo.DetailLiquitationOrdersCayal
            WHERE LiquidationItemID = @LiquidationItemID;
                     
            UPDATE PaymentLiquidationOrderDetails
                SET DeletedOn = GETDATE(),
                    DeletedBy = @VendorUserID
            WHERE LiquidationItemID = @LiquidationItemID;

            -- C) Pedido (ItemTypeID = 0)
            IF @ItemTypeID = 0
            BEGIN
                UPDATE dbo.docDocumentGroupItemsOrders
                SET DeletedOn = GETDATE(),
                    DeletedBy = @VendorUserID,
                    StatusID  = 3,
                    UUID      = COALESCE(UUID, @UUID)
                WHERE LiquidationItemID = @LiquidationItemID
                AND DocumentID        = @DocumentID
                AND OrderDocumentID   = @OrderDocumentID
                AND DeletedOn IS NULL;
            END;

            -- D) Documento suelto (ItemTypeID = 1)
            IF @ItemTypeID = 1
            BEGIN
                UPDATE dbo.DetailLiquitationOrdersCayal
                SET Status    = 3,
                    DeletedOn = GETDATE(),
                    DeletedBy = @VendorUserID,
                    UUID      = COALESCE(UUID, @UUID)
                WHERE LiquidationItemID = @LiquidationItemID
                AND (Status <> 3 OR Status IS NULL);

                UPDATE dbo.docDocumentGroupItemsOrders
                SET DeletedOn = GETDATE(),
                    DeletedBy = @VendorUserID,
                    StatusID  = 3,
                    UUID      = COALESCE(UUID, @UUID)
                WHERE LiquidationItemID = @LiquidationItemID
                AND DocumentID        = @DocumentID
                AND DeletedOn IS NULL;
            END;

            COMMIT;
        """, (liquidation_item_id, document_id, user_id, uuid_transaccion))

    def aceptar_contra_recibos(self, cliente, fecha, liquidacion_id, sucursal):
        self.command("""
                UPDATE docContraReceiptsOrders
                    SET Status = 1
                WHERE OfficialName = ? 
                AND CAST(CreatedOn AS date) = CAST(? as date) 
                AND DeletedOn IS NULL
                AND LiquidationID = ?
                AND Sucursal = ?         
            """,(cliente, fecha, liquidacion_id, sucursal))
    
    def rechazar_contra_recibos(self, usuario,cliente, fecha, liquidacion_id, sucursal):
        self.command("""
            UPDATE docContraReceiptsOrders
            SET Status = 2, DeletedOn = GETDATE(), DeletedBy = ?
            WHERE OfficialName = ? 
            AND CAST(CreatedOn AS date) = ? 
            AND DeletedOn IS NULL
            AND LiquidationID = ?
            AND Sucursal = ?
          
        """,(usuario,cliente, fecha, liquidacion_id, sucursal))

    def eliminar_documento_contra_recibo(self,usuario, document_id, liquidacion_id):
        self.command("""
            UPDATE docContraReceiptsOrders
            SET DeletedOn = SYSDATETIME(), DeletedBy = ?, Status = 2
            WHERE DocumentID = ? 
            AND DeletedOn IS NULL
            AND LiquidationID = ?
        """, (usuario, document_id, liquidacion_id))

    def buscar_employee_type_id(self, user_id):
        self.fetchone('SELECT EmployeeTypeID FROM zvwEmpleadosCayalMenu WHERE UserID = ?',
                                   (user_id,))
    
    def buscar_liquidacion_activa(self, user_id):
        return self.fetchall(""" 
                    SELECT LiquidationID, Status
                FROM LiquidationOrdersCayal
                WHERE VendorUserID = ? 
                    AND Status IN (0,1) 
                    AND CAST(GETDATE() as date) = CAST(CreatedOn as date)
                """,(user_id,))
    
    def buscar_ultima_liquidacion_activa(self, user_id):
        return self.fetchall(""" 
                    SELECT MAX(LiquidationID) LiquidationID, Status
                FROM LiquidationOrdersCayal
                WHERE VendorUserID = ? 
                    AND Status = 2
                GROUP BY [Status]
                """,(user_id,))
    
    def buscar_hash_usuario(self, user_id):
        return self.fetchone(""" 
                    SELECT UC.UserPassword
                    FROM engUser U
                        LEFT JOIN engUserCayal UC ON U.UserID = UC.UserID
                    WHERE U.UserID = ? AND U.DeletedOn IS NULL    
                """,(user_id,))
    
    def buscar_info_usuario_user_name(self, user_name):
        return self.fetchall("""
                SELECT UserID, UserGroupID, UserName FROM engUser WHERE UserName = ? AND DeletedOn IS NULL
            """,(user_name,))
    
    def obtener_info_cobro_liquidacion(self, liquidation_item_id):
        return self.fetchall("""
                        SELECT DocumentID, OrderDocumentID, ItemTypeID, LiquidationID 
                        FROM DetailLiquitationOrdersCayal 
                        WHERE LiquidationItemID = ?   
                """,(liquidation_item_id,))
    
    def actualizar_documentos_en_cartera_liquidacion(self, liquidation_id):
        self.command('EXEC usp_UpdateOrderReceivableDocuments_ForLiquidation ?',(liquidation_id,))

    def existe_en_cartera_liquidacion(self, liquidation_id, documento_id):
        return self.fetchone("""
                    SELECT TOP (1) 1
                    FROM dbo.OrderReceivableDocuments
                    WHERE LiquidationID = ? AND DocumentID = ? AND DeletedOn IS NULL
                """, (liquidation_id, documento_id))

    def entregar_pedido(self, liquidation_item_id, order_document_id, liquidation_id, user_id, reasignar_val, uuid_transaccion=None):
        """
        Marca un pedido como entregado (o solo registra entrega sin cambiar status si reasignar_val = 1),
        de forma idempotente cuando se proporciona uuid_transaccion.

        - reasignar_val = 0: entrega normal
            * docDocumentGroupItemsOrders.StatusID = 4
            * docDocumentOrderCayal.StatusID = 13
            * DetailLiquitationOrdersCayal.Status = 4
        - reasignar_val = 1: "cobrar después"
            * solo llena DeliveredToClientDate/By
            * NO cambia StatusID en pedido/relación
            * NO marca Status=4 en detalle

        Ajuste:
        - La idempotencia ya no bloquea solo por UUID.
        - Ahora bloquea únicamente si la ENTREGA ya fue aplicada realmente.
        """

        return self.command("""
            DECLARE @LiquidationItemID INT = ?
            DECLARE @OrderDocumentID   INT = ?
            DECLARE @LiquidationID     INT = ?
            DECLARE @VendorUserID      INT = ?
            DECLARE @ReasignarVal      INT = ?
            DECLARE @UUIDTransaccion   UNIQUEIDENTIFIER = ?;

            DECLARE @updated TABLE (actualizado INT);

            -----------------------------------------------------------------------
            -- 1) Idempotencia específica de ENTREGA (no genérica por UUID)
            -----------------------------------------------------------------------
            IF @LiquidationItemID IS NOT NULL
            BEGIN
                -- Entrega normal: solo considerar repetido si YA quedó entregado de verdad
                IF @ReasignarVal = 0
                BEGIN
                    IF EXISTS (
                        SELECT 1
                        FROM dbo.DetailLiquitationOrdersCayal DT
                        INNER JOIN dbo.docDocumentOrderCayal OD
                            ON OD.OrderDocumentID = @OrderDocumentID
                        WHERE DT.LiquidationItemID = @LiquidationItemID
                        AND (@UUIDTransaccion IS NULL OR DT.UUID = @UUIDTransaccion)
                        AND DT.Status = 4
                        AND OD.DeliveredToClientDate IS NOT NULL
                    )
                    BEGIN
                        SELECT 0 AS Entregado;
                        RETURN;
                    END
                END
                ELSE
                BEGIN
                    -- Reasignación: solo considerar repetido si ya tiene fecha de entrega
                    IF EXISTS (
                        SELECT 1
                        FROM dbo.docDocumentOrderCayal OD
                        WHERE OD.OrderDocumentID = @OrderDocumentID
                        AND OD.DeliveredToClientDate IS NOT NULL
                    )
                    BEGIN
                        SELECT 0 AS Entregado;
                        RETURN;
                    END
                END
            END

            -----------------------------------------------------------------------
            -- 2) Lógica de entrega
            -----------------------------------------------------------------------
            IF @ReasignarVal = 0
            BEGIN
                -- Relación en la liquidación: marcar ítem de pedido como ENTREGADO (4)
                UPDATE dbo.docDocumentGroupItemsOrders
                SET StatusID = 4
                WHERE OrderDocumentID = @OrderDocumentID
                AND LiquidationID   = @LiquidationID
                AND DeletedOn IS NULL;

                -- Pedido: marcar ENTREGADO si aún no lo está y establecer StatusID = 13
                MERGE dbo.docDocumentOrderCayal AS target
                USING (SELECT @OrderDocumentID AS OrderDocumentID) AS source
                ON target.OrderDocumentID = source.OrderDocumentID
                WHEN MATCHED AND target.DeliveredToClientDate IS NULL THEN
                    UPDATE SET
                        DeliveredToClientDate = GETDATE(),
                        DeliveredToClientBy   = @VendorUserID,
                        StatusID              = 13
                    OUTPUT 1 INTO @updated;
            END
            ELSE
            BEGIN
                -- Reasignar = 1: SOLO actualizar campos de entrega
                MERGE dbo.docDocumentOrderCayal AS target
                USING (SELECT @OrderDocumentID AS OrderDocumentID) AS source
                ON target.OrderDocumentID = source.OrderDocumentID
                WHEN MATCHED AND target.DeliveredToClientDate IS NULL THEN
                    UPDATE SET
                        DeliveredToClientDate = GETDATE(),
                        DeliveredToClientBy   = @VendorUserID
                    OUTPUT 1 INTO @updated;
            END

            -----------------------------------------------------------------------
            -- 3) Detalle (si tenemos LiquidationItemID)
            -----------------------------------------------------------------------
            IF @LiquidationItemID IS NOT NULL
            BEGIN
                IF @ReasignarVal = 0
                BEGIN
                    UPDATE dbo.DetailLiquitationOrdersCayal
                    SET Status = 4,
                        UUID   = COALESCE(UUID, @UUIDTransaccion)
                    WHERE LiquidationItemID = @LiquidationItemID;
                END
                ELSE
                BEGIN
                    UPDATE dbo.DetailLiquitationOrdersCayal
                    SET UUID = COALESCE(UUID, @UUIDTransaccion)
                    WHERE LiquidationItemID = @LiquidationItemID;
                END
            END

            -----------------------------------------------------------------------
            -- 4) Devuelve 1 si el MERGE hizo update, 0 si no
            -----------------------------------------------------------------------
            SELECT ISNULL(MAX(actualizado), 0) AS Entregado
            FROM @updated;
        """, (liquidation_item_id, order_document_id, liquidation_id, user_id, reasignar_val, uuid_transaccion))
    
    def obtener_saldo_pendiente_documento_liquidacion(self, documento_id,liquidation_id):

        return self.fetchone("""
                    DECLARE @DocumentID    INT = ?;
                    DECLARE @LiquidationID INT = ?;
                    
                    SELECT 
                        CAST(d.Total AS DECIMAL(18,2)) 
                        - (ISNULL(CAST(pa.Payments AS DECIMAL(18,2)), 0) 
                            + ISNULL(CAST(pfa.Payments AS DECIMAL(18,2)), 0)) AS SaldoPendiente
                    FROM dbo.docDocument AS d
                    LEFT JOIN (
                        SELECT DocumentID, CAST(SUM(Amount) AS DECIMAL(18,2)) AS Payments
                        FROM dbo.docDocumentPayment
                        WHERE DocumentID   = @DocumentID
                        AND DeletedOn IS NULL
                        GROUP BY DocumentID
                    ) AS pa
                        ON pa.DocumentID = d.DocumentID
                    LEFT JOIN (
                        SELECT DocumentID, CAST(SUM(Monto) AS DECIMAL(18,2)) AS Payments
                        FROM dbo.PaymentLiquidationOrderDetails
                        WHERE DocumentID   = @DocumentID
                        AND LiquidationID = @LiquidationID
                        AND DeletedOn IS NULL
                        GROUP BY DocumentID
                    ) AS pfa
                        ON pfa.DocumentID = d.DocumentID
                    WHERE d.DocumentID = @DocumentID;                
                """,(documento_id,liquidation_id))

    def actualizar_montos_cierre_liquidacion(self, final_deposit, total_difference, liquidation_id):
        self.command("""
            UPDATE LiquidationOrdersCayal 
            SET Status = 1, FinalDeposit = ?, TotalDifference = ?  
            WHERE LiquidationID = ?
            """,(final_deposit, total_difference, liquidation_id))
    
    def obtener_cobros_documentos_liquidacion_imprimible(self, liquidation_id):
        return self.fetchall("""
                SELECT FORMAT(D.CreatedOn, 'yyyy-MM-dd') date_document,
                ISNULL(D.FolioPrefix,'')+ISNULL(D.Folio,'') folio,
                CASE WHEN D.chkCustom1 = 1 THEN 'Remisión' ELSE 'Factura' END tipo,
                E.OfficialName official_name,
                D.Balance balance,
                D.TotalPaid total_paid,
                FORMAT(D.Total, 'C', 'es-MX') AS total,
                FORMAT(PA.Monto, 'C', 'es-MX') AS monto,
                CASE
                 WHEN FP.ID = 1 THEN 'Efectivo'
                 WHEN FP.ID = 2 THEN 'Cheque'
                 WHEN FP.ID = 3 THEN 'Transf'
                 WHEN FP.ID = 4 THEN 'T-Credito'
                 WHEN FP.ID = 28 THEN 'T-Debito'
                 ELSE FP.[Value] END payment_method_name
            FROM DetailLiquitationOrdersCayal C
            INNER JOIN PaymentLiquidationOrderDetails PA ON C.LiquidationItemID = PA.LiquidationItemID
            INNER JOIN docDocument D ON PA.DocumentID = D.DocumentID
            INNER JOIN orgBusinessEntity E ON D.BusinessEntityID = E.BusinessEntityID
            INNER JOIN vwcboAnexo20v33_FormaPago FP ON PA.PaymentMethodID = FP.ID
            WHERE C.LiquidationID = ? AND C.ItemTypeID = 1 AND PA.DeletedOn IS NULL
            ORDER BY PA.ID
                """,(liquidation_id,))
    
    def obtener_cobros_pedidos_liquidacion_imprimible(self, liquidation_id):
        return self.fetchall("""
                    SELECT FORMAT(D.CreatedOn, 'yyyy-MM-dd') date_document,
                        ISNULL(D.FolioPrefix,'')+ISNULL(D.Folio,'') folio,
                        CASE WHEN D.chkCustom1 = 1 THEN 'Remisión' ELSE 'Factura' END tipo,
                        E.OfficialName official_name,
                        D.Balance balance,
                        D.TotalPaid total_paid,
                        FORMAT(D.Total, 'C', 'es-MX') AS total,
                        FORMAT(PA.Monto, 'C', 'es-MX') AS monto,
                        CASE
                        WHEN FP.ID = 1 THEN 'Efectivo'
                        WHEN FP.ID = 2 THEN 'Cheque'
                        WHEN FP.ID = 3 THEN 'Transf'
                        WHEN FP.ID = 4 THEN 'T-Credito'
                        WHEN FP.ID = 28 THEN 'T-Debito'
                        ELSE FP.[Value] END payment_method_name,
                        'PD' + ISNULL(CONVERT(VARCHAR, P.OrderDocumentID), '')  AS pedido
                FROM DetailLiquitationOrdersCayal C
                INNER JOIN PaymentLiquidationOrderDetails PA ON C.LiquidationItemID = PA.LiquidationItemID
                INNER JOIN docDocument D ON PA.DocumentID = D.DocumentID
                INNER JOIN orgBusinessEntity E ON D.BusinessEntityID = E.BusinessEntityID
                INNER JOIN vwcboAnexo20v33_FormaPago FP ON PA.PaymentMethodID = FP.ID
                INNER JOIN docDocumentOrderCayal P ON C.OrderDocumentID = P.OrderDocumentID
                WHERE C.LiquidationID = ? AND C.ItemTypeID = 0 AND PA.DeletedOn IS NULL
                ORDER BY PA.ID

            """, (liquidation_id,))

    def obtener_documentos_cartera_liquidacion_imprimible(self, liquidation_id):
        return self.fetchall("""
                SELECT FORMAT(D.CreatedOn, 'yyyy-MM-dd') date_document,
                        C.Folio folio,
                        C.Tipo tipo,
                        C.OfficialName official_name,
                        FORMAT(D.Balance, 'C', 'es-MX') AS balance,
                        FORMAT(D.TotalPaid, 'C', 'es-MX') AS total_paid,
                        FORMAT(D.Total, 'C', 'es-MX') AS total
                FROM OrderReceivableDocuments C
                INNER JOIN docDocument D ON C.DocumentID = D.DocumentID
                WHERE C.LiquidationID = ? AND C.DeletedOn IS NULL
            """, (liquidation_id,))
    
    def obtener_gastos_liquidacion_imprimible(self, liquidation_id):
        return self.fetchall("""
            SELECT 
                FORMAT(G.Amount, 'C', 'es-MX') AS monto,
                G.Comments comentario,
                U.UserName receptor
            FROM LiquidationOrderExpenses G INNER JOIN
                engUser U ON G.ReceptorUserID = U.UserID
            WHERE G.LiquidationID = ? AND G.DeletedOn IS NULL
        """, (liquidation_id,))
    
    def obtener_contra_recibos_liquidacion_imprimible(self, liquidation_id):
        return self.fetchall("""
            SELECT FORMAT(D.CreatedOn, 'yyyy-MM-dd') date_document,
                    ISNULL(D.FolioPrefix,'')+ISNULL(D.Folio,'') folio,
                    CASE WHEN D.chkCustom1 = 1 THEN 'Factura' ELSE 'Remisión' END tipo,
                    E.OfficialName official_name,
                    FORMAT(D.Balance, 'C', 'es-MX') AS balance,
                    FORMAT(D.TotalPaid, 'C', 'es-MX') AS total_paid,
                    FORMAT(D.Total, 'C', 'es-MX') AS total,
                    ISNULL(C.Sucursal,'No definida') sucursal
            FROM docContraReceiptsOrders C
            INNER JOIN docDocument D ON C.DocumentID = D.DocumentID
            INNER JOIN orgBusinessEntity E ON D.BusinessEntityID = E.BusinessEntityID
            WHERE C.LiquidationID = ? AND C.DeletedOn IS NULL AND Status =  1
        """, (liquidation_id,))
    
    def buscar_sucursales(self, business_entity_id):
        return self.fetchall("""
            SELECT A.DepotID, A.DepotName,  A.AddressDetailID
            FROM orgBusinessEntity E INNER JOIN
                orgDepot A ON E.BusinessEntityID=A.BusinessEntityID 
            WHERE E.BusinessEntityID = ? AND A.DeletedOn IS NULL
        """, (business_entity_id,))

    def obtener_resumen_gastos_liquidacion(self, liquidation_id):

        return self.fetchall("""
                    SELECT 
                        G.ID,
                        UV.UserName AS vendedor,
                        UR.UserName AS autoriza,
                        G.Amount AS monto,
                        G.Comments AS comentario
                    FROM LiquidationOrderExpenses G 
                    INNER JOIN engUser UV ON G.VendorUserID = UV.UserID
                    INNER JOIN engUser UR ON G.ReceptorUserID = UR.UserID
                    WHERE G.LiquidationID = ?
                    AND G.DeletedOn IS NULL
                 """, (liquidation_id,))

    def obtener_asignaciones_vendedor_liquidacion(self, liquidation_id):

        return self.fetchall("""
            SELECT  
                FechaDocumento,
                FolioItem,
                Pagado,
                Saldo Balance,	
                Total,
                Num,
                CASE
                    WHEN ISNULL(PaymentMethodID, 0) = 1 THEN 'Efectivo'
                    WHEN ISNULL(PaymentMethodID, 0) = 2 THEN 'Cheque'
                    WHEN ISNULL(PaymentMethodID, 0) = 3 THEN 'Tansferencia'
                    WHEN ISNULL(PaymentMethodID, 0) = 4 THEN 'Tarjeta Crédito'
                    WHEN ISNULL(PaymentMethodID, 0) = 28 THEN 'Tarjeta Débito'
                    ELSE 'No definido'
                END FP,
                CASE WHEN ItemTypeID = 0 THEN 'Pedido' ELSE 'Documento' END Tipo,
                Cliente,
                Salida,
                Colonia,
                Ruta,
                CASE
                    WHEN StatusID = 1 THEN 'Cobrado' 
                    WHEN StatusID = 2 THEN 'En espera' 
                    WHEN StatusID = 3 THEN 'Rechazado' 
                    WHEN StatusID = 4 THEN 'Entregado'
                    WHEN StatusID = 5 THEN 'En cartera'
                    ELSE 'No definido'
                END Status
            FROM (
                -- PEDIDOS (ItemTypeID = 0) con registros en PDT
                SELECT
                    LQD.LiquidationItemID,  
                    LQ.LiquidationID,
                    LQ.Status,
                    U.UserName AS VendorName,
                    'LQ' + CAST(LQ.LiquidationID AS VARCHAR) AS Folio,
                    LQD.BusinesEntityID, 
                    CAST(D.CreatedOn AS date) AS FechaDocumento,
                    SUM(CAST(D.TotalPaid AS DECIMAL(18,2))) AS Pagado,
                    SUM(CAST(
                        CASE 
                            WHEN PDT.Monto IS NOT NULL THEN PDT.Monto
                            ELSE D.Total
                        END AS DECIMAL(18,2)
                    )) AS Saldo,
                    SUM(CAST(D.Total AS DECIMAL(18,2))) AS Total,
                    COUNT(D.DocumentID) AS Num,
                    PDT.PaymentMethodID,
                    LQD.ItemTypeID,
                    E.OfficialName AS Cliente,
                    LQD.DeliveryNumber AS Salida,
                    ADT.City AS Colonia,
                    LEFT(Z.ZoneName, 3) AS Ruta,
                    LQD.Status AS StatusID,
                    ISNULL(P.FolioPrefix,'') + ISNULL(P.Folio,'') AS FolioItem
                FROM PaymentLiquidationOrderDetails PDT
                INNER JOIN DetailLiquitationOrdersCayal LQD ON PDT.LiquidationItemID = LQD.LiquidationItemID
                INNER JOIN LiquidationOrdersCayal LQ ON LQD.LiquidationID = LQ.LiquidationID
                INNER JOIN docDocument D ON LQD.OrderDocumentID = D.OrderDocumentID 
                INNER JOIN docDocumentOrderCayal P ON LQD.OrderDocumentID = P.OrderDocumentID
                INNER JOIN orgBusinessEntity E ON P.BusinessEntityID = E.BusinessEntityID
                LEFT OUTER JOIN orgAddress AD ON P.AddressDetailID = AD.AddressDetailID
                LEFT OUTER JOIN orgAddressDetail ADT ON AD.AddressDetailID = ADT.AddressDetailID
                INNER JOIN orgZone Z ON P.ZoneID = Z.ZoneID
                INNER JOIN engUser U ON LQ.VendorUserID = U.UserID
                WHERE 
                    LQD.ItemTypeID = 0
                    AND D.CancelledOn IS NULL
                    AND LQD.DeliveryNumber IS NOT NULL
                    AND PDT.DeletedOn IS NULL
                GROUP BY 
                    LQD.LiquidationItemID, LQ.LiquidationID, LQ.Status, U.UserName,
                    LQD.BusinesEntityID, CAST(D.CreatedOn AS date), PDT.PaymentMethodID,
                    LQD.ItemTypeID, E.OfficialName, LQD.DeliveryNumber, ADT.City, Z.ZoneName, LQD.Status,
                    P.FolioPrefix, P.Folio
            
                UNION ALL
            
                -- PEDIDOS sin registros en PDT
                SELECT
                    LQD.LiquidationItemID,  
                    LQ.LiquidationID,
                    LQ.Status,
                    U.UserName AS VendorName,
                    'LQ' + CAST(LQ.LiquidationID AS VARCHAR) AS Folio,
                    LQD.BusinesEntityID, 
                    CAST(D.CreatedOn AS date) AS FechaDocumento,
                    SUM(CAST(D.TotalPaid AS DECIMAL(18,2))) AS Pagado,
                    SUM(CAST(D.Balance AS DECIMAL(18,2))) AS Saldo,
                    SUM(CAST(D.Total AS DECIMAL(18,2))) AS Total,
                    COUNT(D.DocumentID) AS Num,
                    CASE 
                        WHEN LQD.Status IN (0, 2) THEN LQD.PaymentMethodIDAssigned
                        ELSE LQD.PaymentMethodID 
                    END AS PaymentMethodID,
                    LQD.ItemTypeID,
                    E.OfficialName AS Cliente,
                    LQD.DeliveryNumber AS Salida,
                    ADT.City AS Colonia,
                    LEFT(Z.ZoneName, 3) AS Ruta,
                    LQD.Status AS StatusID,
                    ISNULL(P.FolioPrefix,'') + ISNULL(P.Folio,'') AS FolioItem
                FROM DetailLiquitationOrdersCayal LQD
                INNER JOIN LiquidationOrdersCayal LQ ON LQD.LiquidationID = LQ.LiquidationID
                INNER JOIN docDocument D ON LQD.OrderDocumentID = D.OrderDocumentID 
                INNER JOIN docDocumentOrderCayal P ON LQD.OrderDocumentID = P.OrderDocumentID
                INNER JOIN orgBusinessEntity E ON P.BusinessEntityID = E.BusinessEntityID
                LEFT OUTER JOIN orgAddress AD ON P.AddressDetailID = AD.AddressDetailID
                LEFT OUTER JOIN orgAddressDetail ADT ON AD.AddressDetailID = ADT.AddressDetailID
                INNER JOIN orgZone Z ON P.ZoneID = Z.ZoneID
                INNER JOIN engUser U ON LQ.VendorUserID = U.UserID
                WHERE 
                    LQD.ItemTypeID = 0
                    AND D.CancelledOn IS NULL
                    AND LQD.DeliveryNumber IS NOT NULL
                    AND NOT EXISTS (
                        SELECT 1 
                        FROM PaymentLiquidationOrderDetails PDT
                        WHERE PDT.LiquidationItemID = LQD.LiquidationItemID
                          AND PDT.DeletedOn IS NULL
                    )
                GROUP BY 
                    LQD.LiquidationItemID, LQ.LiquidationID, LQ.Status, U.UserName,
                    LQD.BusinesEntityID, CAST(D.CreatedOn AS date),
                    CASE 
                        WHEN LQD.Status IN (0, 2) THEN LQD.PaymentMethodIDAssigned
                        ELSE LQD.PaymentMethodID 
                    END,
                    LQD.ItemTypeID, E.OfficialName, LQD.DeliveryNumber, ADT.City, Z.ZoneName, LQD.Status,
                    P.FolioPrefix, P.Folio
            
                UNION ALL
            
                -- DOCUMENTOS (ItemTypeID = 1)
                SELECT  
                    LQD.LiquidationItemID,
                    LQ.LiquidationID,
                    LQ.Status,
                    U.UserName AS VendorName,
                    'LQ' + CAST(LQ.LiquidationID AS VARCHAR) AS Folio,
                    LQD.BusinesEntityID, 
                    CAST(D.CreatedOn AS date) AS FechaDocumento,
                    CAST(D.TotalPaid AS DECIMAL(18,2)) AS Pagado,
                    CAST(D.Balance AS DECIMAL(18,2)) AS Saldo,
                    CAST(D.Total AS DECIMAL(18,2)) AS Total,
                    1 AS Num,
                    CASE 
                        WHEN LQD.Status IN (0, 2) THEN LQD.PaymentMethodIDAssigned
                        ELSE LQD.PaymentMethodID 
                    END AS PaymentMethodID,
                    LQD.ItemTypeID,
                    E.OfficialName AS Cliente,
                    LQD.DeliveryNumber AS Salida,
                    CASE 
                        WHEN ISNULL(X.AddressDetailID,0) = 0 THEN EM.AddressFiscalCity
                        ELSE ADT.City
                    END AS Colonia,
                    LEFT(Z.ZoneName, 3) AS Ruta,
                    LQD.Status AS StatusID,
                    ISNULL(D.FolioPrefix,'') + ISNULL(D.Folio,'') AS FolioItem
                FROM LiquidationOrdersCayal LQ
                INNER JOIN DetailLiquitationOrdersCayal LQD ON LQ.LiquidationID = LQD.LiquidationID
                INNER JOIN docDocument D ON LQD.DocumentID = D.DocumentID
                INNER JOIN orgBusinessEntity E ON D.BusinessEntityID = E.BusinessEntityID
                OUTER APPLY (
                    SELECT TOP 1 * FROM docDocumentExtra XE WHERE XE.DocumentID = D.DocumentID
                    ORDER BY XE.DocumentID
                ) X
                OUTER APPLY (
                    SELECT TOP 1 AD.* FROM orgAddress AD WHERE AD.AddressDetailID = X.AddressDetailID
                    ORDER BY AD.AddressID
                ) AD
                OUTER APPLY (
                    SELECT TOP 1 ADT.* FROM orgAddressDetail ADT WHERE ADT.AddressDetailID = AD.AddressDetailID
                    ORDER BY ADT.AddressDetailID
                ) ADT
                LEFT OUTER JOIN orgBusinessEntityMainInfo EM ON E.BusinessEntityID = EM.BusinessEntityID
                OUTER APPLY (
                    SELECT TOP 1 ADF.* FROM orgAddress ADF WHERE ADF.AddressDetailID = EM.AddressFiscalDetailID
                ) ADF
                OUTER APPLY (
                    SELECT TOP 1 ADTF.* FROM orgAddressDetail ADTF WHERE ADTF.AddressDetailID = ADF.AddressDetailID
                ) ADTF
                LEFT OUTER JOIN orgZone Z ON ISNULL(D.Custom3, 0) = Z.ZoneID
                INNER JOIN engUser U ON LQ.VendorUserID = U.UserID
                WHERE 
                    LQD.ItemTypeID = 1
                    AND D.CancelledOn IS NULL
                    AND LQD.DeliveryNumber IS NOT NULL
                    AND LQD.DeletedOn IS NULL
            ) AS Consolidado
            WHERE Consolidado.LiquidationID = ?
            ORDER BY LiquidationID, Salida, Cliente, FechaDocumento;
        """, (liquidation_id,))

    def buscar_clientes_por_nombre_similar_liquidacion(self, termino_buscado):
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
            AND E.BusinessEntityID NOT IN (1, 8179, 6211, 9277)
        """

        # Imprimir para depurar
        #print(f"Consulta generada:\n{query}")
        #print(f"Parámetros: {palabras}")

        # Ejecutar el query pasando las palabras como parámetros
        return self.fetchall(query, palabras)
    
    def buscar_direcciones_cliente_pedidos(self, business_entity_id):
        return self.fetchall("EXEC dbo.sp_OrgAddressPorBusinessEntity @BusinessEntityID = ?",(business_entity_id,))
    
    def buscar_info_cliente_pedidos(self, business_entity_id):
        return self.fetchall(" SELECT * FROM [dbo].[zvwBuscarInfoCliente-BusinessEntityID](?) ", (business_entity_id,))
    
    def buscar_productos_pedidos(self, customer_type_id=2, termino=None):
        return self.fetchall("""
            DECLARE @CustomerTypeID INT = ?;
            DECLARE @Termino NVARCHAR(200) = ?;

            -- normaliza: si viene vacío o espacios, lo tratamos como NULL
            SET @Termino = NULLIF(LTRIM(RTRIM(@Termino)), '');

            ;WITH Ofertas AS (
                SELECT DISTINCT OFED.ProductID, PrecioAnteriorV
                FROM zvwOfertasCayal OFE
                INNER JOIN zvwOfertasCayalDetalle OFED
                    ON OFE.DocumentID = OFED.DocumentID
                WHERE OFE.[Status] = 1
                AND OFED.Lista = @CustomerTypeID
            ),
            ProductosBase AS (
                -- Línea normal (sin inventario)
                SELECT 
                    P.ProductKey        AS SKU,
                    P.ProductID,
                    P.ProductName,
                    ISNULL(P.Equivalencia,0) AS Equivalencia,
                    P.ClaveProdServ     AS ClaveSat,
                    P.ClaveUnidad,
                    P.TaxTypeID,
                    P.Category1,
                    PRE.SalePrice,
                    P.ProductTypeIDCayal,
                    
                    P.WebStoreCayal,
                    P.Featured,
                    P.ProductionComments,
                    CASE WHEN P.ProductionComments IS NULL THEN 0 ELSE 1 END ProductionCommentsAvailable,
                    P.Category5,
                    P.KeyWords,
                    P.Meals
                FROM orgProduct P
                INNER JOIN orgProductCustomerTypeSalePrice PRE 
                    ON P.ProductID = PRE.ProductID 
                WHERE P.AvailableForSale = 1
                AND P.DeletedOn IS NULL
                AND P.TipoDeLinea = 1
                AND PRE.CustomerTypeID = @CustomerTypeID

                UNION ALL

                -- Línea con inventario por depósito
                SELECT 
                    P.ProductKey        AS SKU,
                    P.ProductID,
                    P.ProductName,
                    ISNULL(P.Equivalencia,0) AS Equivalencia,
                    P.ClaveProdServ     AS ClaveSat,
                    P.ClaveUnidad,
                    P.TaxTypeID,
                    P.Category1,
                    PRE.SalePrice,
                    P.ProductTypeIDCayal,
                    
                    P.WebStoreCayal,
                    P.Featured,
                    P.ProductionComments,
                    CASE WHEN P.ProductionComments IS NULL THEN 0 ELSE 1 END ProductionCommentsAvailable,
                    P.Category5,
                    P.KeyWords,
                    P.Meals
                FROM orgProduct P
                INNER JOIN vwLBSProductQuantityList INV
                    ON P.ProductID = INV.ProductID
                INNER JOIN orgProductCustomerTypeSalePrice PRE 
                    ON P.ProductID = PRE.ProductID 
                WHERE P.AvailableForSale = 1
                AND P.DeletedOn IS NULL
                AND P.TipoDeLinea = 0
                AND INV.DepotID = 2
                --AND ISNULL(INV.QtyAvailable, 0) > 0
                AND PRE.CustomerTypeID = @CustomerTypeID
            )
            SELECT 
                p.SKU,
                p.ProductID,
                p.ProductName,
                p.Equivalencia,
                p.ClaveSat,
                p.ClaveUnidad,
                p.TaxTypeID,
                p.Category1,
                p.SalePrice,
                p.ProductTypeIDCayal,
                CASE WHEN o.ProductID IS NULL THEN 0 ELSE 1 END AS Ofertado,
                ISNULL(o.PrecioAnteriorV,0) PrecioAnterior
            FROM ProductosBase AS p
            LEFT JOIN Ofertas AS o
                ON p.ProductID = o.ProductID
            WHERE
                (
                    -- SIN término: solo ofertados
                    @Termino IS NULL AND o.ProductID IS NOT NULL
                )
                OR
                (
                    -- CON término: buscar en TODOS (ofertados o no)
                    @Termino IS NOT NULL AND (
                        p.SKU         COLLATE Latin1_General_CI_AI LIKE '%' + @Termino + '%' COLLATE Latin1_General_CI_AI
                        OR p.ProductName COLLATE Latin1_General_CI_AI LIKE '%' + @Termino + '%' COLLATE Latin1_General_CI_AI
                        OR ISNULL(p.Category1,'') COLLATE Latin1_General_CI_AI LIKE '%' + @Termino + '%' COLLATE Latin1_General_CI_AI
                        OR ISNULL(p.ProductionComments,'') COLLATE Latin1_General_CI_AI LIKE '%' + @Termino + '%' COLLATE Latin1_General_CI_AI
                        OR ISNULL(p.KeyWords,'') COLLATE Latin1_General_CI_AI LIKE '%' + @Termino + '%' COLLATE Latin1_General_CI_AI
                        OR ISNULL(p.Meals,'') COLLATE Latin1_General_CI_AI LIKE '%' + @Termino + '%' COLLATE Latin1_General_CI_AI
                    )
                );
        """, (customer_type_id, termino))
    
    def determinar_tipo_de_orden_produccion_pedido(self, partidas):
        tipos_productos = []
        for partida in partidas:
            product_id = partida.get('ProductID',0)

            if product_id == 0 or product_id == 5606:
                continue

            product_type_id_cayal = partida.get('ProductTypeIDCayal', None)
            if not product_type_id_cayal:
                product_type_id_cayal = self.fetchone('SELECT ProductTypeIDCayal FROM orgProduct WHERE ProductID = ?',(product_id,))
            
            tipos_productos.append(product_type_id_cayal)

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

    def buscar_schedule_id(self, schedule):
        
        return self.fetchone('SELECT ScheduleID FROM OrderSchedulesCayal WHERE [Value] = ?',(schedule,))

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

    def insertar_partidas_pedido(self, order_document_id, partidas):
        for partida in partidas:
            parametros = (
                order_document_id,
                partida['ProductID'],
                2,  # DepotID
                partida['cantidad'],
                partida['precio'],
                partida['CostPrice'],
                partida['subtotal'],
                partida['DocumentItemID'],
                partida['TipoCaptura'],
                partida['CayalPiece'],
                partida['CayalAmount'],
                partida['ItemProductionStatusModified'],
                partida['Comments'],
                partida['CreatedBy'],
                partida['UUID']
            )

            document_item_id = self.exec_stored_procedure(
                'zvwInsertarProductoPedidoCayal',
                parametros
            )

            partida['DocumentItemID'] = document_item_id

    def buscar_horarios_pedido(self):
        return self.fetchall('select ScheduleID, Value, Quantity, Status from OrderSchedulesCayal',())
    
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
    
    def buscar_info_productos(
        self,
        ids_productos=None,
        lista_precios=None,
        no_en_venta=None,
        business_entity_id=0,
        web_store=None,
        featured=None,
        category5=None
    ):
        _ids_productos = []

        if ids_productos is not None:
            _ids_productos = ids_productos if isinstance(ids_productos, list) else [ids_productos]
            _ids_productos = [int(product_id) for product_id in _ids_productos if product_id]

        business_entity_id = int(business_entity_id or 0)
        customer_type = int(lista_precios or 2)

        if business_entity_id <= 0:
            customer_type = 2

        usar_precio_especial = 1 if business_entity_id > 0 else 0

        extra_filters = ""

        if web_store is not None:
            extra_filters += " AND P.WebStoreCayal = ?"

        if featured is not None:
            extra_filters += " AND P.Featured = ?"

        if category5 is not None:
            extra_filters += " AND P.Category5 = ?"

        filtro_ids = ""

        if _ids_productos:
            ids_placeholder = ",".join("?" for _ in _ids_productos)
            filtro_ids = f" AND P.ProductID IN ({ids_placeholder})"

        sql_template = """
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
                ISNULL(P.CantidadAjustes, 0) AS CantidadAjustes,
                P.FechaCosto,
                P.ItemCosto,
                P.TipoDeLinea,
                P.TaxTypeID,
                ISNULL(I.QtyPresent, 0) AS QtyPresent,
                CASE
                    WHEN {usar_precio_especial} = 1 AND PE.SalePrice IS NOT NULL
                        THEN PE.SalePrice
                    ELSE Pre.SalePrice
                END AS SalePrice,
                CASE WHEN ISNULL(OFE.PrecioAnterior, 0) = 0 THEN 0 ELSE 1 END AS Offered,
                ISNULL(OFE.PrecioAnterior, 0) AS PrecioAnteriorOferta,
                ISNULL(P.Equivalencia, 0) AS Equivalencia,
                P.ProductTypeIDCayal,
                P.PluCayal,
                P.WebStoreCayal,
                P.Featured,
                P.ProductionComments,
                CASE WHEN P.ProductionComments IS NULL THEN 0 ELSE 1 END ProductionCommentsAvailable,
                P.Category5,
                P.KeyWords,
                P.Meals
            FROM orgProduct P

            LEFT JOIN (
                SELECT ProductID, DepotID, QtyPresent
                FROM vwLBSProductQuantityList
                WHERE {where_depot}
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
                {filtro_venta}
                {filtros_opcionales}
                {filtro_ids}

            ORDER BY P.ProductName
        """

        filtro_venta = "AND P.AvailableForSale = 1" if not no_en_venta else ""

        params = [
            customer_type,
            business_entity_id,
            customer_type,
        ]

        if web_store is not None:
            params.append(1 if web_store else 0)

        if featured is not None:
            params.append(1 if featured else 0)

        if category5 is not None:
            params.append(category5)

        params.extend(_ids_productos)

        sql = sql_template.format(
            usar_precio_especial=usar_precio_especial,
            where_depot="DepotID = 2",
            filtro_venta=filtro_venta,
            filtros_opcionales=extra_filters,
            filtro_ids=filtro_ids,
        )

        consulta = self.fetchall(sql, params)

        if consulta:
            return consulta

        sql_fallback = sql_template.format(
            usar_precio_especial=usar_precio_especial,
            where_depot="1 = 1",
            filtro_venta=filtro_venta,
            filtros_opcionales=extra_filters,
            filtro_ids=filtro_ids,
        )

        return self.fetchall(sql_fallback, params)

            
    def buscar_pedidos_capturados(self, user_id, liquidation_id):
        self.fetchall("""

            SELECT 
                ISNULL(P.FolioPrefix,'')+ISNULL(P.Folio,'') DocFolio,
                CAST(P.DeliveryPromise as date) Entrega,
                SC.[Value] Hora,
                ST.TypeStatusName Status, 
                E.OfficialName Cliente,
                AD.AddressName Dirección,
                P.Total,
                P.OrderDocumentID
            FROM docDocumentOrderCayal P
                INNER JOIN orgBusinessEntity E ON P.BusinessEntityID = E.BusinessEntityID
                INNER JOIN OrderSchedulesCayal SC ON P.ScheduleID = SC.ScheduleID
                INNER JOIN orgAddress AD ON P.AddressDetailID = AD.AddressDetailID
                INNER JOIN OrderStatusTypesCayal ST ON P.StatusID = ST.TypeStatusID
            WHERE P.CreatedBy = ?
            AND P.LiquidationID = ?
                      """, (user_id, liquidation_id))
        
    def buscar_paths_pdf_facturas(self, order_document_id):

        consulta = self.fetchall("""
            SELECT CFD.RFC, ISNULL(D.FolioPrefix,'')+ISNULL( D.Folio,'') DocFolio
            FROM docDocument D INNER JOIN
            docDocumentCFD CFD ON D.DocumentID = CFD.DocumentID
            WHERE D.OrderDocumentID  = ?
        """,(order_document_id,))

        if not consulta:
            return

        ruta_base = self.fetchone('SELECT CFDDocumentsPath FROM orgBusinessEntityCFD WHERE BusinessEntityID=1')

        archivos = []
        for reg in consulta:
            rfc_timbrado = reg['RFC']
            doc_folio = reg['DocFolio']

            nombre_archivo = f'CCA030210S3A_FACTURA_CFDi-{doc_folio}_{rfc_timbrado}.pdf'
            ruta = f"{ruta_base}\{nombre_archivo}"
            archivos.append(ruta)

        return archivos

    def buscar_colonias_de_envio(self):
        
        return self.fetchall("""
                   SELECT CountryAddressID, State, Municipality, MunicipalityCode, StateCode, AutonomiaCode, 
                            CountryID, CountryCode, Pais, CityCode, Autonomia, City,
                          EFA.ZoneID, ZipCode, CargoEnvio DeliveryCost
                    FROM engRefCountryAddress EFA INNER JOIN
					orgZone Z ON EFA.ZoneID = z.ZoneID
                    WHERE Efa.ZoneID IS NOT NULL
                    ORDER BY City
                """, ())

    def obtener_informacion_fiscal_cliente(self, business_entity_id):
        return self.fetchall("""
                            SELECT 
                                OfficialNumber,
                                CompanyTypeName,
                                ReceptorUsoCFDI,
                                MetodoPago, 
                                FormaPago,
                                Email
                            FROM [dbo].[zvwBuscarInfoCliente-BusinessEntityID](?)
                             """,(business_entity_id,))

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
                SELECT * FROM vwcboAnexo20v40_RegimenFiscal WHERE ID NOT IN (3,4)""")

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
                RCA.CountryAddressID,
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
                ISNULL(ADT.Celular, '') AS Celular,
                ISNULL(ADT.ZoneID, RCA.ZoneID) AS ZoneID
            FROM orgAddress AS AD
            INNER JOIN orgAddressDetail AS ADT
                ON AD.AddressDetailID = ADT.AddressDetailID
            INNER JOIN engUser AS U
                ON ADT.CreatedBy = U.UserID
            LEFT JOIN orgDepot AS AL
                ON ADT.AddressDetailID = AL.AddressDetailID
            OUTER APPLY (
                SELECT TOP 1
                    CountryAddressID,
                    ZoneID
                FROM dbo.engRefCountryAddress EFA
                WHERE
                    EFA.City = ADT.City
                    AND EFA.ZipCode = ADT.ZipCode
                    AND ISNULL(EFA.CityCode, '') = ISNULL(ADT.CityCode, '')
                    AND ISNULL(EFA.MunicipalityCode, '') = ISNULL(ADT.MunicipalityCode, '')
                ORDER BY EFA.CountryAddressID
            ) RCA
            WHERE
                AD.BusinessEntityID = ?
                AND AD.DeletedOn IS NULL;
        """, (business_entity_id,))

    def desasignar_pedidos_invalidos_liquidacion(self, liquidation_id: int, user_id: int):
        """
        Ejecuta el procedimiento que detecta y desasigna pedidos inválidos
        dentro de una liquidación.

        Devuelve una lista de dicts con:
        - OrderDocumentID
        - BusinessEntityID
        - OfficialName
        - Motivo
        """
        if liquidation_id is None or user_id is None:
            return []

        sql = """
        EXEC dbo.sp_DesasignarPedidosInvalidosLiquidacion
            @UserID = ?,
            @LiquidationID = ?;
        """

        try:
            resultados = self.fetchall(sql, (user_id, liquidation_id)) or []
        except Exception as e:
            print(f"[desasignar_pedidos_invalidos_liquidacion] Error: {e}")
            return []

        salida = []
        for row in resultados:
            item = dict(row)
            salida.append(item)

        return salida
    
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

    def actualiza_orgCommunicationChannel(self, id_empresa, tipo, valor_anterior, valor_nuevo):

        
        #Tipo=1 'CORREO ELECTRÓNICO', Tipo=2 'TELEFONO DE CASA', Tipo=3 'TELEFONO DE CELULAR'
        valor_nuevo = None if valor_nuevo == '' else valor_nuevo

        if not valor_nuevo:
            self.command('DELETE FROM orgCommunicationChannel WHERE BusinessEntityID = ? AND ChannelTypeID = ?', (id_empresa, tipo))
        else:
            self.exec_stored_procedure('ActualizarCanalComunicacion', (id_empresa, tipo, valor_nuevo), sin_resultados=True)
       
    def actualizar_y_enviar_a_producir_pedido(self, order_document_id, parametros_pedido):
        if not order_document_id:
            return False

        way_to_pay = parametros_pedido.get('WayToPay', 'EFECTIVO')
        way_to_pay_id = self.obtener_way_to_pay_id(way_to_pay)
        payment_confirmed_id = 1
        order_delivery_type_id = parametros_pedido.get('OrderDeliveryTypeID', 1)
        delivery_promise = parametros_pedido.get('DeliveryPromise')

        if delivery_promise:
            try:
                delivery_promise = datetime.fromisoformat(str(delivery_promise).replace('T', ' ')).strftime('%Y-%m-%d 00:00:00')
            except Exception:
                delivery_promise = str(delivery_promise).replace('T', ' ')
        else:
            delivery_promise = None

        order_type_origin_id = 5 if parametros_pedido.get('HostName', 'Web') == 'Web' else 7

        if way_to_pay_id == 6:
            payment_confirmed_id = 2

        sent_by = 90
        self.command(
            """
            DECLARE @OrderID INT = ?
            UPDATE docDocumentOrderCayal
            SET
                StatusID = 2,
                PriorityID = 1,
                SentToPrepare = GETDATE(),
                SentToPrepareBy = ?,
                UserID = NULL,
                PaymentConfirmedID = ?,
                WayToPayID = ?,
                OrderDeliveryTypeID = ?,
                DeliveryPromise = ?,
                OrderTypeOriginID = ?
            WHERE OrderDocumentID = @OrderID
            """,
            (
                order_document_id,
                sent_by,
                payment_confirmed_id,
                way_to_pay_id,
                order_delivery_type_id,
                delivery_promise,
                order_type_origin_id,
            )
        )

        self.insertar_registro_bitacora_pedidos(
            order_document_id=order_document_id,
            change_type_id=2,
            user_id=sent_by,
            comments='Enviado a producir por SISTEMA.'
        )

        return True
    
    def actualizar_fiscales_eng_user_client(self, user_client_id, fiscal_params):
        """
        Actualiza datos fiscales y trazabilidad del primer pedido web en engUserClient.
        FirstOrderUUID solo se llena si está vacío para conservar el primer vínculo.
        """
        if not user_client_id:
            return False

        fiscal_params = fiscal_params or {}
        uuid_order = str(fiscal_params.get('uuid') or fiscal_params.get('UUID') or fiscal_params.get('first_order_uuid') or '').strip()

        self.command(
            """
            UPDATE dbo.engUserClient
            SET
                RFC = ?,
                FormaPago = ?,
                MetodoPago = ?,
                ReceptorUsoCFDI = ?,
                CompanyTypeName = ?,
                FiscalZipCode = ?,
                FirstOrderUUID = CASE
                    WHEN NULLIF(LTRIM(RTRIM(ISNULL(FirstOrderUUID, ''))), '') IS NULL
                        AND NULLIF(?, '') IS NOT NULL
                        THEN ?
                    ELSE FirstOrderUUID
                END
            WHERE UserClientID = ?
            """,
            (
                fiscal_params.get('rfc') or 'XAXX010101000',
                fiscal_params.get('forma_pago') or '01',
                fiscal_params.get('metodo_pago') or 'PUE',
                fiscal_params.get('receptor_uso_cfdi') or 'S01',
                fiscal_params.get('company_type_name') or '616 - sin obligaciones fiscales',
                fiscal_params.get('fiscal_zip_code') or '24020',
                uuid_order,
                uuid_order,
                user_client_id,
            )
        )
        return True

    def actualizar_direccion_cliente(self, parametros, business_entity_id=0, usuario_id=None, client_id=0):
        if usuario_id is not None:
            parametros['usuario_id'] = usuario_id

        def _to_int(value, default=0):
            try:
                return int(float(value or 0))
            except (TypeError, ValueError):
                return default

        address_detail_id_param = _to_int(parametros.get('address_detail_id', 0))
        country_address_id = _to_int(parametros.get('country_address_id', 0))
        depot_id = _to_int(parametros.get('depot_id', 0))
        uuid_address = str(parametros.get('uuid') or parametros.get('UUID') or '').strip()

        sql_address_detail = """
            DECLARE
                @AddressDetailID    INT = ?,
                @BusinessEntityID   INT = ?,
                @ClientID           INT = ?,
                @CountryAddressID   INT = ?,
                @Street             NVARCHAR(255) = ?,
                @ExtNumber          NVARCHAR(50)  = ?,
                @Comments           NVARCHAR(MAX) = ?,
                @CreatedBy          INT           = ?,
                @Telefono           NVARCHAR(50)  = ?,
                @Celular            NVARCHAR(50)  = ?,
                @Correo             NVARCHAR(255) = ?,
                @UUID               NVARCHAR(100) = ?;

            DECLARE
                @CountryID          INT,
                @CountryCode        NVARCHAR(10),
                @StateProvince      NVARCHAR(255),
                @City               NVARCHAR(255),
                @ZipCode            NVARCHAR(20),
                @Municipality       NVARCHAR(255),
                @StateProvinceCode  NVARCHAR(10),
                @CityCode           NVARCHAR(10),
                @MunicipalityCode   NVARCHAR(10),
                @ZoneID             INT;

            SELECT TOP 1
                @CountryID         = ISNULL(CountryID, 412),
                @CountryCode       = ISNULL(CountryCode, 'MEX'),
                @StateProvince     = ISNULL([State], ''),
                @City              = ISNULL(City, ''),
                @ZipCode           = ISNULL(ZipCode, ''),
                @Municipality      = ISNULL(Municipality, ''),
                @StateProvinceCode = ISNULL(StateCode, ''),
                @CityCode          = ISNULL(CityCode, ''),
                @MunicipalityCode  = ISNULL(MunicipalityCode, ''),
                @ZoneID            = ISNULL(ZoneID, 0)
            FROM dbo.engRefCountryAddress
            WHERE CountryAddressID = @CountryAddressID;

            IF ISNULL(@CountryID, 0) = 0
            BEGIN
                SET @CountryID = 412;
                SET @CountryCode = 'MEX';
            END;

            IF @AddressDetailID > 0
            AND EXISTS (SELECT 1 FROM dbo.orgAddressDetail WHERE AddressDetailID = @AddressDetailID)
            BEGIN
                UPDATE dbo.orgAddressDetail
                SET CountryID = @CountryID,
                    CountryCode = @CountryCode,
                    StateProvince = @StateProvince,
                    City = @City,
                    ZipCode = @ZipCode,
                    Municipality = @Municipality,
                    Street = @Street,
                    ExtNumber = @ExtNumber,
                    Comments = @Comments,
                    CreatedBy = @CreatedBy,
                    StateProvinceCode = @StateProvinceCode,
                    CityCode = @CityCode,
                    MunicipalityCode = @MunicipalityCode,
                    IsFiscalAddress = 0,
                    Telefono = @Telefono,
                    Celular = @Celular,
                    Correo = @Correo,
                    ZoneID = @ZoneID,
                    Custom1 = NULLIF(@UUID, ''),
                    UUID = NULLIF(@UUID, '')
                WHERE AddressDetailID = @AddressDetailID;
            END
            ELSE
            BEGIN
                SET @AddressDetailID = 0;

                SELECT TOP 1 @AddressDetailID = AD.AddressDetailID
                FROM dbo.orgAddress A
                INNER JOIN dbo.orgAddressDetail AD ON AD.AddressDetailID = A.AddressDetailID
                WHERE ISNULL(AD.DeletedBy, 0) = 0
                AND ISNULL(A.DeletedBy, 0) = 0
                AND ((@BusinessEntityID > 0 AND A.BusinessEntityID = @BusinessEntityID)
                    OR (@ClientID > 0 AND A.ClientID = @ClientID))
                AND ISNULL(AD.ZoneID, 0) = ISNULL(@ZoneID, 0)
                AND UPPER(LTRIM(RTRIM(ISNULL(AD.City, '')))) = UPPER(LTRIM(RTRIM(ISNULL(@City, ''))))
                AND UPPER(LTRIM(RTRIM(ISNULL(AD.ZipCode, '')))) = UPPER(LTRIM(RTRIM(ISNULL(@ZipCode, ''))))
                AND UPPER(LTRIM(RTRIM(ISNULL(AD.Street, '')))) = UPPER(LTRIM(RTRIM(ISNULL(@Street, ''))))
                AND UPPER(LTRIM(RTRIM(ISNULL(AD.ExtNumber, '')))) = UPPER(LTRIM(RTRIM(ISNULL(@ExtNumber, ''))));

                IF ISNULL(@AddressDetailID, 0) = 0
                BEGIN
                    INSERT INTO dbo.orgAddressDetail (
                        CountryID, StateProvince, City, ZipCode, Municipality, Street,
                        ExtNumber, Comments, CreatedOn, CreatedBy, DeletedBy, UserID,
                        CountryCode, StateProvinceCode, CityCode, MunicipalityCode,
                        IsFiscalAddress, Telefono, ZoneID, Correo, Celular, Custom1, UUID
                    )
                    VALUES (
                        @CountryID, @StateProvince, @City, @ZipCode, @Municipality, @Street,
                        @ExtNumber, @Comments, GETDATE(), @CreatedBy, 0, 0,
                        @CountryCode, @StateProvinceCode, @CityCode, @MunicipalityCode,
                        0, @Telefono, @ZoneID, @Correo, @Celular, NULLIF(@UUID, ''), NULLIF(@UUID, '')
                    );

                    SET @AddressDetailID = SCOPE_IDENTITY();
                END
                ELSE IF NULLIF(@UUID, '') IS NOT NULL
                BEGIN
                    UPDATE dbo.orgAddressDetail
                    SET Custom1 = @UUID,
                        UUID = @UUID
                    WHERE AddressDetailID = @AddressDetailID;
                END
            END;

            SELECT @AddressDetailID;
        """

        params_address_detail = (
            address_detail_id_param,
            _to_int(business_entity_id),
            _to_int(client_id),
            country_address_id,
            parametros.get('street', ''),
            parametros.get('ext_number', ''),
            parametros.get('comments', ''),
            parametros.get('usuario_id', 90),
            parametros.get('telefono', ''),
            parametros.get('celular', ''),
            parametros.get('correo', ''),
            uuid_address,
        )

        address_detail_id = self.command(sql_address_detail, params_address_detail)
        address_detail_id = _to_int(address_detail_id)

        if (business_entity_id or client_id) and address_detail_id:
            base_address_name = (parametros.get('address_name') or 'Dirección Web').strip()
            address_name_changed = bool(parametros.get('address_name_changed'))

            sql_org_address = """
                DECLARE
                    @BusinessEntityID INT = ?,
                    @AddressDetailID  INT = ?,
                    @AddressTypeID    INT = ?,
                    @BaseAddressName  NVARCHAR(255) = ?,
                    @IsMainAddress    BIT = ?,
                    @ClientID         INT = ?,
                    @RenameExisting   BIT = ?,
                    @UUID             NVARCHAR(100) = ?,
                    @AddressName      NVARCHAR(255),
                    @ExistsAddress    INT = 0,
                    @Suffix           INT = 0;

                SET @BaseAddressName = NULLIF(LTRIM(RTRIM(ISNULL(@BaseAddressName, ''))), '');
                IF @BaseAddressName IS NULL OR @BaseAddressName = 'Dirección'
                    SET @BaseAddressName = 'Dirección Web';

                SELECT @ExistsAddress = COUNT(1)
                FROM dbo.orgAddress
                WHERE AddressDetailID = @AddressDetailID
                AND DeletedOn IS NULL
                AND ((@BusinessEntityID > 0 AND BusinessEntityID = @BusinessEntityID)
                    OR (@ClientID > 0 AND ClientID = @ClientID));

                IF @ExistsAddress = 0
                BEGIN
                    SET @AddressName = @BaseAddressName;

                    WHILE EXISTS (
                        SELECT 1
                        FROM dbo.orgAddress
                        WHERE DeletedOn IS NULL
                        AND ((@BusinessEntityID > 0 AND BusinessEntityID = @BusinessEntityID)
                            OR (@ClientID > 0 AND ClientID = @ClientID))
                        AND UPPER(LTRIM(RTRIM(AddressName))) = UPPER(LTRIM(RTRIM(@AddressName)))
                    )
                    BEGIN
                        SET @Suffix = @Suffix + 1;
                        SET @AddressName = CONCAT(@BaseAddressName, ' ', @Suffix);
                    END
                END
                ELSE
                BEGIN
                    SET @AddressName = @BaseAddressName;
                END;

                MERGE INTO dbo.orgAddress AS target
                USING (
                    VALUES (0, @BusinessEntityID, 0, @AddressDetailID, @AddressTypeID, @AddressName, @IsMainAddress, 0, @ClientID, NULLIF(@UUID, ''))
                ) AS source (
                    AltID, BusinessEntityID, ContactID, AddressDetailID, AddressTypeID,
                    AddressName, IsMainAddress, DeletedBy, ClientID, UUID
                )
                ON target.AddressDetailID = source.AddressDetailID
                AND ((source.BusinessEntityID > 0 AND target.BusinessEntityID = source.BusinessEntityID)
                    OR (source.ClientID > 0 AND target.ClientID = source.ClientID))
                WHEN MATCHED THEN
                    UPDATE SET
                        target.AddressTypeID = source.AddressTypeID,
                        target.DeletedBy = source.DeletedBy,
                        target.BusinessEntityID = source.BusinessEntityID,
                        target.ClientID = source.ClientID,
                        target.UUID = source.UUID,
                        target.AddressName = CASE
                            WHEN @RenameExisting = 1
                                AND NULLIF(LTRIM(RTRIM(source.AddressName)), '') IS NOT NULL
                                AND source.AddressName <> 'Dirección'
                            THEN source.AddressName
                            ELSE target.AddressName
                        END
                WHEN NOT MATCHED THEN
                    INSERT (
                        AltID, BusinessEntityID, ContactID, AddressDetailID,
                        AddressTypeID, AddressName, IsMainAddress, DeletedBy, ClientID, UUID
                    )
                    VALUES (
                        source.AltID, source.BusinessEntityID, source.ContactID,
                        source.AddressDetailID, source.AddressTypeID, source.AddressName,
                        source.IsMainAddress, source.DeletedBy, source.ClientID, source.UUID
                    );
            """

            params_org_address = (
                _to_int(business_entity_id),
                address_detail_id,
                parametros.get('address_type_id', 2),
                base_address_name,
                parametros.get('is_main_address', 0),
                _to_int(client_id),
                1 if address_name_changed else 0,
                uuid_address,
            )

            self.command(sql_org_address, params_org_address)

        if depot_id and address_detail_id:
            sql_depot = """
                UPDATE dbo.orgDepot SET AddressDetailID = ? WHERE DepotID = ?;
                UPDATE dbo.orgAddress SET DepotID = ? WHERE AddressDetailID = ?;
            """
            self.command(sql_depot, (address_detail_id, depot_id, depot_id, address_detail_id))

        return address_detail_id or 0

    def crear_pedido_web(self, uuid_order, order_parameters, partidas):
        """
        Crea pedido (cabecera + partidas) desde Web.
        El mismo UUID viaja en dirección, cabecera, partidas y engUserClient.FirstOrderUUID.
        """
        if uuid_order:
            order_parameters['uuid'] = uuid_order
            order_parameters['UUID'] = uuid_order
            

        fiscal_params = {
            'rfc': order_parameters.get('rfc') or order_parameters.get('RFC') or 'XAXX010101000',
            'forma_pago': order_parameters.get('forma_pago') or order_parameters.get('FormaPago') or '01',
            'metodo_pago': order_parameters.get('metodo_pago') or order_parameters.get('MetodoPago') or 'PUE',
            'receptor_uso_cfdi': order_parameters.get('receptor_uso_cfdi') or order_parameters.get('ReceptorUsoCFDI') or 'S01',
            'company_type_name': order_parameters.get('company_type_name') or order_parameters.get('CompanyTypeName') or '616 - Sin obligaciones fiscales',
            'fiscal_zip_code': order_parameters.get('fiscal_zip_code') or order_parameters.get('FiscalZipCode') or '24020',
            'uuid': uuid_order,
            'first_order_uuid': uuid_order,
        }

        user_client_id = order_parameters.get('UserClientID') or order_parameters.get('user_client_id') or 0
        if user_client_id:
            self.actualizar_fiscales_eng_user_client(user_client_id, fiscal_params)

        
        order_document_id = self.crear_cabecera_pedido(order_parameters, partidas)

        if not order_document_id:
            return 0

        # Refuerzo de trazabilidad. No dependemos solo del SP de cabecera.
        self.command(
            """
            UPDATE dbo.docDocumentOrderCayal
            SET UUID = ?,
                UserClientID = ?
            WHERE OrderDocumentID = ?
            """,
            (uuid_order, user_client_id or 0, order_document_id)
        )

        self.insertar_partidas_pedido(order_document_id, partidas)
        self.actualizar_y_enviar_a_producir_pedido(order_document_id, order_parameters)

        return order_document_id

    def crear_cabecera_pedido(self, order_parameters, partidas):
        order_document_id = 0
        parametros_pedido = order_parameters or {}

        production_type_id = self.determinar_tipo_de_orden_produccion_pedido(partidas or [])
        schedule_id = self.buscar_schedule_id(parametros_pedido.get('Schedule', None))

        business_entity_id = parametros_pedido.get('BusinessEntityID', 0)
        try:
            business_entity_id = int(business_entity_id or 0)
        except (TypeError, ValueError):
            business_entity_id = 0

        # Prioriza la zona de la colonia seleccionada; si no existe, usa la zona del cliente.
        zone_id = parametros_pedido.get('ZoneID')
        try:
            zone_id = int(zone_id or 0)
        except (TypeError, ValueError):
            zone_id = 0

        if not zone_id and business_entity_id:
            zone_id = self.fetchone(
                'SELECT ZoneID FROM orgCustomer WHERE BusinessEntityID = ?',
                (business_entity_id,)
            )

        if parametros_pedido:
            parametros = (
                parametros_pedido.get('RelatedOrderID', 0),
                business_entity_id,
                parametros_pedido.get('CreatedBy'),
                parametros_pedido.get('CommentsOrder', ''),
                zone_id,
                parametros_pedido.get('AddressDetailID'),
                parametros_pedido.get('DocumentTypeID'),
                parametros_pedido.get('OrderTypeID'),
                parametros_pedido.get('OrderDeliveryTypeID'),
                parametros_pedido.get('SubTotal'),
                parametros_pedido.get('TotalTax'),
                parametros_pedido.get('Total'),
                production_type_id,
                parametros_pedido.get('HostName', 'Web'),
                schedule_id,
                parametros_pedido.get('OrderDeliveryCost'),
                parametros_pedido.get('DepotID', 0),
                parametros_pedido.get('UUID', None),
                parametros_pedido.get('LiquidationID', 0)
            )

            order_document_id = self.exec_stored_procedure('zvwCrearDocumentoPedidoCayal2', parametros)

            if order_document_id:
                self.insertar_registro_bitacora_pedidos(
                    order_document_id,
                    1,
                    parametros_pedido['CreatedBy'],
                    parametros_pedido.get('CommentsOrder', '')
                )

        return order_document_id

