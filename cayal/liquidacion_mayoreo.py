import datetime
from datos import BaseDatos

class LiquidacionMayoreo:
    def __init__(self, parametros_contpaqi):
        self.__nombre_base_de_datos = parametros_contpaqi.base_de_datos
        self.__base_de_datos = BaseDatos(base_de_datos = self.__nombre_base_de_datos)

        self.__usuario_id = parametros_contpaqi.id_usuario
        self.__liquidacion_id = 0
        self.__business_entity_id = 0
        self.__official_name = ''
        self.__document_id = 0
        self.__folio_documento = ''
        self.__monto_documento = 0
        self.__fecha_asignacion = datetime.datetime.now()
        self.__status = 0
        self.__item_busines_entity_id = 0
        self.__comments = ''

        # 1 - pedidos
        # 2 - documento cartera
        # 3 - deposito en efectivo
        # 4 - cheque
        # 5 - gasto
        self.__tipo_asignacion_id = 0 

        self.__texto_asignacion = ''
        self.__documentos_asignados_previamente = None

    @property
    def comments(self):
        return self.__comments

    @comments.setter
    def item_busines_entity_id(self, value):
        self.__comments = value

    @property
    def item_busines_entity_id(self):
        return self.__item_busines_entity_id

    @item_busines_entity_id.setter
    def item_busines_entity_id(self, value):
        self.__item_busines_entity_id = value

    @property
    def documentos_asignados_previamente(self):
        return self.__documentos_asignados_previamente

    @documentos_asignados_previamente.setter
    def documentos_asignados_previamente(self, value):
        self.__documentos_asignados_previamente = value

    @property
    def tipo_asignacion_id(self):
        return self.__tipo_asignacion_id

    @tipo_asignacion_id.setter
    def tipo_asignacion_id(self, value):
        self.__tipo_asignacion_id = value

    @property
    def liquidacion_id(self):
        return self.__liquidacion_id

    @liquidacion_id.setter
    def liquidacion_id(self, value):
        self.__liquidacion_id = value

    @property
    def business_entity_id(self):
        return self.__business_entity_id

    @business_entity_id.setter
    def business_entity_id(self, value):
        self.__business_entity_id = value

    @property
    def official_name(self):
        return self.__official_name

    @official_name.setter
    def official_name(self, value):
        self.__official_name = value

    @property
    def document_id(self):
        return self.__document_id

    @document_id.setter
    def document_id(self, value):
        self.__document_id = value

    @property
    def folio_documento(self):
        return self.__folio_documento

    @folio_documento.setter
    def folio_documento(self, value):
        self.__folio_documento = value

    @property
    def monto_documento(self):
        return self.__monto_documento

    @monto_documento.setter
    def monto_documento(self, value):
        self.__monto_documento = value

    def validar_liquidacion_existente(self, business_entity_id):

        if self.__liquidacion_id == 0:
            resultado = self.__base_de_datos.fetchone("""
                SELECT ISNULL(DocumentID, 0) AS ID
                FROM zvwLiquidacionesRepartoMayoreoCayal LM
                WHERE LM.BusinessEntityID = ? 
                    AND CAST(LM.CreatedON AS DATE) = CAST(GETDATE() AS DATE)
                    AND LM.Status = 0
                """, (business_entity_id))
            
            return resultado if resultado else 0
        
        return self.__liquidacion_id

    def crear_liquidacion(self):
        parametros_nuevo_documento = (0, 'LM', self.__business_entity_id, 1657, self.__usuario_id, 0)
        documento = self.__base_de_datos.exec_stored_procedure('zvwCrearDocumentoCayal', parametros_nuevo_documento)
        return documento[0]


    def buscar_documentos_en_liquidacion(self):
        if self.__liquidacion_id != 0:
            if not self.__documentos_asignados_previamente:
                consulta = self.__base_de_datos.fetchall("""
                    SELECT DocumentID FROM zvwLiquidacionesRepartoMayoreoCayalDetalle WHERE SettlementDocumentID = ?
                """, (self.__liquidacion_id))
                if consulta:
                    self.__documentos_asignados_previamente = [documento['DocumentID'] for documento in consulta]

    def validar_status_documento(self):
        # en caso que el docmento este cobrado status 1
        self.__status = 1 if self.__monto_documento <= 0 else 0

    def crear_texto_asignacion(self):
        texto = ''
        if self.__tipo_asignacion_id == 0:
            texto = 'COBRO DIVIDIDO'
            self.__texto_asignacion = f'{texto} {self.__folio_documento}'
        if self.__tipo_asignacion_id == 1 and self.__status == 1:
            texto = 'COBRO DOCUMENTO'
            self.__texto_asignacion = f'{texto} {self.__folio_documento}'
        if self.__tipo_asignacion_id == 1 and self.__status == 0:
            texto = 'ENTREGA Y COBRO DOCUMENTO'
            self.__texto_asignacion = f'{texto} {self.__folio_documento}'
        if self.__tipo_asignacion_id == 2:
            texto = 'COBRO CARTERA'
            self.__texto_asignacion = f'{texto} {self.__folio_documento}'
        if self.__tipo_asignacion_id == 3:
            texto = 'DEPOSITO EFECTIVO'
            self.__texto_asignacion = f'{texto} {self.__monto_documento}'
        if self.__tipo_asignacion_id == 4:
            texto = 'CHEQUE'
            self.__texto_asignacion = f'{texto} {self.__monto_documento}'
        if self.__tipo_asignacion_id == 5:
            texto = 'GASTO'
            self.__texto_asignacion = f'{texto} {self.__monto_documento}'


    def insertar_documento_en_liquidacion(self):

        self.__base_de_datos.command("""
                INSERT INTO zvwLiquidacionesRepartoMayoreoCayalDetalle(
                        SettlementDocumentID,DocumentID,ItemBusinesEntityID,ItemTypeID,Status,Description,CreatedBy,CreatedOn,Comments,Amount)
                VALUES(?,?,?,?,?,?,?,?)
                """, (self.__liquidacion_id,
                        self.__document_id,
                        self.__item_busines_entity_id
                        self.__tipo_asignacion_id,
                        self.__status,
                        self.__texto_asignacion,
                        self.__usuario_id,
                        self.__fecha_asignacion,
                        self.__comments,
                        self.__monto_documento) 
                     )
        
        
        self.__item_busines_entity_id = 0
        self.__comments = ''
        self.__document_id = 0
        self.__status = 0

    def validar_documento_previamente_asignado(self):
        if self.__documentos_asignados_previamente:
            return True if self.__document_id in self.__documentos_asignados_previamente else False
        return False

    def asignar_documento(self):
        
        liquidacion_id = self.validar_liquidacion_existente(self.__business_entity_id)
        
        self.__liquidacion_id = self.crear_liquidacion() if liquidacion_id == 0 else liquidacion_id
        
        self.buscar_documentos_en_liquidacion()
        self.validar_status_documento()
        self.crear_texto_asignacion()

        if not self.validar_documento_previamente_asignado():
            if self.__tipo_asignacion_id == 2 and self.__monto_documento <= 0:
                pass
            else:
                self.insertar_documento_en_liquidacion()

    def asignar_cheque(self, monto_documento, business_entity_id):
        liquidacion_id = self.validar_liquidacion_existente(self.__business_entity_id)
        self.__liquidacion_id = liquidacion_id

        self.__tipo_asignacion_id = 4
        self.crear_texto_asignacion()

        self.__item_busines_entity_id = business_entity_id
        self.__monto_documento = monto_documento

        self.asignar_documento()

    def asignar_gasto(self, monto_documento, comentario):
        liquidacion_id = self.validar_liquidacion_existente(self.__business_entity_id)
        self.__liquidacion_id = liquidacion_id

        self.__tipo_asignacion_id = 5
        self.crear_texto_asignacion()

        self.__monto_documento = monto_documento
        self.__comments = comentario

        self.asignar_documento()


    def definir_cobro_item_liquidacion(self, forma_pago_id, monto_cobro, item_id):
        self.__base_de_datos.command("""
            UPDATE zvwLiquidacionesRepartoMayoreoCayalDetalle
            SET PaymentMethodID = ?, AmountPaid = ?
            WHERE ItemID = ?
        """,(forma_pago_id, monto_cobro, item_id))
    
    def insertar_cobro_liquidacion(self, documento, forma_pago_id, monto_documento, monto_cobro):

        liquidacion_id = self.validar_liquidacion_existente(self.__business_entity_id)
        self.__liquidacion_id = liquidacion_id

        self.__tipo_asignacion_id = 0
        self.crear_texto_asignacion()

        self.__base_de_datos.command("""
            INSERT zvwLiquidacionesRepartoMayoreoCayalDetalle
                (SettlementDocumentID, DocumentID, ItemTypeID, Status, Description, CreatedBy, CreatedOn, Amount, AmountPaid, PaymentMethodID)
            VALUES                     
                (?,?,0,0,?,?,?,?,?,?)
        """, (self.__liquidacion_id,
            documento,
            self.__texto_asignacion,
            self.__usuario_id,
            self.__fecha_asignacion,
            monto_documento,
            monto_cobro, 
            forma_pago_id) )
    